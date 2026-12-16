import time
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from config import SHOP_STATUSES, BUSINESSES
from database import (
    esc, fmt_num, fmt_smart, short_num, get_user, mark_dirty,
    get_biz_levels, get_biz_meta, get_biz_single_hourly, calc_biz_hourly,
    get_biz_pending, get_biz_max_hours, get_bank_dep, get_bank_max_deposit,
    get_fame_level, get_fame_info, grant_status, add_stat,
    get_active_cases, is_event_active, event_time_left
)
from keyboards import empire_hub_kb, main_menu_kb
from handlers.main_hub import get_unlocked_status_count, roll_cases_fast

router = Router()

class EmpireStates(StatesGroup):
    waiting_bank_amount = State()
    waiting_case_custom = State()

@router.callback_query(F.data == "emp_back")
async def cb_emp_back(c: CallbackQuery):
    u = get_user(c.from_user)
    await c.answer()
    await c.message.edit_text(
        f"🏙️ <b>Империя и Торговля</b>\n━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\nВыберите раздел:",
        reply_markup=empire_hub_kb()
    )

def render_biz_list(u: dict) -> tuple[str, InlineKeyboardMarkup]:
    lvls = get_biz_levels(u)
    pending, _ = get_biz_pending(u)
    lines = [
        f"🏢 <b>Империя бизнесов</b>\n━━━━━━━━━━━━━━",
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰",
        f"📈 Доход: <b>{short_num(calc_biz_hourly(u))}</b> 💰/ч",
        f"🏦 В сейфе: <b>{fmt_smart(pending)}</b> 💰 <i>(лимит {get_biz_max_hours(u)} ч.)</i>",
        f"━━━━━━━━━━━━━━\nНажмите на бизнес для управления:"
    ]
    rows = [[InlineKeyboardButton(text=f"💰 Забрать сейф (+{short_num(pending)})", callback_data="biz_collect")]] if pending > 0 else []
    pair = []
    for i, b in enumerate(BUSINESSES):
        lvl = int(lvls.get(b["id"], 0))
        price = int(b["base_price"] * (1.85 ** lvl))
        pair.append(InlineKeyboardButton(text=f"{b['short']} [{lvl}] • {short_num(price)}", callback_data=f"biz_open_{i}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")])
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)
def render_biz_card(u: dict, idx: int) -> tuple[str, InlineKeyboardMarkup]:
    b = BUSINESSES[idx]
    lvl = int(get_biz_levels(u).get(b["id"], 0))
    meta = get_biz_meta(u).setdefault(b["id"], {"mgr": 0, "mkt": 0})
    mgr, mkt = int(meta.get("mgr", 0)), int(meta.get("mkt", 0))

    p1 = int(b["base_price"] * (1.85 ** lvl))
    p5 = sum(int(b["base_price"] * (1.85 ** (lvl + k))) for k in range(5))
    mgr_cost = int(b["base_price"] * 3 * (3 ** mgr))
    mkt_cost = int(b["base_price"] * 4 * (3.5 ** mkt))

    txt = (
        f"{esc(b['name'])}\n━━━━━━━━━━━━━━\n"
        f"📊 Уровень объекта: <b>{lvl} / 50</b>\n"
        f"👔 Менеджер (сейф +12ч): <b>{mgr} / 5</b>\n"
        f"📣 Маркетинг (+25% доход): <b>{mkt} / 5</b>\n"
        f"💸 Прибыль: <b>{fmt_smart(get_biz_single_hourly(u, b))}</b> 💰/ч\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n━━━━━━━━━━━━━━"
    )
    rows = []
    if lvl < 50:
        r_up = [InlineKeyboardButton(text=f"⬆️ +1 ур ({short_num(p1)})", callback_data=f"biz_up_{idx}_1")]
        if lvl + 5 <= 50:
            r_up.append(InlineKeyboardButton(text=f"⬆️ +5 ур ({short_num(p5)})", callback_data=f"biz_up_{idx}_5"))
        rows.append(r_up)
    r_sp = []
    if mgr < 5:
        r_sp.append(InlineKeyboardButton(text=f"👔 Менеджер ({short_num(mgr_cost)})", callback_data=f"biz_mgr_{idx}"))
    if mkt < 5:
        r_sp.append(InlineKeyboardButton(text=f"📣 Маркетинг ({short_num(mkt_cost)})", callback_data=f"biz_mkt_{idx}"))
    if r_sp:
        rows.append(r_sp)
    rows.append([InlineKeyboardButton(text="🔙 К списку бизнесов", callback_data="emp_biz")])
    return txt, InlineKeyboardMarkup(inline_keyboard=rows)

@router.callback_query(F.data == "emp_biz")
async def cb_biz_list(c: CallbackQuery):
    await c.answer()
    txt, kb = render_biz_list(get_user(c.from_user))
    await c.message.edit_text(txt, reply_markup=kb)

@router.callback_query(F.data == "biz_collect")
async def cb_biz_collect(c: CallbackQuery):
    u = get_user(c.from_user)
    pending, _ = get_biz_pending(u)
    if pending <= 0:
        return await c.answer("⏳ В сейфе пока пусто!", show_alert=True)
    u["balance"] += pending
    u["owned_cases"]["__biz_ts__"] = int(time.time())
    mark_dirty(c.from_user.id, u)
    await c.answer(f"💰 Собрано +{short_num(pending)}!")
    txt, kb = render_biz_list(u)
    await c.message.edit_text(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("biz_open_"))
async def cb_biz_open(c: CallbackQuery):
    idx = int(c.data.split("_")[2])
    await c.answer()
    txt, kb = render_biz_card(get_user(c.from_user), idx)
    await c.message.edit_text(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("biz_up_"))
async def cb_biz_upgrade(c: CallbackQuery):
    parts = c.data.split("_")
    idx, step = int(parts[2]), int(parts[3])
    u = get_user(c.from_user)
    b = BUSINESSES[idx]
    lvls = get_biz_levels(u)
    lvl = int(lvls.get(b["id"], 0))
    if lvl + step > 50:
        return await c.answer("⚠️ Достигнут макс. уровень 50!", show_alert=True)
    cost = sum(int(b["base_price"] * (1.85 ** (lvl + k))) for k in range(step))
    if u["balance"] < cost:
        return await c.answer(f"❌ Нужно {short_num(cost)} 💰!", show_alert=True)
    pending, _ = get_biz_pending(u)
    if pending > 0:
        u["balance"] += pending
    u["balance"] -= cost
    lvls[b["id"]] = lvl + step
    u["owned_cases"]["__biz_ts__"] = int(time.time())
    mark_dirty(c.from_user.id, u)
    await c.answer(f"✅ Уровень повышен до {lvl + step}!")
    txt, kb = render_biz_card(u, idx)
    await c.message.edit_text(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("biz_mgr_"))
async def cb_biz_mgr(c: CallbackQuery):
    idx = int(c.data.split("_")[2])
    u = get_user(c.from_user)
    b = BUSINESSES[idx]
    if int(get_biz_levels(u).get(b["id"], 0)) <= 0:
        return await c.answer("❌ Сначала купите 1 уровень!", show_alert=True)
    meta = get_biz_meta(u).setdefault(b["id"], {"mgr": 0, "mkt": 0})
    mgr = int(meta.get("mgr", 0))
    if mgr >= 5:
        return await c.answer("Макс. уровень менеджера!", show_alert=True)
    cost = int(b["base_price"] * 3 * (3 ** mgr))
    if u["balance"] < cost:
        return await c.answer(f"❌ Нужно {short_num(cost)} 💰!", show_alert=True)
    pending, _ = get_biz_pending(u)
    if pending > 0:
        u["balance"] += pending
    u["balance"] -= cost
    meta["mgr"] = mgr + 1
    u["owned_cases"]["__biz_ts__"] = int(time.time())
    mark_dirty(c.from_user.id, u)
    await c.answer(f"👔 Менеджер: Ур.{mgr + 1}!")
    txt, kb = render_biz_card(u, idx)
    await c.message.edit_text(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("biz_mkt_"))
async def cb_biz_mkt(c: CallbackQuery):
    idx = int(c.data.split("_")[2])
    u = get_user(c.from_user)
    b = BUSINESSES[idx]
    if int(get_biz_levels(u).get(b["id"], 0)) <= 0:
        return await c.answer("❌ Сначала купите 1 уровень!", show_alert=True)
    meta = get_biz_meta(u).setdefault(b["id"], {"mgr": 0, "mkt": 0})
    mkt = int(meta.get("mkt", 0))
    if mkt >= 5:
        return await c.answer("Макс. уровень маркетинга!", show_alert=True)
    cost = int(b["base_price"] * 4 * (3.5 ** mkt))
    if u["balance"] < cost:
        return await c.answer(f"❌ Нужно {short_num(cost)} 💰!", show_alert=True)
    pending, _ = get_biz_pending(u)
    if pending > 0:
        u["balance"] += pending
    u["balance"] -= cost
    meta["mkt"] = mkt + 1
    u["owned_cases"]["__biz_ts__"] = int(time.time())
    mark_dirty(c.from_user.id, u)
    await c.answer(f"📣 Маркетинг: Ур.{mkt + 1}!")
    txt, kb = render_biz_card(u, idx)
    await c.message.edit_text(txt, reply_markup=kb)

def render_bank(u: dict) -> tuple[str, InlineKeyboardMarkup]:
    dep = get_bank_dep(u)
    fame_bonus = get_fame_info(get_fame_level(u))["bank_pct"]
    max_dep = get_bank_max_deposit(u)

    if not dep:
        r12, r24 = 15 + fame_bonus, 35 + fame_bonus
        txt = (
            f"🏦 <b>Центральный Банк</b>\n━━━━━━━━━━━━━━\n"
            f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n"
            f"📊 Лимит вклада: <b>{short_num(max_dep)}</b> 💰\n"
            f"🌌 Бонус Лиги: <b>+{fame_bonus}%</b>\n━━━━━━━━━━━━━━\n"
            f"• ⏳ <b>12 ч.</b> → <b>+{r12}%</b> | • 💎 <b>24 ч.</b> → <b>+{r24}%</b>"
        )
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text=f"⏳ 12ч (+{r12}%)", callback_data="bnk_new_12"),
                    InlineKeyboardButton(text=f"💎 24ч (+{r24}%)", callback_data="bnk_new_24"),
                ],
                [InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")],
            ]
        )
        return txt, kb

    amt, rate = int(dep["amount"]), float(dep["rate"])
    payout = int(amt * (1.0 + rate))
    rem = int(dep["end_ts"]) - int(time.time())
    if rem <= 0:
        txt = f"🏦 <b>Центральный Банк</b>\n━━━━━━━━━━━━━━\n✅ <b>Вклад созрел!</b>\n💎 Выплата: <b>{fmt_smart(payout)}</b> 💰"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"💰 Забрать {short_num(payout)}", callback_data="bnk_claim")], [InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")]])
    else:
        txt = f"🏦 <b>Центральный Банк</b>\n━━━━━━━━━━━━━━\n⏳ Вклад: <b>{fmt_smart(amt)}</b> (+{int(rate * 100)}%)\n💎 Ожидается: <b>{fmt_smart(payout)}</b> 💰\n🕒 Осталось: <b>{rem // 3600} ч. {(rem % 3600) // 60} мин.</b>"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔄 Обновить", callback_data="emp_bank")], [InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")]])
    return txt, kb
@router.callback_query(F.data == "emp_bank")
async def cb_bank_menu(c: CallbackQuery):
    await c.answer()
    txt, kb = render_bank(get_user(c.from_user))
    await c.message.edit_text(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("bnk_new_"))
async def cb_bank_new(c: CallbackQuery, state: FSMContext):
    u = get_user(c.from_user)
    if get_bank_dep(u):
        return await c.answer("⚠️ У вас уже открыт вклад!", show_alert=True)
    hrs = int(c.data.split("_")[2])
    fame_bonus = get_fame_info(get_fame_level(u))["bank_pct"]
    rate = ((15 if hrs == 12 else 35) + fame_bonus) / 100.0
    max_dep = min(u["balance"], get_bank_max_deposit(u))
    if max_dep < 1_000:
        return await c.answer("❌ Минимум 1 000 💰!", show_alert=True)

    await state.set_state(EmpireStates.waiting_bank_amount)
    await state.update_data(hours=hrs, rate=rate)
    await c.answer()
    await c.message.answer(f"🏦 Введите сумму вклада на <b>{hrs} ч.</b> (+{int(rate * 100)}%)\nДоступно: <b>1 000 – {fmt_smart(max_dep)}</b> 💰:")

@router.message(EmpireStates.waiting_bank_amount)
async def handle_bank_amount(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    u = get_user(m.from_user)
    max_dep = min(u["balance"], get_bank_max_deposit(u))
    if not m.text or not m.text.isdigit() or not (1_000 <= int(m.text) <= max_dep):
        return await m.answer(f"❌ Неверная сумма! Доступно от <b>1 000</b> до <b>{fmt_smart(max_dep)}</b> 💰.", reply_markup=main_menu_kb())
    amt = int(m.text)
    u["balance"] -= amt
    u["owned_cases"]["__bank__"] = {"amount": amt, "rate": data["rate"], "end_ts": int(time.time() + data["hours"] * 3600)}
    mark_dirty(m.from_user.id, u)
    await m.answer(f"✅ Вклад на <b>{fmt_smart(amt)}</b> 💰 открыт на <b>{data['hours']} ч.</b>!", reply_markup=main_menu_kb())

@router.callback_query(F.data == "bnk_claim")
async def cb_bank_claim(c: CallbackQuery):
    u = get_user(c.from_user)
    dep = get_bank_dep(u)
    if not dep or time.time() < int(dep["end_ts"]):
        return await c.answer("⏳ Срок вклада ещё не вышел!", show_alert=True)
    payout = int(dep["amount"] * (1.0 + float(dep["rate"])))
    u["balance"] += payout
    u["owned_cases"].pop("__bank__", None)
    add_stat(u, "bank_claims", 1)
    mark_dirty(c.from_user.id, u)
    await c.answer(f"💰 Получено +{short_num(payout)}!", show_alert=True)
    txt, kb = render_bank(u)
    await c.message.edit_text(txt, reply_markup=kb)

@router.callback_query(F.data.startswith("emp_shop_"))
async def cb_shop(c: CallbackQuery):
    u = get_user(c.from_user)
    parts = c.data.split("_")
    if parts[2] == "buy":
        idx, page = int(parts[3]), int(parts[4])
        item = SHOP_STATUSES[idx]
        if item["name"] in u["owned_statuses"]:
            u["status"] = item["name"]
            mark_dirty(c.from_user.id, u)
            await c.answer(f"✅ Титул {item['name']} уже куплен — надет!")
        elif u["balance"] < item["price"]:
            return await c.answer(f"❌ Нужно {short_num(item['price'])} 💰!", show_alert=True)
        else:
            u["balance"] -= item["price"]
            grant_status(u, item["name"], equip=True)
            mark_dirty(c.from_user.id, u)
            await c.answer(f"🎉 Куплен титул {item['name']}!", show_alert=True)
    else:
        page = int(parts[2])
        await c.answer()

    per_page = 6
    total_pages = max(1, (len(SHOP_STATUSES) + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page

    rows, pair = [], []
    for i in range(start, min(start + per_page, len(SHOP_STATUSES))):
        st = SHOP_STATUSES[i]
        owned = st["name"] in u["owned_statuses"]
        lbl = f"✅ {st['name']}" if owned else f"{st['name']} • {short_num(st['price'])}"
        pair.append(InlineKeyboardButton(text=lbl, callback_data=f"emp_shop_buy_{i}_{page}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"emp_shop_{page - 1}"))
    nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"emp_shop_{page + 1}"))
    rows.append(nav)
    rows.append([InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")])

    await c.message.edit_text(
        f"👑 <b>Магазин титулов</b>\n━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n🏅 Активен: <b>{esc(u['status'])}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
@router.callback_query(F.data.startswith("emp_cases_"))
async def cb_cases_menu(c: CallbackQuery):
    u = get_user(c.from_user)
    active_c = list(get_active_cases().items())
    page = int(c.data.split("_")[2])
    await c.answer()

    per_page = 6
    total_pages = max(1, (len(active_c) + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page

    rows, pair = [], []
    for i in range(start, min(start + per_page, len(active_c))):
        ckey, cobj = active_c[i]
        pair.append(InlineKeyboardButton(text=f"{cobj['short']} • {short_num(cobj['price'])}", callback_data=f"cs_pick_{ckey}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)

    if total_pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"emp_cases_{page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
        if page < total_pages - 1:
            nav.append(InlineKeyboardButton(text="➡️", callback_data=f"emp_cases_{page + 1}"))
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="🔙 В Империю", callback_data="emp_back")])

    ev_line = f"\n🌌 <b>Ивент активен!</b> Осталось: <b>{event_time_left()}</b>" if is_event_active() else ""
    await c.message.edit_text(
        f"📦 <b>Магазин кейсов</b>\n━━━━━━━━━━━━━━\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰{ev_line}\nВыберите кейс:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )

@router.callback_query(F.data.startswith("cs_pick_"))
async def cb_case_pick(c: CallbackQuery):
    ckey = c.data.replace("cs_pick_", "")
    cobj = get_active_cases().get(ckey)
    if not cobj:
        return await c.answer("❌ Кейс недоступен!", show_alert=True)
    u = get_user(c.from_user)
    got_s, tot_s = get_unlocked_status_count(u, cobj)
    lim_txt = "🔓 Безлимит на открытие открыт!" if got_s >= tot_s else f"🔒 Статусы кейса: {got_s}/{tot_s} (лимит до 1 000 за раз)"
    await c.answer()

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🎉 ×1", callback_data=f"cs_buy_{ckey}_now_1"),
                InlineKeyboardButton(text="🎉 ×10", callback_data=f"cs_buy_{ckey}_now_10"),
                InlineKeyboardButton(text="🎉 ×100", callback_data=f"cs_buy_{ckey}_now_100"),
            ],
            [
                InlineKeyboardButton(text="🎒 В инв. ×10", callback_data=f"cs_buy_{ckey}_inv_10"),
                InlineKeyboardButton(text="🎒 В инв. ×100", callback_data=f"cs_buy_{ckey}_inv_100"),
            ],
            [
                InlineKeyboardButton(text="✍️ Открыть своё число", callback_data=f"cs_cust_{ckey}_now"),
                InlineKeyboardButton(text="✍️ В инв. своё число", callback_data=f"cs_cust_{ckey}_inv"),
            ],
            [InlineKeyboardButton(text="🔙 К кейсам", callback_data="emp_cases_0")],
        ]
    )
    await c.message.edit_text(
        f"📦 <b>{esc(cobj['name'])}</b>\n━━━━━━━━━━━━━━\n💰 Цена за 1 шт.: <b>{fmt_smart(cobj['price'])}</b>\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n{lim_txt}",
        reply_markup=kb
    )
@router.callback_query(F.data.startswith("cs_buy_"))
async def cb_case_buy(c: CallbackQuery):
    parts = c.data.split("_")
    ckey, mode, qty = parts[2], parts[3], int(parts[4])
    cobj = get_active_cases().get(ckey)
    if not cobj:
        return await c.answer("❌ Кейс недоступен!", show_alert=True)
    u = get_user(c.from_user)
    total = cobj["price"] * qty
    if u["balance"] < total:
        return await c.answer(f"❌ Нужно {short_num(total)} 💰!", show_alert=True)

    if mode == "now":
        got_s, tot_s = get_unlocked_status_count(u, cobj)
        if got_s < tot_s and qty > 1_000:
            return await c.answer("⚠️ Лимит до 1 000 шт. пока не выбиты все статусы!", show_alert=True)
        u["balance"] -= total
        res_txt = roll_cases_fast(u, cobj, qty)
        mark_dirty(c.from_user.id, u)
        await c.answer(f"🎉 Открыто ×{qty}!")
        return await c.message.edit_text(
            res_txt,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 К кейсу", callback_data=f"cs_pick_{ckey}")]])
        )

    u["balance"] -= total
    cname = cobj["name"]
    u["owned_cases"][cname] = int(u["owned_cases"].get(cname, 0)) + qty
    mark_dirty(c.from_user.id, u)
    await c.answer(f"🎒 Добавлено ×{qty} в инвентарь!", show_alert=True)

@router.callback_query(F.data.startswith("cs_cust_"))
async def cb_case_custom_ask(c: CallbackQuery, state: FSMContext):
    parts = c.data.split("_")
    ckey, mode = parts[2], parts[3]
    cobj = get_active_cases().get(ckey)
    if not cobj:
        return await c.answer()
    await state.set_state(EmpireStates.waiting_case_custom)
    await state.update_data(ckey=ckey, mode=mode)
    await c.answer()
    act = "открыть сразу" if mode == "now" else "положить в инвентарь"
    await c.message.answer(f"✍️ Введите количество <b>{esc(cobj['name'])}</b>, чтобы <b>{act}</b>:")

@router.message(EmpireStates.waiting_case_custom)
async def handle_case_custom_input(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    if not m.text or not m.text.isdigit() or int(m.text) <= 0:
        return await m.answer("❌ Введите положительное число!", reply_markup=main_menu_kb())
    qty = int(m.text)
    cobj = get_active_cases().get(data["ckey"])
    if not cobj:
        return await m.answer("❌ Кейс недоступен.", reply_markup=main_menu_kb())

    u = get_user(m.from_user)
    if data["mode"] == "now":
        got_s, tot_s = get_unlocked_status_count(u, cobj)
        if got_s < tot_s and qty > 1_000:
            return await m.answer(
                f"⚠️ Пока не выбиты все статусы кейса ({got_s}/{tot_s}), максимум за раз — <b>1 000 шт.</b>!",
                reply_markup=main_menu_kb()
            )

    total = cobj["price"] * qty
    if u["balance"] < total:
        return await m.answer(f"❌ Недостаточно средств! Нужно <b>{fmt_smart(total)}</b> 💰.", reply_markup=main_menu_kb())
    u["balance"] -= total
    if data["mode"] == "now":
        res_txt = roll_cases_fast(u, cobj, qty)
        mark_dirty(m.from_user.id, u)
        return await m.answer(res_txt, reply_markup=main_menu_kb())

    cname = cobj["name"]
    u["owned_cases"][cname] = int(u["owned_cases"].get(cname, 0)) + qty
    mark_dirty(m.from_user.id, u)
    await m.answer(f"🎒 <b>{esc(cname)} ×{fmt_num(qty)}</b> добавлен в инвентарь!", reply_markup=main_menu_kb())

