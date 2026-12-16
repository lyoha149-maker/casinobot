import asyncio
import random
import time
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from config import ADMIN_ID
from database import (
    esc, fmt_num, fmt_smart, short_num, get_user, mark_dirty, user_tag,
    find_target_id, add_stat, add_recent_partner, get_recent_partners
)
from keyboards import main_menu_kb, games_hub_kb

router = Router()
active_solo: dict[int, dict] = {}
active_duels: dict[str, dict] = {}

class GameStates(StatesGroup):
    waiting_bet = State()
    waiting_duel_target = State()
    waiting_duel_bet = State()

GAME_TITLES = {
    "bounds": "🎯 Границы x50", "mines": "💣 Сапёр", "crash": "🚀 Краш",
    "bj": "🃏 Блэкджек (21)", "tower": "🪜 Башня", "slots": "🎰 Слоты 777",
    "math": "🧠 Мозговой Штурм", "safe": "🔐 Взлом Сейфа", "dice": "🎲 Кости", "roul": "🎡 Рулетка",
}

def refund_all_active_games():
    for uid in list(active_solo.keys()):
        g = active_solo.pop(uid, None)
        if g and g.get("bet", 0) > 0:
            u = get_user(uid)
            u["balance"] += g["bet"]
            mark_dirty(uid, u)
    for did in list(active_duels.keys()):
        dl = active_duels.pop(did, None)
        if not dl:
            continue
        if dl["state"] == "pending":
            u1 = get_user(dl["from_id"])
            u1["balance"] += dl["bet"]
            mark_dirty(dl["from_id"], u1)
        elif dl["state"] in ("playing", "rematch"):
            for pid in (dl["from_id"], dl["to_id"]):
                up = get_user(pid)
                up["balance"] += dl["bet"]
                mark_dirty(pid, up)

def replay_solo_kb(gkey: str, bet: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🔄 Ещё раз ({short_num(bet)} 💰)", callback_data=f"gm_re_{gkey}_{bet}")],
        [InlineKeyboardButton(text="🎰 Все игры", callback_data="gm_hub")],
    ])
@router.callback_query(F.data == "gm_hub")
async def cb_games_hub(c: CallbackQuery):
    active_solo.pop(c.from_user.id, None)
    u = get_user(c.from_user)
    await c.answer()
    await c.message.edit_text(
        f"🎰 <b>Игровой зал (10 режимов + PvP)</b>\n━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\nВыберите игру:",
        reply_markup=games_hub_kb()
    )

@router.callback_query(F.data.startswith("gm_") & ~F.data.startswith("gm_re_"))
async def cb_select_solo(c: CallbackQuery, state: FSMContext):
    gkey = c.data.replace("gm_", "")
    if gkey not in GAME_TITLES:
        return await c.answer()
    u = get_user(c.from_user)
    if u["balance"] <= 0:
        return await c.answer("❌ На балансе 0 💰!", show_alert=True)

    await state.set_state(GameStates.waiting_bet)
    await state.update_data(gkey=gkey)
    await c.answer()

    b_all = u["balance"]
    b_half, b_10 = max(1, b_all // 2), max(1, b_all // 10)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"10% ({short_num(b_10)})", callback_data=f"gm_re_{gkey}_{b_10}"),
            InlineKeyboardButton(text=f"50% ({short_num(b_half)})", callback_data=f"gm_re_{gkey}_{b_half}"),
            InlineKeyboardButton(text=f"All-in ({short_num(b_all)})", callback_data=f"gm_re_{gkey}_{b_all}"),
        ],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="gm_hub")],
    ])
    await c.message.edit_text(
        f"🎮 <b>{GAME_TITLES[gkey]}</b>\n━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\nВыберите ставку или введите число:",
        reply_markup=kb
    )

@router.message(GameStates.waiting_bet)
async def handle_solo_bet_text(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    if not m.text or not m.text.isdigit() or int(m.text) <= 0:
        return await m.answer("❌ Введите ставку цифрами!", reply_markup=main_menu_kb())
    await start_solo_round(m, m.from_user.id, data["gkey"], int(m.text), edit=False)

@router.callback_query(F.data.startswith("gm_re_"))
async def cb_solo_quick_bet(c: CallbackQuery, state: FSMContext):
    await state.clear()
    parts = c.data.split("_")
    await c.answer()
    await start_solo_round(c.message, c.from_user.id, parts[2], int(parts[3]), edit=True)

async def send_or_edit(msg: Message, text: str, kb: InlineKeyboardMarkup, edit: bool):
    if edit:
        try:
            return await msg.edit_text(text, reply_markup=kb)
        except Exception:
            pass
    return await msg.answer(text, reply_markup=kb)
async def start_solo_round(msg: Message, uid: int, gkey: str, bet: int, edit: bool):
    u = get_user(uid)
    if bet <= 0 or bet > u["balance"]:
        return await send_or_edit(
            msg, f"❌ Недостаточно токенов! Баланс: <b>{fmt_smart(u['balance'])}</b> 💰",
            InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎰 Все игры", callback_data="gm_hub")]]), edit
        )
    u["balance"] -= bet
    mark_dirty(uid, u)

    if gkey == "bounds":
        active_solo[uid] = {
            "gkey": "bounds", "bet": bet, "secret": random.randint(1, 100),
            "min": 1, "max": 100, "step": 0, "mults": [50.0, 22.0, 10.0, 4.5, 2.3, 1.5]
        }
        return await send_or_edit(
            msg, f"🎯 <b>Границы x50</b> | Ставка: <b>{short_num(bet)}</b> 💰\nЗагадано число от <b>1 до 100</b>. Попытка 1/6 (<b>x50</b>).\nВведите число в чат:",
            InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏳️ Сдаться", callback_data="gm_hub")]]), edit
        )

    if gkey == "mines":
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💣 3 бомбы", callback_data="mn_cfg_3"), InlineKeyboardButton(text="💣 5 бомб", callback_data="mn_cfg_5")],
            [InlineKeyboardButton(text="💣 10 бомб", callback_data="mn_cfg_10"), InlineKeyboardButton(text="💣 15 бомб", callback_data="mn_cfg_15")],
        ])
        active_solo[uid] = {"gkey": "mines", "bet": bet}
        return await send_or_edit(msg, f"💣 <b>Сапёр 5×5</b> | Ставка: <b>{short_num(bet)}</b> 💰\nВыберите число бомб:", kb, edit)

    if gkey == "crash":
        active_solo[uid] = {"gkey": "crash", "bet": bet, "mult": 1.0, "step": 0}
        return await send_or_edit(
            msg, f"🚀 <b>Краш-Ракета</b> | Ставка: <b>{short_num(bet)}</b> 💰\nГотовы к запуску?",
            InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🚀 Взлёт (шаг 1)", callback_data="cr_fly")]]), edit
        )

    if gkey == "bj":
        deck = _new_deck()
        p_hand, d_hand = [deck.pop(), deck.pop()], [deck.pop(), deck.pop()]
        if _hand_val(p_hand) == 21:
            win = int(bet * 2.5)
            u["balance"] += win
            add_stat(u, "casino_wins", 1)
            mark_dirty(uid, u)
            return await send_or_edit(msg, f"🃏 <b>НАТУРАЛЬНЫЙ БЛЭКДЖЕК (21)!</b>\nВаши карты: {_fmt_cards(p_hand)}\n💰 Выигрыш: <b>+{fmt_smart(win)}</b> (x2.5)!", replay_solo_kb("bj", bet), edit)
        active_solo[uid] = {"gkey": "bj", "bet": bet, "deck": deck, "p": p_hand, "d": d_hand, "first": True}
        return await send_or_edit(msg, _render_bj_text(active_solo[uid]), _bj_kb(u["balance"] >= bet), edit)

    if gkey == "tower":
        active_solo[uid] = {"gkey": "tower", "bet": bet, "floor": 0, "mults": [1.4, 2.0, 2.9, 4.2, 6.5, 10.0]}
        return await send_or_edit(msg, _render_tower_text(active_solo[uid]), _tower_kb(0, bet, 1.0), edit)

    if gkey == "slots":
        syms = ["🍒", "🍋", "🍇", "💎", "7️⃣"]
        r = random.choices(syms, weights=[35, 30, 20, 10, 5], k=3)
        mult = 0.0
        if r[0] == r[1] == r[2]:
            mult = {"🍒": 3.0, "🍋": 4.0, "🍇": 6.0, "💎": 12.0, "7️⃣": 25.0}[r[0]]
        elif r[0] == r[1] or r[1] == r[2] or r[0] == r[2]:
            mult = 0.5
        win = int(bet * mult)
        if win > 0:
            u["balance"] += win
            if mult >= 1.0:
                add_stat(u, "casino_wins", 1)
            mark_dirty(uid, u)
        res_line = f"🎉 Выигрыш: <b>+{fmt_smart(win)}</b> (x{mult})!" if win > 0 else "💨 Не повезло!"
        return await send_or_edit(
            msg,
            f"🎰 <b>Слоты 777</b> | Ставка: <b>{short_num(bet)}</b> 💰\n━━━━━━━━━━━━━━\n[ {r[0]} | {r[1]} | {r[2]} ]\n━━━━━━━━━━━━━━\n{res_line}\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰",
            replay_solo_kb("slots", bet), edit
        )

    if gkey == "math":
        st = {"gkey": "math", "bet": bet, "round": 1, "mult": 1.0, "token": random.randint(1000, 999999)}
        active_solo[uid] = st
        return await _send_math_round(msg, uid, st, edit)

    if gkey == "safe":
        active_solo[uid] = {
            "gkey": "safe", "bet": bet, "code": "".join(random.sample("0123456789", 3)),
            "buf": "", "history": [], "mults": [15.0, 6.0, 3.0, 1.8]
        }
        return await send_or_edit(msg, _render_safe_text(active_solo[uid]), _safe_kb(), edit)

    if gkey == "dice":
        active_solo[uid] = {"gkey": "dice", "bet": bet}
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="1–3 (x2)", callback_data="dc_low"), InlineKeyboardButton(text="4–6 (x2)", callback_data="dc_high")],
            [InlineKeyboardButton(text=str(i), callback_data=f"dc_{i}") for i in range(1, 7)],
        ])
        return await send_or_edit(msg, f"🎲 <b>Кости</b> | Ставка: <b>{short_num(bet)}</b> 💰\nВыберите исход:", kb, edit)

    if gkey == "roul":
        active_solo[uid] = {"gkey": "roul", "bet": bet}
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔴 Красный (x2)", callback_data="rl_red"), InlineKeyboardButton(text="⚫ Чёрный (x2)", callback_data="rl_blk")],
            [InlineKeyboardButton(text="🧶 Мохнатый (x5)", callback_data="rl_fur")],
        ])
        return await send_or_edit(msg, f"🎡 <b>Рулетка</b> | Ставка: <b>{short_num(bet)}</b> 💰\nВыберите сектор:", kb, edit)

@router.message(F.text.regexp(r"^\d{1,3}$"))
async def handle_bounds_guess(m: Message):
    uid = m.from_user.id
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "bounds":
        return
    g, sec = int(m.text), st["secret"]
    mult = st["mults"][st["step"]]
    u = get_user(uid)

    if g == sec:
        active_solo.pop(uid, None)
        win = int(st["bet"] * mult)
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        return await m.answer(
            f"🔥 <b>ТОЧНО В ЦЕЛЬ!</b> Число: <b>{sec}</b>\n💰 Выигрыш: <b>+{fmt_smart(win)}</b> (x{mult})!\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰",
            reply_markup=replay_solo_kb("bounds", st["bet"])
        )

    st["step"] += 1
    if st["step"] >= len(st["mults"]):
        active_solo.pop(uid, None)
        return await m.answer(f"💀 Попытки закончились! Было загадано: <b>{sec}</b>.", reply_markup=replay_solo_kb("bounds", st["bet"]))

    if st["min"] <= g <= st["max"]:
        if g < sec:
            st["min"], hint = g + 1, "⬆️ БОЛЬШЕ"
        else:
            st["max"], hint = g - 1, "⬇️ МЕНЬШЕ"
    else:
        hint = "⚠️ Вне границ!"
    await m.answer(f"{hint} | Границы: <b>{st['min']}–{st['max']}</b>\nПопытка {st['step'] + 1}/6 | Икс: <b>x{st['mults'][st['step']]}</b>")

def _mines_kb(st: dict) -> InlineKeyboardMarkup:
    rows = []
    for r in range(5):
        row = []
        for col in range(5):
            idx = r * 5 + col
            row.append(InlineKeyboardButton(text="💎" if idx in st["opened"] else "⬜", callback_data="noop" if idx in st["opened"] else f"mn_c_{idx}"))
        rows.append(row)
    if st["opened"]:
        win = int(st["bet"] * st["mult"])
        rows.append([InlineKeyboardButton(text=f"💰 Забрать {short_num(win)} (x{st['mult']})", callback_data="mn_cash")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.callback_query(F.data.startswith("mn_"))
async def cb_mines(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "mines":
        return await c.answer("❌ Игра завершена!", show_alert=True)
    parts = c.data.split("_")
    u = get_user(uid)

    if parts[1] == "cfg":
        bcnt = int(parts[2])
        st.update({"bombs": set(random.sample(range(25), bcnt)), "bcnt": bcnt, "opened": set(), "mult": 1.0})
        await c.answer()
        return await c.message.edit_text(f"💣 <b>Сапёр</b> | Бомб: <b>{bcnt}</b> | Икс: <b>x1.0</b>", reply_markup=_mines_kb(st))

    if parts[1] == "cash":
        active_solo.pop(uid, None)
        win = int(st["bet"] * st["mult"])
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        await c.answer(f"💰 +{short_num(win)}!")
        return await c.message.edit_text(f"💰 <b>Вы забрали: +{fmt_smart(win)}</b> (x{st['mult']})!", reply_markup=replay_solo_kb("mines", st["bet"]))

    idx = int(parts[2])
    if idx in st["bombs"]:
        active_solo.pop(uid, None)
        await c.answer("💥 БАБАХ!")
        return await c.message.edit_text(f"💥 <b>МИНА!</b> Ставка <b>{short_num(st['bet'])}</b> сгорела.", reply_markup=replay_solo_kb("mines", st["bet"]))

    st["opened"].add(idx)
    safe_left = 25 - st["bcnt"] - (len(st["opened"]) - 1)
    tot_left = 25 - (len(st["opened"]) - 1)
    st["mult"] = round(st["mult"] * (tot_left / safe_left) * 0.96, 2)
    await c.answer(f"💎 x{st['mult']}")
    await c.message.edit_text(f"💣 <b>Сапёр</b> | Бомб: <b>{st['bcnt']}</b> | Икс: <b>x{st['mult']}</b>", reply_markup=_mines_kb(st))
@router.callback_query(F.data.startswith("cr_"))
async def cb_crash(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "crash":
        return await c.answer("❌ Игра завершена!", show_alert=True)
    u = get_user(uid)

    if c.data == "cr_cash":
        active_solo.pop(uid, None)
        win = int(st["bet"] * st["mult"])
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        await c.answer(f"💰 +{short_num(win)}!")
        return await c.message.edit_text(f"🚀 <b>Успешный прыжок!</b> Выигрыш: <b>+{fmt_smart(win)}</b> (x{st['mult']})!", reply_markup=replay_solo_kb("crash", st["bet"]))

        if st["step"] > 0 and random.random() < min(0.55, 0.14 + st["step"] * 0.04):
        active_solo.pop(uid, None)
        await c.answer("💥 ВЗРЫВ!")
        return await c.message.edit_text(f"💥 <b>Ракета взорвалась на x{st['mult']}!</b> Ставка сгорела.", reply_markup=replay_solo_kb("crash", st["bet"]))

    st["step"] += 1
    st["mult"] = round(st["mult"] * random.uniform(1.22, 1.48), 2)
    win = int(st["bet"] * st["mult"])
    await c.answer(f"🚀 x{st['mult']}!")
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🚀 Лететь дальше", callback_data="cr_fly"),
        InlineKeyboardButton(text=f"💰 Забрать {short_num(win)}", callback_data="cr_cash"),
    ]])
    await c.message.edit_text(f"🚀 <b>Ракета в полёте!</b>\nТекущий икс: <b>x{st['mult']}</b>\nВ банке: <b>{fmt_smart(win)}</b> 💰", reply_markup=kb)

def _new_deck() -> list[str]:
    deck = [f"{r}{s}" for r in ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A") for s in ("♠️", "♥️", "♦️", "♣️")]
    random.shuffle(deck)
    return deck

def _hand_val(hand: list[str]) -> int:
    tot, aces = 0, 0
    for card in hand:
        r = card[:-2]
        if r in ("J", "Q", "K"):
            tot += 10
        elif r == "A":
            tot += 11
            aces += 1
        else:
            tot += int(r)
    while tot > 21 and aces > 0:
        tot -= 10
        aces -= 1
    return tot

def _fmt_cards(hand: list[str]) -> str:
    return " ".join(hand) + f" (<b>{_hand_val(hand)}</b>)"

def _render_bj_text(st: dict) -> str:
    return f"🃏 <b>Блэкджек (21)</b> | Ставка: <b>{short_num(st['bet'])}</b> 💰\n━━━━━━━━━━━━━━\n🤵 Дилер: {st['d'][0]} 🂠\n👤 Вы: {_fmt_cards(st['p'])}"

def _bj_kb(can_double: bool) -> InlineKeyboardMarkup:
    row = [InlineKeyboardButton(text="➕ Ещё", callback_data="bj_hit"), InlineKeyboardButton(text="🛑 Хватит", callback_data="bj_stand")]
    if can_double:
        row.append(InlineKeyboardButton(text="💰 Удвоить", callback_data="bj_dbl"))
    return InlineKeyboardMarkup(inline_keyboard=[row])

@router.callback_query(F.data.startswith("bj_"))
async def cb_blackjack(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "bj":
        return await c.answer("❌ Партия завершена!", show_alert=True)
    u = get_user(uid)
    act = c.data.replace("bj_", "")

    if act == "dbl":
        if not st["first"] or u["balance"] < st["bet"]:
            return await c.answer("❌ Нельзя удвоить!", show_alert=True)
        u["balance"] -= st["bet"]
        st["bet"] *= 2
        mark_dirty(uid, u)
        st["p"].append(st["deck"].pop())
        act = "stand"
    elif act == "hit":
        st["first"] = False
        st["p"].append(st["deck"].pop())
        if _hand_val(st["p"]) >= 21:
            act = "stand"
        else:
            await c.answer()
            return await c.message.edit_text(_render_bj_text(st), reply_markup=_bj_kb(False))

    if act == "stand":
        active_solo.pop(uid, None)
        pv = _hand_val(st["p"])
        if pv > 21:
            await c.answer("💥 Перебор!")
            return await c.message.edit_text(f"💥 <b>ПЕРЕБОР!</b>\nВаши карты: {_fmt_cards(st['p'])}\nСтавка <b>{short_num(st['bet'])}</b> сгорела.", reply_markup=replay_solo_kb("bj", st["bet"]))
        while _hand_val(st["d"]) < 17:
            st["d"].append(st["deck"].pop())
        dv = _hand_val(st["d"])
        if dv > 21 or pv > dv:
            win = st["bet"] * 2
            u["balance"] += win
            add_stat(u, "casino_wins", 1)
            mark_dirty(uid, u)
            res = f"🏆 <b>ПОБЕДА! +{fmt_smart(win)}</b> 💰"
        elif pv == dv:
            u["balance"] += st["bet"]
            mark_dirty(uid, u)
            res = "🤝 <b>Ничья!</b> Ставка возвращена."
        else:
            res = "💀 <b>Дилер выиграл!</b>"
        await c.answer()
        await c.message.edit_text(f"🃏 <b>Итоги Блэкджека</b>\n━━━━━━━━━━━━━━\n🤵 Дилер: {_fmt_cards(st['d'])}\n👤 Вы: {_fmt_cards(st['p'])}\n━━━━━━━━━━━━━━\n{res}", reply_markup=replay_solo_kb("bj", st["bet"]))

def _render_tower_text(st: dict) -> str:
    fl = st["floor"]
    nxt_m = st["mults"][fl] if fl < len(st["mults"]) else st["mults"][-1]
    return f"🪜 <b>Башня (Этаж {fl + 1}/6)</b>\nСтавка: <b>{short_num(st['bet'])}</b> | След. икс: <b>x{nxt_m}</b>\nВыберите безопасную дверь:"

def _tower_kb(floor: int, bet: int, cur_mult: float) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"🚪 {i + 1}", callback_data=f"tw_{i}") for i in range(3)]]
    if floor > 0:
        rows.append([InlineKeyboardButton(text=f"💰 Забрать {short_num(int(bet * cur_mult))} (x{cur_mult})", callback_data="tw_cash")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.callback_query(F.data.startswith("tw_"))
async def cb_tower(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "tower":
        return await c.answer("❌ Игра завершена!", show_alert=True)
    u = get_user(uid)

    if c.data == "tw_cash":
        active_solo.pop(uid, None)
        m_val = st["mults"][st["floor"] - 1]
        win = int(st["bet"] * m_val)
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        await c.answer(f"💰 +{short_num(win)}!")
        return await c.message.edit_text(f"💰 <b>Вы забрали: +{fmt_smart(win)}</b> (x{m_val})!", reply_markup=replay_solo_kb("tower", st["bet"]))

    pick = int(c.data.split("_")[1])
    if pick == random.randint(0, 2):
        active_solo.pop(uid, None)
        await c.answer("💀 Череп за дверью!")
        return await c.message.edit_text(f"💀 <b>За дверью №{pick + 1} был череп!</b> Ставка сгорела.", reply_markup=replay_solo_kb("tower", st["bet"]))

    st["floor"] += 1
    m_val = st["mults"][st["floor"] - 1]
    if st["floor"] >= len(st["mults"]):
        active_solo.pop(uid, None)
        win = int(st["bet"] * m_val)
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        await c.answer("🏆 ВЕРШИНА БАШНИ!")
        return await c.message.edit_text(f"🏆 <b>ВЫ ПРОШЛИ ВСЮ БАШНЮ!</b> Выигрыш: <b>+{fmt_smart(win)}</b> (x{m_val})!", reply_markup=replay_solo_kb("tower", st["bet"]))

    await c.answer(f"✅ Этаж пройден! x{m_val}")
    await c.message.edit_text(_render_tower_text(st), reply_markup=_tower_kb(st["floor"], st["bet"], m_val))
def _gen_math_problem(rnd: int) -> tuple[str, int, list[int]]:
    if rnd <= 2:
        a, b = random.randint(18, 79), random.randint(14, 68)
        if random.choice([True, False]):
            expr, ans = f"{a} + {b}", a + b
        else:
            if a < b:
                a, b = b, a
            expr, ans = f"{a} − {b}", a - b
    elif rnd <= 4:
        a, b = random.randint(7, 19), random.randint(4, 9)
        expr, ans = f"{a} × {b}", a * b
    else:
        a, b, c = random.randint(6, 15), random.randint(3, 8), random.randint(10, 45)
        expr, ans = f"{a} × {b} + {c}", a * b + c

    wrongs = set()
    while len(wrongs) < 3:
        delta = random.choice([-10, -4, -2, -1, 1, 2, 4, 10])
        if ans + delta > 0 and ans + delta != ans:
            wrongs.add(ans + delta)
    opts = list(wrongs) + [ans]
    random.shuffle(opts)
    return expr, ans, opts

async def _math_timeout_task(bot, chat_id: int, msg_id: int, uid: int, token: int, rnd: int):
    await asyncio.sleep(6.5)
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "math" or st.get("token") != token or st.get("round") != rnd:
        return
    active_solo.pop(uid, None)
    u = get_user(uid)
    refund = st["bet"] // 2 if rnd >= 3 else 0
    if refund > 0:
        u["balance"] += refund
        mark_dirty(uid, u)
        note = f"🛡️ Щит 3-го раунда спас половину ставки: <b>+{fmt_smart(refund)}</b> 💰"
    else:
        note = "Ставка сгорела."
    try:
        await bot.edit_message_text(f"⏱️ <b>Время вышло!</b> (лимит 6 сек.)\n{note}", chat_id, msg_id, reply_markup=replay_solo_kb("math", st["bet"]))
    except Exception:
        pass

async def _send_math_round(msg: Message, uid: int, st: dict, edit: bool):
    rnd = st["round"]
    expr, ans, opts = _gen_math_problem(rnd)
    nxt_mult = round(1.0 + rnd * 0.45 + (rnd ** 1.4) * 0.15, 2)
    st["ans"], st["nxt_mult"] = ans, nxt_mult

    rows = [
        [InlineKeyboardButton(text=str(opts[0]), callback_data=f"mt_a_{opts[0]}"), InlineKeyboardButton(text=str(opts[1]), callback_data=f"mt_a_{opts[1]}")],
        [InlineKeyboardButton(text=str(opts[2]), callback_data=f"mt_a_{opts[2]}"), InlineKeyboardButton(text=str(opts[3]), callback_data=f"mt_a_{opts[3]}")],
    ]
    if rnd > 1:
        rows.append([InlineKeyboardButton(text=f"💰 Забрать {short_num(int(st['bet'] * st['mult']))} (x{st['mult']})", callback_data="mt_cash")])

    sent = await send_or_edit(
        msg,
        f"🧠 <b>Мозговой Штурм | Раунд {rnd}</b>\n⏱️ У вас <b>6 секунд!</b> | За ответ: <b>x{nxt_mult}</b>\n━━━━━━━━━━━━━━\n❓ Решите: <b>{expr} = ?</b>",
        InlineKeyboardMarkup(inline_keyboard=rows), edit
    )
    if sent:
        asyncio.create_task(_math_timeout_task(msg.bot, sent.chat.id, sent.message_id, uid, st["token"], rnd))
@router.callback_query(F.data.startswith("mt_"))
async def cb_math(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "math":
        return await c.answer("❌ Раунд уже завершён!", show_alert=True)
    u = get_user(uid)

    if c.data == "mt_cash":
        active_solo.pop(uid, None)
        win = int(st["bet"] * st["mult"])
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        await c.answer(f"💰 +{short_num(win)}!")
        return await c.message.edit_text(f"💰 <b>Вы забрали выигрыш: +{fmt_smart(win)}</b> (x{st['mult']})!", reply_markup=replay_solo_kb("math", st["bet"]))

    picked = int(c.data.split("_")[2])
    if picked != st["ans"]:
        rnd = st["round"]
        active_solo.pop(uid, None)
        refund = st["bet"] // 2 if rnd >= 3 else 0
        if refund > 0:
            u["balance"] += refund
            mark_dirty(uid, u)
            note = f"🛡️ Сработала страховка 50%: возвращено <b>+{fmt_smart(refund)}</b> 💰"
        else:
            note = "Ставка сгорела."
        await c.answer("❌ Неверно!")
        return await c.message.edit_text(f"❌ <b>Ошибка!</b> Правильный ответ: <b>{st['ans']}</b>.\n{note}", reply_markup=replay_solo_kb("math", st["bet"]))

    st["mult"], st["round"] = st["nxt_mult"], st["round"] + 1
    await c.answer(f"✅ Верно! x{st['mult']}")
    await _send_math_round(c.message, uid, st, edit=True)

def _render_safe_text(st: dict) -> str:
    att = len(st["history"])
    mult = st["mults"][min(att, 3)]
    hist_txt = "\n".join(st["history"]) if st["history"] else "<i>Попыток пока нет</i>"
    return f"🔐 <b>Взлом Сейфа (3 разные цифры)</b>\nПопытка: <b>{att + 1}/4</b> | Икс: <b>x{mult}</b>\n━━━━━━━━━━━━━━\n{hist_txt}\n━━━━━━━━━━━━━━\nВвод: <b>{st['buf'] or '___'}</b>"

def _safe_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=str(d), callback_data=f"sf_d_{d}") for d in (1, 2, 3)],
        [InlineKeyboardButton(text=str(d), callback_data=f"sf_d_{d}") for d in (4, 5, 6)],
        [InlineKeyboardButton(text=str(d), callback_data=f"sf_d_{d}") for d in (7, 8, 9)],
        [
            InlineKeyboardButton(text="⌫ Стереть", callback_data="sf_clr"),
            InlineKeyboardButton(text="0", callback_data="sf_d_0"),
            InlineKeyboardButton(text="🔓 Взломать", callback_data="sf_ok"),
        ],
    ])
@router.callback_query(F.data.startswith("sf_"))
async def cb_safe(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.get(uid)
    if not st or st.get("gkey") != "safe":
        return await c.answer("❌ Игра завершена!", show_alert=True)
    u = get_user(uid)

    if c.data == "sf_clr":
        st["buf"] = st["buf"][:-1]
        await c.answer()
        return await c.message.edit_text(_render_safe_text(st), reply_markup=_safe_kb())

    if c.data.startswith("sf_d_"):
        digit = c.data.split("_")[2]
        if len(st["buf"]) >= 3:
            return await c.answer("Уже введено 3 цифры!")
        if digit in st["buf"]:
            return await c.answer("Цифры не повторяются!")
        st["buf"] += digit
        await c.answer()
        return await c.message.edit_text(_render_safe_text(st), reply_markup=_safe_kb())

    if c.data == "sf_ok":
        if len(st["buf"]) < 3:
            return await c.answer("Введите 3 цифры!", show_alert=True)
        guess, code, att = st["buf"], st["code"], len(st["history"])
        st["buf"] = ""
        mult = st["mults"][att]
        if guess == code:
            active_solo.pop(uid, None)
            win = int(st["bet"] * mult)
            u["balance"] += win
            add_stat(u, "casino_wins", 1)
            mark_dirty(uid, u)
            await c.answer("🔓 СЕЙФ ОТКРЫТ!")
            return await c.message.edit_text(f"🔓 <b>СЕЙФ ВЗЛОМАН!</b> Код: <b>{code}</b>\n💰 Выигрыш: <b>+{fmt_smart(win)}</b> (x{mult})!", reply_markup=replay_solo_kb("safe", st["bet"]))

        bulls = sum(1 for i in range(3) if guess[i] == code[i])
        cows = sum(1 for ch in guess if ch in code) - bulls
        st["history"].append(f"• <code>{guess}</code> → 🟢 {bulls} | 🟡 {cows}")
        if len(st["history"]) >= 4:
            active_solo.pop(uid, None)
            await c.answer("🚨 Сигнализация!")
            return await c.message.edit_text(f"🚨 <b>Сработала сигнализация!</b>\nПравильный код: <b>{code}</b>.", reply_markup=replay_solo_kb("safe", st["bet"]))
        await c.answer(f"🟢 {bulls} | 🟡 {cows}")
        await c.message.edit_text(_render_safe_text(st), reply_markup=_safe_kb())

@router.callback_query(F.data.startswith("dc_"))
async def cb_dice(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.pop(uid, None)
    if not st or st.get("gkey") != "dice":
        return await c.answer("❌ Ставка устарела!", show_alert=True)
    pick, roll = c.data.replace("dc_", ""), random.randint(1, 6)
    mult = 2 if ((pick == "low" and roll <= 3) or (pick == "high" and roll >= 4)) else (6 if pick.isdigit() and int(pick) == roll else 0)
    u = get_user(uid)
    if mult > 0:
        win = st["bet"] * mult
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        txt = f"🎲 Выпало <b>{roll}</b>! Выигрыш: <b>+{fmt_smart(win)}</b> (x{mult})!"
    else:
        txt = f"🎲 Выпало <b>{roll}</b>. Не зашло!"
    await c.answer()
    await c.message.edit_text(txt, reply_markup=replay_solo_kb("dice", st["bet"]))

@router.callback_query(F.data.startswith("rl_"))
async def cb_roul(c: CallbackQuery):
    uid = c.from_user.id
    st = active_solo.pop(uid, None)
    if not st or st.get("gkey") != "roul":
        return await c.answer("❌ Ставка устарела!", show_alert=True)
    pick, roll = c.data.replace("rl_", ""), random.randint(1, 11)
    r_key, r_name, mult = ("red", "🔴 Красный", 2) if roll <= 5 else (("blk", "⚫ Чёрный", 2) if roll <= 10 else ("fur", "🧶 Мохнатый", 5))
    u = get_user(uid)
    if pick == r_key:
        win = st["bet"] * mult
        u["balance"] += win
        add_stat(u, "casino_wins", 1)
        mark_dirty(uid, u)
        txt = f"🎡 Выпал {r_name}! Выигрыш: <b>+{fmt_smart(win)}</b> (x{mult})!"
    else:
        txt = f"🎡 Выпал {r_name}. Проигрыш!"
    await c.answer()
    await c.message.edit_text(txt, reply_markup=replay_solo_kb("roul", st["bet"]))
@router.callback_query(F.data == "duel_menu")
async def cb_duel_menu(c: CallbackQuery, state: FSMContext):
    u = get_user(c.from_user)
    recent = get_recent_partners(u)
    await state.set_state(GameStates.waiting_duel_target)
    await c.answer()

    rows, pair = [], []
    for r_uid in recent:
        ru = get_user(r_uid)
        lbl = f"@{ru['username']}" if ru.get("username") else f"ID {r_uid}"
        pair.append(InlineKeyboardButton(text=f"⚔️ {lbl}", callback_data=f"dl_q_{r_uid}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([InlineKeyboardButton(text="🔙 В Игры", callback_data="gm_hub")])
    await c.message.edit_text(
        "⚔️ <b>PvP-Дуэли (Кости, КНБ, Блэкджек)</b>\n━━━━━━━━━━━━━━\n"
        "Выберите недавнего соперника или введите <b>@username</b> (либо ID) игрока:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )

@router.callback_query(F.data.startswith("dl_q_"))
async def cb_duel_quick_target(c: CallbackQuery, state: FSMContext):
    target_id = c.data.replace("dl_q_", "")
    if target_id == str(c.from_user.id):
        return await c.answer("❌ Нельзя вызвать себя!", show_alert=True)
    u = get_user(c.from_user)
    await state.set_state(GameStates.waiting_duel_bet)
    await state.update_data(target_id=target_id)
    await c.answer()
    await c.message.edit_text(f"⚔️ Соперник: {user_tag(target_id)}\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\nВведите сумму ставки в чат:")

@router.message(GameStates.waiting_duel_target)
async def handle_duel_target_text(m: Message, state: FSMContext):
    sender_id = str(m.from_user.id)
    target_id = find_target_id(m.text or "")
    if not target_id or target_id == sender_id:
        await state.clear()
        return await m.answer("❌ Игрок не найден или указан свой ник!", reply_markup=main_menu_kb())
    u = get_user(sender_id)
    await state.set_state(GameStates.waiting_duel_bet)
    await state.update_data(target_id=target_id)
    await m.answer(f"⚔️ Соперник: {user_tag(target_id)}\nВведите ставку (Баланс: <b>{fmt_smart(u['balance'])}</b> 💰):")

@router.message(GameStates.waiting_duel_bet)
async def handle_duel_bet_text(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    u = get_user(m.from_user)
    if not m.text or not m.text.isdigit() or not (1 <= int(m.text) <= u["balance"]):
        return await m.answer("❌ Неверная сумма ставки!", reply_markup=main_menu_kb())
    bet, target_id = int(m.text), data["target_id"]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎲 Кости", callback_data=f"dl_mk_dice_{target_id}_{bet}"),
            InlineKeyboardButton(text="✊✌️✋ КНБ", callback_data=f"dl_mk_rps_{target_id}_{bet}"),
            InlineKeyboardButton(text="🃏 Блэкджек", callback_data=f"dl_mk_bj_{target_id}_{bet}"),
        ],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="gm_hub")],
    ])
    await m.answer(f"⚔️ Дуэль с {user_tag(target_id)} на <b>{fmt_smart(bet)}</b> 💰\nВыберите режим:", reply_markup=kb)

@router.callback_query(F.data.startswith("dl_mk_"))
async def cb_duel_create(c: CallbackQuery):
    parts = c.data.split("_")
    mode, target_id, bet = parts[2], parts[3], int(parts[4])
    uid = str(c.from_user.id)
    u = get_user(uid)
    if u["balance"] < bet:
        return await c.answer("❌ Недостаточно токенов!", show_alert=True)
    u["balance"] -= bet
    add_recent_partner(u, target_id)
    mark_dirty(uid, u)

    did = f"{uid}_{int(time.time())}"
    active_duels[did] = {"id": did, "from_id": uid, "to_id": target_id, "bet": bet, "mode": mode, "state": "pending", "created": time.time()}
    m_title = {"dice": "🎲 Кости", "rps": "✊✌️✋ КНБ", "bj": "🃏 Блэкджек"}[mode]
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Принять", callback_data=f"dl_acc_{did}"),
        InlineKeyboardButton(text="❌ Отказать", callback_data=f"dl_dec_{did}"),
    ]])
    try:
        await c.bot.send_message(
            int(target_id),
            f"⚔️ <b>ВЫЗОВ НА ДУЭЛЬ от {user_tag(uid)}!</b>\n━━━━━━━━━━━━━━\n"
            f"• Режим: <b>{m_title}</b>\n• Ставка: <b>{fmt_smart(bet)}</b> 💰\n• Приз: <b>{fmt_smart(int(bet * 1.95))}</b> 💰",
            reply_markup=kb
        )
        await c.answer("📨 Вызов отправлен!")
        await c.message.edit_text(f"⚔️ Вызов ({m_title}) на <b>{fmt_smart(bet)}</b> 💰 отправлен {user_tag(target_id)}!")
    except Exception:
        active_duels.pop(did, None)
        u["balance"] += bet
        mark_dirty(uid, u)
        await c.answer("❌ Не удалось отправить вызов.", show_alert=True)

@router.callback_query(F.data.startswith("dl_dec_"))
async def cb_duel_decline(c: CallbackQuery):
    did = c.data.replace("dl_dec_", "")
    dl = active_duels.pop(did, None)
    if not dl or dl["to_id"] != str(c.from_user.id):
        return await c.answer("❌ Дуэль неактуальна.", show_alert=True)
    s = get_user(dl["from_id"])
    s["balance"] += dl["bet"]
    mark_dirty(dl["from_id"], s)
    await c.answer("Отклонено")
    await c.message.edit_text("❌ Вы отклонили вызов на дуэль.")
    try:
        await c.bot.send_message(int(dl["from_id"]), f"❌ {user_tag(dl['to_id'])} отклонил дуэль. Ставка возвращена.")
    except Exception:
        pass

@router.callback_query(F.data.startswith("dl_acc_"))
async def cb_duel_accept(c: CallbackQuery):
    did = c.data.replace("dl_acc_", "")
    dl = active_duels.get(did)
    uid = str(c.from_user.id)
    if not dl or dl["to_id"] != uid or dl["state"] != "pending":
        return await c.answer("❌ Дуэль неактуальна.", show_alert=True)
    rec = get_user(uid)
    if rec["balance"] < dl["bet"]:
        return await c.answer(f"❌ Нужно {short_num(dl['bet'])} 💰!", show_alert=True)
    rec["balance"] -= dl["bet"]
    mark_dirty(uid, rec)
    await c.answer("⚔️ Бой начался!")
    await _start_duel_round(c.bot, dl, first_msg=c.message)
async def _start_duel_round(bot, dl: dict, first_msg: Message | None = None):
    dl["state"] = "playing"
    did, p1, p2 = dl["id"], dl["from_id"], dl["to_id"]

    if dl["mode"] == "dice":
        active_duels.pop(did, None)
        r1, r2 = random.randint(1, 6), random.randint(1, 6)
        while r1 == r2:
            r1, r2 = random.randint(1, 6), random.randint(1, 6)
        win_id = p1 if r1 > r2 else p2
        prize = _pay_duel_winner(win_id, dl["bet"])
        res = f"🎲 <b>Итоги дуэли в кости!</b>\n• {user_tag(p1)}: <b>{r1}</b>\n• {user_tag(p2)}: <b>{r2}</b>\n\n🏆 Победитель: {user_tag(win_id)} (<b>+{fmt_smart(prize)}</b> 💰)!"
        await (first_msg.edit_text(res) if first_msg else bot.send_message(int(p2), res))
        return await bot.send_message(int(p1), res)

    if dl["mode"] == "rps":
        dl["moves"] = {}
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✊ Камень", callback_data=f"dl_rps_{did}_r"),
            InlineKeyboardButton(text="✌️ Ножницы", callback_data=f"dl_rps_{did}_s"),
            InlineKeyboardButton(text="✋ Бумага", callback_data=f"dl_rps_{did}_p"),
        ]])
        await (first_msg.edit_text("✊✌️✋ <b>Выберите ваш ход в КНБ:</b>", reply_markup=kb) if first_msg else bot.send_message(int(p2), "✊✌️✋ <b>Выберите ваш ход в КНБ:</b>", reply_markup=kb))
        return await bot.send_message(int(p1), f"⚔️ {user_tag(p2)} в бою! Выберите ход в КНБ:", reply_markup=kb)

    if dl["mode"] == "bj":
        deck = _new_deck()
        dl["deck"] = deck
        dl["hands"] = {p1: [deck.pop(), deck.pop()], p2: [deck.pop(), deck.pop()]}
        dl["done"] = {pid for pid in (p1, p2) if _hand_val(dl["hands"][pid]) >= 21}
        if len(dl["done"]) == 2:
            return await _finish_pvp_bj(bot, dl)
        for pid in (p1, p2):
            txt = _render_pvp_bj_player(dl, pid)
            kb = _pvp_bj_kb(did) if pid not in dl["done"] else None
            if pid == p2 and first_msg:
                await first_msg.edit_text(txt, reply_markup=kb)
            else:
                await bot.send_message(int(pid), txt, reply_markup=kb)

def _pay_duel_winner(win_id: str, bet: int) -> int:
    prize = int(bet * 1.95)
    fee = bet * 2 - prize
    w = get_user(win_id)
    w["balance"] += prize
    add_stat(w, "duel_wins", 1)
    mark_dirty(win_id, w)
    if fee > 0:
        adm = get_user(ADMIN_ID)
        adm["balance"] += fee
        mark_dirty(ADMIN_ID, adm)
    return prize

async def _offer_duel_rematch(bot, dl: dict, reason: str):
    dl["state"], dl["rematch_ok"] = "rematch", set()
    did = dl["id"]
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔄 Переиграть", callback_data=f"dl_rm_yes_{did}"),
        InlineKeyboardButton(text="💸 Забрать ставку", callback_data=f"dl_rm_no_{did}"),
    ]])
    txt = f"🤝 <b>НИЧЬЯ!</b> ({reason})\nПереиграть раунд на ту же ставку (<b>{short_num(dl['bet'])}</b> 💰)?"
    for pid in (dl["from_id"], dl["to_id"]):
        try:
            await bot.send_message(int(pid), txt, reply_markup=kb)
        except Exception:
            pass
@router.callback_query(F.data.startswith("dl_rm_"))
async def cb_duel_rematch(c: CallbackQuery):
    parts = c.data.split("_")
    ans, did = parts[2], f"{parts[3]}_{parts[4]}"
    dl = active_duels.get(did)
    uid = str(c.from_user.id)
    if not dl or dl["state"] != "rematch" or uid not in (dl["from_id"], dl["to_id"]):
        return await c.answer("❌ Раунд уже закрыт.", show_alert=True)

    if ans == "no":
        active_duels.pop(did, None)
        for pid in (dl["from_id"], dl["to_id"]):
            up = get_user(pid)
            up["balance"] += dl["bet"]
            mark_dirty(pid, up)
            try:
                await c.bot.send_message(int(pid), f"💸 Дуэль завершена ничьёй. Ставка <b>{fmt_smart(dl['bet'])}</b> 💰 возвращена!")
            except Exception:
                pass
        return await c.answer("Ставки возвращены")

    dl["rematch_ok"].add(uid)
    await c.answer("✅ Согласие принято!")
    await c.message.edit_text("✅ Вы согласились на переигровку. Ждём решения соперника...")
    if len(dl["rematch_ok"]) == 2:
        await _start_duel_round(c.bot, dl)

@router.callback_query(F.data.startswith("dl_rps_"))
async def cb_duel_rps(c: CallbackQuery):
    parts = c.data.split("_")
    did, move = f"{parts[2]}_{parts[3]}", parts[4]
    dl = active_duels.get(did)
    uid = str(c.from_user.id)
    if not dl or dl["state"] != "playing" or uid not in (dl["from_id"], dl["to_id"]):
        return await c.answer("❌ Бой завершён.", show_alert=True)

    dl["moves"][uid] = move
    names = {"r": "✊ Камень", "s": "✌️ Ножницы", "p": "✋ Бумага"}
    await c.answer(f"Выбрано: {names[move]}")
    await c.message.edit_text(f"✅ Ваш выбор: <b>{names[move]}</b>. Ждём соперника...")
    if len(dl["moves"]) < 2:
        return

    p1, p2 = dl["from_id"], dl["to_id"]
    m1, m2 = dl["moves"][p1], dl["moves"][p2]
    if m1 == m2:
        return await _offer_duel_rematch(c.bot, dl, f"оба выбрали {names[m1]}")

    active_duels.pop(did, None)
    beats = {("r", "s"), ("s", "p"), ("p", "r")}
    win_id = p1 if (m1, m2) in beats else p2
    prize = _pay_duel_winner(win_id, dl["bet"])
    res = f"✊✌️✋ <b>Итоги дуэли в КНБ!</b>\n• {user_tag(p1)}: <b>{names[m1]}</b>\n• {user_tag(p2)}: <b>{names[m2]}</b>\n\n🏆 Победитель: {user_tag(win_id)} (<b>+{fmt_smart(prize)}</b> 💰)!"
    for pid in (p1, p2):
        try:
            await c.bot.send_message(int(pid), res)
        except Exception:
            pass

def _render_pvp_bj_player(dl: dict, pid: str) -> str:
    opp = dl["to_id"] if pid == dl["from_id"] else dl["from_id"]
    opp_st = "остановился ✅" if opp in dl["done"] else f"думает... ({len(dl['hands'][opp])} карт)"
    return (
        f"🃏 <b>PvP-Блэкджек</b> | Банк: <b>{short_num(int(dl['bet'] * 1.95))}</b> 💰\n━━━━━━━━━━━━━━\n"
        f"👤 Соперник {user_tag(opp)}: <i>{opp_st}</i>\n🎴 Ваши карты: {_fmt_cards(dl['hands'][pid])}"
    )

def _pvp_bj_kb(did: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="➕ Ещё", callback_data=f"dl_bj_hit_{did}"),
        InlineKeyboardButton(text="🛑 Хватит", callback_data=f"dl_bj_std_{did}"),
    ]])

@router.callback_query(F.data.startswith("dl_bj_"))
async def cb_duel_bj(c: CallbackQuery):
    parts = c.data.split("_")
    act, did = parts[2], f"{parts[3]}_{parts[4]}"
    dl = active_duels.get(did)
    uid = str(c.from_user.id)
    if not dl or dl["state"] != "playing" or uid not in (dl["from_id"], dl["to_id"]):
        return await c.answer("❌ Бой завершён.", show_alert=True)
    if uid in dl["done"]:
        return await c.answer("Вы уже завершили ход!")

    if act == "hit":
        dl["hands"][uid].append(dl["deck"].pop())
        if _hand_val(dl["hands"][uid]) >= 21:
            dl["done"].add(uid)
    else:
        dl["done"].add(uid)

    await c.answer()
    if len(dl["done"]) < 2:
        if uid in dl["done"]:
            return await c.message.edit_text(_render_pvp_bj_player(dl, uid) + "\n\n⏳ <i>Ждём ход соперника...</i>")
        return await c.message.edit_text(_render_pvp_bj_player(dl, uid), reply_markup=_pvp_bj_kb(did))

    await _finish_pvp_bj(c.bot, dl)

async def _finish_pvp_bj(bot, dl: dict):
    p1, p2 = dl["from_id"], dl["to_id"]
    h1, h2 = dl["hands"][p1], dl["hands"][p2]
    v1, v2 = _hand_val(h1), _hand_val(h2)
    s1, s2 = (v1 if v1 <= 21 else -1), (v2 if v2 <= 21 else -1)

    summary = f"• {user_tag(p1)}: {_fmt_cards(h1)} {'💥' if v1 > 21 else ''}\n• {user_tag(p2)}: {_fmt_cards(h2)} {'💥' if v2 > 21 else ''}"
    if s1 == s2:
        return await _offer_duel_rematch(bot, dl, f"счёт {v1} : {v2}\n{summary}")

    active_duels.pop(dl["id"], None)
    win_id = p1 if s1 > s2 else p2
    prize = _pay_duel_winner(win_id, dl["bet"])
    res = f"🃏 <b>Итоги PvP-Блэкджека!</b>\n{summary}\n\n🏆 Победитель: {user_tag(win_id)} (<b>+{fmt_smart(prize)}</b> 💰)!"
    for pid in (p1, p2):
        try:
            await bot.send_message(int(pid), res)
        except Exception:
            pass
