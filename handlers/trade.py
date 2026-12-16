import asyncio
import time
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from config import ADMIN_ID, SOULBOUND_STATUSES
from database import (
    esc, fmt_num, fmt_smart, short_num, get_user, mark_dirty, user_tag,
    find_target_id, get_item_base_price, is_no_fee_status, grant_status,
    add_stat, add_recent_partner, get_recent_partners,
    market_listings, save_market_listing, delete_market_listing
)
from keyboards import main_menu_kb

router = Router()
active_trades: dict[str, dict] = {}

class TradeStates(StatesGroup):
    waiting_partner = State()
    waiting_coins = State()
    waiting_case_qty = State()
    waiting_mkt_price = State()

def empty_lot() -> dict:
    return {"coins": 0, "statuses": [], "cases": {}}

def calc_lot_fees(lot: dict) -> dict:
    coin_fee = int(lot["coins"] * 0.05) if lot["coins"] > 0 else 0
    case_tax = {}
    token_comp = 0
    for cname, qty in lot["cases"].items():
        if qty <= 0:
            continue
        c_fee = int(qty * 0.05)
        if c_fee > 0:
            case_tax[cname] = c_fee
        else:
            token_comp += int(get_item_base_price("case", cname) * qty * 0.05)

    for st in lot["statuses"]:
        if not is_no_fee_status(st):
            token_comp += int(get_item_base_price("status", st) * 0.05)

    return {
        "coin_fee": coin_fee,
        "net_coins": lot["coins"] - coin_fee,
        "case_tax": case_tax,
        "token_comp": token_comp,
    }
def format_lot(lot: dict, fees: dict, net: bool = False) -> str:
    items = []
    if not net:
        if lot["coins"] > 0:
            items.append(f"💰 <b>{fmt_smart(lot['coins'])}</b> (получит: {short_num(fees['net_coins'])})")
        for st in lot["statuses"]:
            no_fee = " <i>(0% комса)</i>" if is_no_fee_status(st) else ""
            items.append(f"👑 <b>{esc(st)}</b>{no_fee}")
        for cname, qty in lot["cases"].items():
            if qty > 0:
                items.append(f"📦 <b>{esc(cname)} ×{qty}</b>")
    else:
        if fees["net_coins"] > 0:
            items.append(f"💰 <b>{fmt_smart(fees['net_coins'])}</b>")
        for st in lot["statuses"]:
            items.append(f"👑 <b>{esc(st)}</b>")
        for cname, qty in lot["cases"].items():
            net_q = qty - fees["case_tax"].get(cname, 0)
            if net_q > 0:
                items.append(f"📦 <b>{esc(cname)} ×{net_q}</b>")
    return "\n".join(f"• {x}" for x in items) if items else "• Ничего"

def refund_lot(uid: str, lot: dict, fees: dict):
    u = get_user(uid)
    u["balance"] += lot["coins"] + fees["token_comp"]
    for st in lot["statuses"]:
        grant_status(u, st, equip=False)
    for cname, qty in lot["cases"].items():
        if qty > 0:
            u["owned_cases"][cname] = int(u["owned_cases"].get(cname, 0)) + qty
    mark_dirty(uid, u)

def deliver_lot(to_uid: str, lot: dict, fees: dict):
    u = get_user(to_uid)
    u["balance"] += fees["net_coins"]
    for st in lot["statuses"]:
        grant_status(u, st, equip=True)
    for cname, qty in lot["cases"].items():
        net_q = qty - fees["case_tax"].get(cname, 0)
        if net_q > 0:
            u["owned_cases"][cname] = int(u["owned_cases"].get(cname, 0)) + net_q
    add_stat(u, "trades", 1)
    mark_dirty(to_uid, u)

    adm_coins = fees["coin_fee"] + fees["token_comp"]
    if adm_coins > 0 or fees["case_tax"]:
        adm = get_user(ADMIN_ID)
        adm["balance"] += adm_coins
        for cname, tq in fees["case_tax"].items():
            adm["owned_cases"][cname] = int(adm["owned_cases"].get(cname, 0)) + tq
        mark_dirty(ADMIN_ID, adm)

def refund_all_active_trades():
    for tid in list(active_trades.keys()):
        tr = active_trades.pop(tid, None)
        if not tr:
            continue
        if tr["state"] in ("wait2", "edit2"):
            refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
        elif tr["state"] == "wait1":
            refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
            refund_lot(tr["to_id"], tr["lot2"], calc_lot_fees(tr["lot2"]))
def render_trade_editor(tr: dict, editor_uid: str) -> tuple[str, InlineKeyboardMarkup]:
    is_cnt = (editor_uid == tr["to_id"])
    lot = tr["lot2"] if is_cnt else tr["lot1"]
    fees = calc_lot_fees(lot)
    partner = tr["from_id"] if is_cnt else tr["to_id"]

    head = f"🔄 <b>Встречный трейд</b> с {user_tag(partner)}" if is_cnt else f"🤝 <b>Мульти-трейд</b> для {user_tag(partner)}"
    top = f"\n<b>Вам предлагают:</b>\n{format_lot(tr['lot1'], calc_lot_fees(tr['lot1']), net=True)}\n" if is_cnt else ""
    comp = f"\n💸 Доп. комса 5%: <b>{short_num(fees['token_comp'])}</b> 💰" if fees["token_comp"] > 0 else ""

    txt = f"{head}\n━━━━━━━━━━━━━━{top}\n<b>Вы отдаёте:</b>\n{format_lot(lot, fees, net=False)}{comp}\n━━━━━━━━━━━━━━"
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="💰 Токены", callback_data=f"tr_coins_{tr['id']}"),
                InlineKeyboardButton(text="👑 Титулы", callback_data=f"tr_st_{tr['id']}"),
                InlineKeyboardButton(text="📦 Кейсы", callback_data=f"tr_cs_{tr['id']}"),
            ],
            [
                InlineKeyboardButton(text="🔄 Сброс", callback_data=f"tr_rst_{tr['id']}"),
                InlineKeyboardButton(text="📨 Отправить", callback_data=f"tr_send_{tr['id']}"),
            ],
            [InlineKeyboardButton(text="❌ Отмена", callback_data=f"tr_can_{tr['id']}")],
        ]
    )
    return txt, kb

@router.callback_query(F.data == "emp_trade")
async def cb_trade_start(c: CallbackQuery, state: FSMContext):
    u = get_user(c.from_user)
    recent = get_recent_partners(u)
    await state.set_state(TradeStates.waiting_partner)
    await c.answer()

    rows, pair = [], []
    for r_uid in recent:
        ru = get_user(r_uid)
        lbl = f"@{ru['username']}" if ru.get("username") else f"ID {r_uid}"
        pair.append(InlineKeyboardButton(text=f"👤 {lbl}", callback_data=f"tr_quick_{r_uid}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")])

    await c.message.edit_text(
        "🤝 <b>Мульти-трейд</b>\n━━━━━━━━━━━━━━\n"
        "Нажмите на недавнего партнёра или отправьте <b>@username</b> (либо ID) игрока в чат:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
def _create_trade(sender_id: str, target_id: str) -> dict:
    tid = f"{sender_id}_{int(time.time())}"
    tr = {
        "id": tid, "from_id": sender_id, "to_id": target_id,
        "lot1": empty_lot(), "lot2": empty_lot(),
        "state": "edit1", "created": time.time(),
    }
    active_trades[tid] = tr
    add_recent_partner(get_user(sender_id), target_id)
    return tr

@router.callback_query(F.data.startswith("tr_quick_"))
async def cb_trade_quick(c: CallbackQuery, state: FSMContext):
    await state.clear()
    target_id = c.data.replace("tr_quick_", "")
    sender_id = str(c.from_user.id)
    if target_id == sender_id:
        return await c.answer("❌ Нельзя трейдиться с собой!", show_alert=True)
    tr = _create_trade(sender_id, target_id)
    await c.answer()
    txt, kb = render_trade_editor(tr, sender_id)
    await c.message.edit_text(txt, reply_markup=kb)

@router.message(TradeStates.waiting_partner)
async def handle_trade_partner(m: Message, state: FSMContext):
    await state.clear()
    sender_id = str(m.from_user.id)
    target_id = find_target_id(m.text or "")
    if not target_id or target_id == sender_id:
        return await m.answer("❌ Игрок не найден или указан свой ник!", reply_markup=main_menu_kb())
    tr = _create_trade(sender_id, target_id)
    txt, kb = render_trade_editor(tr, sender_id)
    await m.answer(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("tr_"))
async def cb_trade_actions(c: CallbackQuery, state: FSMContext):
    uid = str(c.from_user.id)
    parts = c.data.split("_")
    act = parts[1]
    tid = f"{parts[2]}_{parts[3]}" if len(parts) >= 4 else ""
    tr = active_trades.get(tid)
    if not tr:
        return await c.answer("❌ Трейд устарел!", show_alert=True)

    is_cnt = (tr["state"] == "edit2")
    lot = tr["lot2"] if is_cnt else tr["lot1"]
    u = get_user(uid)

    if act == "back":
        await c.answer()
        txt, kb = render_trade_editor(tr, uid)
        return await c.message.edit_text(txt, reply_markup=kb)

    if act == "can":
        active_trades.pop(tid, None)
        if is_cnt:
            refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
        await c.answer("Отменено")
        return await c.message.edit_text("❌ Трейд отменён.")

    if act == "rst":
        if is_cnt:
            tr["lot2"] = empty_lot()
        else:
            tr["lot1"] = empty_lot()
        await c.answer("Сброшено")
        txt, kb = render_trade_editor(tr, uid)
        return await c.message.edit_text(txt, reply_markup=kb)

    if act == "coins":
        await state.set_state(TradeStates.waiting_coins)
        await state.update_data(tid=tid)
        await c.answer()
        return await c.message.answer(f"💰 Введите сумму токенов (Баланс: <b>{fmt_smart(u['balance'])}</b>):")

    if act == "st":
        tradable = [s for s in u["owned_statuses"] if s not in SOULBOUND_STATUSES]
        if not tradable:
            return await c.answer("❌ Нет передаваемых титулов!", show_alert=True)
        if len(parts) == 5:
            idx = int(parts[4])
            if 0 <= idx < len(tradable):
                st_name = tradable[idx]
                if st_name in lot["statuses"]:
                    lot["statuses"].remove(st_name)
                else:
                    lot["statuses"].append(st_name)
        rows, pair = [], []
        for i, st_name in enumerate(tradable[:12]):
            mark = "✅ " if st_name in lot["statuses"] else "➕ "
            pair.append(InlineKeyboardButton(text=f"{mark}{st_name}", callback_data=f"tr_st_{tid}_{i}"))
            if len(pair) == 2:
                rows.append(pair)
                pair = []
        if pair:
            rows.append(pair)
        rows.append([InlineKeyboardButton(text="🔙 Готово", callback_data=f"tr_back_{tid}")])
        await c.answer()
        return await c.message.edit_text("👑 <b>Выберите титулы (от Миф. — 0% комса):</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

    if act == "cs":
        avail = [(k, v) for k, v in u["owned_cases"].items() if not k.startswith("__") and isinstance(v, int) and v > 0]
        if not avail:
            return await c.answer("❌ Нет кейсов в инвентаре!", show_alert=True)
        if len(parts) == 5:
            idx = int(parts[4])
            cname, _ = avail[idx]
            await state.set_state(TradeStates.waiting_case_qty)
            await state.update_data(tid=tid, cname=cname)
            await c.answer()
            return await c.message.answer(f"📦 Сколько <b>{esc(cname)}</b> добавить? (0 — убрать):")
        rows = [[InlineKeyboardButton(text=f"{cn} ({lot['cases'].get(cn, 0)}/{cnt})", callback_data=f"tr_cs_{tid}_{i}")] for i, (cn, cnt) in enumerate(avail[:10])]
        rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data=f"tr_back_{tid}")])
        await c.answer()
        return await c.message.edit_text("📦 <b>Выберите кейс:</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

    if act == "send":
        if lot["coins"] == 0 and not lot["statuses"] and not any(v > 0 for v in lot["cases"].values()):
            return await c.answer("⚠️ Добавьте хотя бы 1 предмет или токены!", show_alert=True)
        fees = calc_lot_fees(lot)
        need = lot["coins"] + fees["token_comp"]
        if u["balance"] < need:
            return await c.answer(f"❌ Нужно {short_num(need)} 💰!", show_alert=True)
        if any(st not in u["owned_statuses"] for st in lot["statuses"]):
            return await c.answer("❌ Не хватает титула!", show_alert=True)
        if any(int(u["owned_cases"].get(cn, 0)) < qty for cn, qty in lot["cases"].items()):
            return await c.answer("❌ Не хватает кейсов!", show_alert=True)

        u["balance"] -= need
        for st in lot["statuses"]:
            u["owned_statuses"].remove(st)
        if u["status"] not in u["owned_statuses"]:
            u["status"] = u["owned_statuses"][-1] if u["owned_statuses"] else "👶 Новичок"
        for cn, qty in lot["cases"].items():
            u["owned_cases"][cn] -= qty
            if u["owned_cases"][cn] <= 0:
                del u["owned_cases"][cn]
        mark_dirty(uid, u)

        if not is_cnt:
            tr["state"] = "wait2"
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Принять", callback_data=f"tr_acc_{tid}"), InlineKeyboardButton(text="🔄 Встречный", callback_data=f"tr_cnt_{tid}")],
                [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"tr_dec_{tid}")],
            ])
            await c.bot.send_message(int(tr["to_id"]), f"🤝 <b>Мульти-трейд от {user_tag(uid)}!</b>\n━━━━━━━━━━━━━━\n<b>Вы получите:</b>\n{format_lot(lot, fees, net=True)}", reply_markup=kb)
            await c.answer("📨 Отправлено!")
            return await c.message.edit_text(f"📨 Оффер отправлен {user_tag(tr['to_id'])}!")

        tr["state"] = "wait1"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"tr_acc_{tid}"), InlineKeyboardButton(text="❌ Отклонить", callback_data=f"tr_dec_{tid}")]])
        await c.bot.send_message(
            int(tr["from_id"]),
            f"🔄 <b>Встречный трейд от {user_tag(uid)}!</b>\n━━━━━━━━━━━━━━\n"
            f"<b>Вы отдаёте:</b>\n{format_lot(tr['lot1'], calc_lot_fees(tr['lot1']), net=False)}\n\n"
            f"<b>Вы получите:</b>\n{format_lot(lot, fees, net=True)}",
            reply_markup=kb
        )
        await c.answer("🔄 Отправлено!")
        return await c.message.edit_text(f"🔄 Встречный оффер отправлен {user_tag(tr['from_id'])}!")

    if act == "cnt":
        if tr["state"] != "wait2" or tr["to_id"] != uid:
            return await c.answer("❌ Недоступно.", show_alert=True)
        tr["state"] = "edit2"
        await c.answer()
        txt, kb = render_trade_editor(tr, uid)
        return await c.message.edit_text(txt, reply_markup=kb)

    if act == "dec":
        active_trades.pop(tid, None)
        if tr["state"] in ("wait2", "edit2"):
            refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
        elif tr["state"] == "wait1":
            refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
            refund_lot(tr["to_id"], tr["lot2"], calc_lot_fees(tr["lot2"]))
        await c.answer("Отклонено")
        return await c.message.edit_text("❌ Трейд отменён, вещи возвращены.")

    if act == "acc":
        if tr["state"] == "wait2" and tr["to_id"] == uid:
            active_trades.pop(tid, None)
            deliver_lot(tr["to_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
            s1 = get_user(tr["from_id"])
            add_stat(s1, "trades", 1)
            mark_dirty(tr["from_id"], s1)
            await c.answer("✅ Трейд завершён!", show_alert=True)
            await c.bot.send_message(int(tr["from_id"]), f"🤝 {user_tag(uid)} принял ваш трейд!")
            return await c.message.edit_text("✅ <b>Трейд успешно выполнен!</b>")
        if tr["state"] == "wait1" and tr["from_id"] == uid:
            active_trades.pop(tid, None)
            deliver_lot(tr["to_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
            deliver_lot(tr["from_id"], tr["lot2"], calc_lot_fees(tr["lot2"]))
            await c.answer("✅ Обмен завершён!", show_alert=True)
            await c.bot.send_message(int(tr["to_id"]), f"🤝 {user_tag(uid)} подтвердил встречный обмен!")
            return await c.message.edit_text("✅ <b>Взаимный обмен завершён!</b>")

@router.message(TradeStates.waiting_coins)
async def handle_tr_coins(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    tr = active_trades.get(data.get("tid", ""))
    if not tr or not m.text or not m.text.isdigit():
        return await m.answer("❌ Неверная сумма!", reply_markup=main_menu_kb())
    u = get_user(m.from_user)
    val = int(m.text)
    if val < 0 or val > u["balance"]:
        return await m.answer("❌ Недостаточно токенов!", reply_markup=main_menu_kb())
    uid = str(m.from_user.id)
    lot = tr["lot2"] if tr["state"] == "edit2" else tr["lot1"]
    lot["coins"] = val
    txt, kb = render_trade_editor(tr, uid)
    await m.answer(txt, reply_markup=kb)

@router.message(TradeStates.waiting_case_qty)
async def handle_tr_case_qty(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    tr = active_trades.get(data.get("tid", ""))
    if not tr or not m.text or not m.text.isdigit():
        return await m.answer("❌ Неверное число!", reply_markup=main_menu_kb())
    u = get_user(m.from_user)
    cname = data["cname"]
    avail = int(u["owned_cases"].get(cname, 0))
    qty = int(m.text)
    if qty < 0 or qty > avail:
        return await m.answer(f"❌ Доступно только {avail} шт.!", reply_markup=main_menu_kb())
    uid = str(m.from_user.id)
    lot = tr["lot2"] if tr["state"] == "edit2" else tr["lot1"]
    if qty == 0:
        lot["cases"].pop(cname, None)
    else:
        lot["cases"][cname] = qty
    txt, kb = render_trade_editor(tr, uid)
    await m.answer(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("emp_mkt_"))
async def cb_market_list(c: CallbackQuery):
    u = get_user(c.from_user)
    page = int(c.data.split("_")[2])
    await c.answer()

    per_page = 6
    total_pages = max(1, (len(market_listings) + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page

    rows = []
    for item in market_listings[start:start + per_page]:
        is_mine = (item["seller_id"] == str(c.from_user.id))
        lbl = f"{'❌ Снять' if is_mine else '🛒'} {item['name']} ×{item['qty']} • {short_num(item['price'])}"
        rows.append([InlineKeyboardButton(text=lbl, callback_data=f"mkt_buy_{item['id']}")])

    rows.append([InlineKeyboardButton(text="➕ Выставить свой лот", callback_data="mkt_sell")])
    if total_pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"emp_mkt_{page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
        if page < total_pages - 1:
            nav.append(InlineKeyboardButton(text="➡️", callback_data=f"emp_mkt_{page + 1}"))
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")])

    await c.message.edit_text(
        f"🛒 <b>Рынок 24/7 (Лотов: {len(market_listings)})</b>\n━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\nПокупайте редкие титулы и кейсы в один клик:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
@router.callback_query(F.data.startswith("mkt_buy_"))
async def cb_market_buy(c: CallbackQuery):
    lid = c.data.replace("mkt_buy_", "")
    item = next((x for x in market_listings if x["id"] == lid), None)
    if not item:
        return await c.answer("❌ Лот уже куплен или снят!", show_alert=True)

    uid = str(c.from_user.id)
    u = get_user(uid)
    if item["seller_id"] == uid:
        market_listings.remove(item)
        await asyncio.to_thread(delete_market_listing, item)
        if item["kind"] == "status":
            grant_status(u, item["name"], equip=False)
        else:
            u["owned_cases"][item["name"]] = int(u["owned_cases"].get(item["name"], 0)) + item["qty"]
        mark_dirty(uid, u)
        await c.answer("📦 Лот снят с продажи!")
        return await cb_market_list(c)

    if u["balance"] < item["price"]:
        return await c.answer(f"❌ Нужно {short_num(item['price'])} 💰!", show_alert=True)

    market_listings.remove(item)
    await asyncio.to_thread(delete_market_listing, item)
    u["balance"] -= item["price"]
    if item["kind"] == "status":
        grant_status(u, item["name"], equip=True)
    else:
        u["owned_cases"][item["name"]] = int(u["owned_cases"].get(item["name"], 0)) + item["qty"]
    mark_dirty(uid, u)

    fee_rate = 0.0 if (item["kind"] == "status" and is_no_fee_status(item["name"])) else 0.05
    fee = int(item["price"] * fee_rate)
    seller_get = item["price"] - fee

    seller = get_user(item["seller_id"])
    seller["balance"] += seller_get
    add_stat(seller, "trades", 1)
    mark_dirty(item["seller_id"], seller)

    if fee > 0:
        adm = get_user(ADMIN_ID)
        adm["balance"] += fee
        mark_dirty(ADMIN_ID, adm)

    try:
        await c.bot.send_message(int(item["seller_id"]), f"🛒 Ваш лот <b>{esc(item['name'])}</b> куплен на Рынке за <b>+{fmt_smart(seller_get)}</b> 💰!")
    except Exception:
        pass
    await c.answer(f"🎉 Куплено: {item['name']}!", show_alert=True)
@router.callback_query(F.data == "mkt_sell")
async def cb_market_sell_menu(c: CallbackQuery):
    uid = str(c.from_user.id)
    if sum(1 for x in market_listings if x["seller_id"] == uid) >= 3:
        return await c.answer("⚠️ Максимум 3 активных лота на Рынке!", show_alert=True)
    u = get_user(uid)
    tradable = [s for s in u["owned_statuses"] if s not in SOULBOUND_STATUSES]
    avail_cs = [(k, v) for k, v in u["owned_cases"].items() if not k.startswith("__") and isinstance(v, int) and v > 0]

    rows = [[InlineKeyboardButton(text=f"👑 {st}", callback_data=f"mkt_pick_st_{i}")] for i, st in enumerate(tradable[:8])]
    rows += [[InlineKeyboardButton(text=f"📦 {cn} (×{cnt})", callback_data=f"mkt_pick_cs_{i}")] for i, (cn, cnt) in enumerate(avail_cs[:6])]
    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="emp_mkt_0")])
    await c.answer()
    await c.message.edit_text("➕ <b>Выберите предмет для продажи на Рынке:</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

@router.callback_query(F.data.startswith("mkt_pick_"))
async def cb_market_pick_item(c: CallbackQuery, state: FSMContext):
    parts = c.data.split("_")
    kind, idx = parts[2], int(parts[3])
    u = get_user(c.from_user)
    if kind == "st":
        tradable = [s for s in u["owned_statuses"] if s not in SOULBOUND_STATUSES]
        if not (0 <= idx < len(tradable)):
            return await c.answer()
        name = tradable[idx]
    else:
        avail_cs = [(k, v) for k, v in u["owned_cases"].items() if not k.startswith("__") and isinstance(v, int) and v > 0]
        if not (0 <= idx < len(avail_cs)):
            return await c.answer()
        name = avail_cs[idx][0]

    await state.set_state(TradeStates.waiting_mkt_price)
    await state.update_data(kind=kind, name=name)
    await c.answer()
    await c.message.answer(f"💵 Введите цену продажи для <b>{esc(name)}</b> (от 1 000 💰):")

@router.message(TradeStates.waiting_mkt_price)
async def handle_mkt_price(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    if not m.text or not m.text.isdigit() or int(m.text) < 1_000:
        return await m.answer("❌ Минимальная цена — 1 000 💰!", reply_markup=main_menu_kb())

    uid = str(m.from_user.id)
    u = get_user(uid)
    price = int(m.text)
    kind = "status" if data["kind"] == "st" else "case"
    name = data["name"]

    if kind == "status":
        if name not in u["owned_statuses"] or name in SOULBOUND_STATUSES:
            return await m.answer("❌ Титул недоступен!", reply_markup=main_menu_kb())
        u["owned_statuses"].remove(name)
        if u["status"] not in u["owned_statuses"]:
            u["status"] = u["owned_statuses"][-1] if u["owned_statuses"] else "👶 Новичок"
    else:
        if int(u["owned_cases"].get(name, 0)) < 1:
            return await m.answer("❌ Кейса нет в инвентаре!", reply_markup=main_menu_kb())
        u["owned_cases"][name] -= 1
        if u["owned_cases"][name] <= 0:
            del u["owned_cases"][name]

    mark_dirty(uid, u)
    item = {"id": f"{uid[-4:]}{int(time.time()) % 100000}", "seller_id": uid, "kind": kind, "qty": 1, "name": name, "price": price}
    market_listings.append(item)
    await asyncio.to_thread(save_market_listing, item)
    await m.answer(f"✅ Лот <b>{esc(name)}</b> выставлен на Рынок за <b>{fmt_smart(price)}</b> 💰!", reply_markup=main_menu_kb())

