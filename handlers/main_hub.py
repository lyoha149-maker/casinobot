import random
import time
from aiogram import Router, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from config import ACHIEVEMENTS, CASES, TESTER_IDS

from keyboards import (
    main_menu_kb, farm_kb, games_hub_kb, empire_hub_kb,
    profile_hub_kb, top_hub_kb, fame_hub_kb
)
from database import (
    supabase, top_cache, esc, fmt_num, fmt_smart, short_num,
    get_user, mark_dirty, get_click_power, calc_next_upgrade,
    get_fame_level, get_fame_info, get_next_fame_info,
    get_stats, add_stat, get_ach_claimed, get_stat_val, grant_status,
    add_bonus_click, get_daily_quests, calc_biz_hourly, get_bank_dep,
    get_top_board, get_all_cases, find_case_by_name, get_item_base_price
)

router = Router()
last_click_ts: dict[int, float] = {}

class HubStates(StatesGroup):
    waiting_promo = State()
    waiting_inv_custom = State()

def render_profile_text(u: dict) -> str:
    f_info = get_fame_info(get_fame_level(u))
    dep = get_bank_dep(u)
    dep_txt = f"{short_num(dep['amount'])} 💰 (+{int(dep['rate'] * 100)}%)" if dep else "нет"
    return (
        f"👤 <b>Профиль игрока</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"👑 Титул: <b>{esc(u['status'])}</b>\n"
        f"🌌 Лига: <b>{esc(f_info['name'])}</b> (+{f_info['click_pct']}% клик)\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n"
        f"⛏️ Доход за клик: <b>+{fmt_smart(get_click_power(u))}</b> 💰\n"
        f"🏢 Бизнесы: <b>{short_num(calc_biz_hourly(u))}</b> 💰/ч | 🏦 Вклад: <b>{dep_txt}</b>\n"
        f"🏅 Ачивки: <b>{len(get_ach_claimed(u))}/{len(ACHIEVEMENTS)}</b>\n"
        f"━━━━━━━━━━━━━━"
    )

def get_unlocked_status_count(u: dict, case_obj: dict) -> tuple[int, int]:
    st_rewards = [r["value"] for r in case_obj["rewards"] if r["type"] == "status"]
    if not st_rewards:
        return 0, 0
    owned = set(u.get("owned_statuses", []))
    return sum(1 for s in st_rewards if s in owned), len(st_rewards)

def _dup_compensation(case_obj: dict, reward: dict, total_w: float) -> int:
    return get_item_base_price("status", reward["value"])

def roll_cases_fast(u: dict, case_obj: dict, qty: int) -> str:
    rewards = case_obj["rewards"]
    weights = [float(r["weight"]) for r in rewards]
    total_w = sum(weights)
    tot_coins, tot_click, new_sts, dup_cnt = 0, 0, [], 0

    if qty <= 2500:
        for won in random.choices(rewards, weights=weights, k=qty):
            if won["type"] == "coins":
                tot_coins += int(won["value"])
            elif won["type"] == "click":
                tot_click += int(won["value"])
            elif won["type"] == "status":
                val = won["value"]
                if val in u["owned_statuses"]:
                    tot_coins += _dup_compensation(case_obj, won, total_w)
                    dup_cnt += 1
                else:
                    grant_status(u, val, equip=True)
                    new_sts.append(val)
    else:
        for r in rewards:
            prob = float(r["weight"]) / total_w
            cnt = max(0, int(round(random.gauss(qty * prob, (qty * prob * (1.0 - prob)) ** 0.5))))
            if cnt <= 0:
                continue
            if r["type"] == "coins":
                tot_coins += cnt * int(r["value"])
            elif r["type"] == "click":
                tot_click += cnt * int(r["value"])
            elif r["type"] == "status":
                val = r["value"]
                comp = _dup_compensation(case_obj, r, total_w)
                if val in u["owned_statuses"]:
                    tot_coins += cnt * comp
                    dup_cnt += cnt
                else:
                    grant_status(u, val, equip=True)
                    new_sts.append(val)
                    if cnt > 1:
                        tot_coins += (cnt - 1) * comp
                        dup_cnt += (cnt - 1)

    if tot_coins > 0:
        u["balance"] += tot_coins
    if tot_click > 0:
        add_bonus_click(u, tot_click)
    add_stat(u, "cases", qty)

    lines = [f"🎉 <b>{esc(case_obj['name'])} ×{fmt_num(qty)}</b>", "━━━━━━━━━━━━━━"]
    if tot_coins > 0:
        lines.append(f"💰 Токены: <b>+{fmt_smart(tot_coins)}</b>")
    if tot_click > 0:
        lines.append(f"⛏️ Вечный клик: <b>+{fmt_num(tot_click)}</b>")
    if new_sts:
        lines.append(f"👑 Новые титулы: <b>{esc(', '.join(new_sts))}</b>")
    if dup_cnt > 0:
        lines.append(f"♻️ Дубликаты ({fmt_num(dup_cnt)} шт.) → в токены")
    lines.append(f"━━━━━━━━━━━━━━\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰")
    return "\n".join(lines)

    if qty <= 2500:
        for won in random.choices(rewards, weights=weights, k=qty):
            if won["type"] == "coins":
                tot_coins += int(won["value"])
            elif won["type"] == "click":
                tot_click += int(won["value"])
            elif won["type"] == "status":
                val = won["value"]
                if val in u["owned_statuses"]:
                    tot_coins += int(case_obj["price"] * 0.70)
                    dup_cnt += 1
                else:
                    grant_status(u, val, equip=True)
                    new_sts.append(val)
    else:
        for r in rewards:
            prob = float(r["weight"]) / total_w
            cnt = max(0, int(round(random.gauss(qty * prob, (qty * prob * (1.0 - prob)) ** 0.5))))
            if cnt <= 0:
                continue
            if r["type"] == "coins":
                tot_coins += cnt * int(r["value"])
            elif r["type"] == "click":
                tot_click += cnt * int(r["value"])
            elif r["type"] == "status":
                val = r["value"]
                if val in u["owned_statuses"]:
                    tot_coins += cnt * int(case_obj["price"] * 0.70)
                    dup_cnt += cnt
                else:
                    grant_status(u, val, equip=True)
                    new_sts.append(val)
                    if cnt > 1:
                        tot_coins += (cnt - 1) * int(case_obj["price"] * 0.70)
                        dup_cnt += (cnt - 1)

    if tot_coins > 0:
        u["balance"] += tot_coins
    if tot_click > 0:
        add_bonus_click(u, tot_click)
    add_stat(u, "cases", qty)

    lines = [f"🎉 <b>{esc(case_obj['name'])} ×{fmt_num(qty)}</b>", "━━━━━━━━━━━━━━"]
    if tot_coins > 0:
        lines.append(f"💰 Токены: <b>+{fmt_smart(tot_coins)}</b>")
    if tot_click > 0:
        lines.append(f"⛏️ Вечный клик: <b>+{fmt_num(tot_click)}</b>")
    if new_sts:
        lines.append(f"👑 Новые титулы: <b>{esc(', '.join(new_sts))}</b>")
    if dup_cnt > 0:
        lines.append(f"♻️ Дубликаты ({fmt_num(dup_cnt)} шт.) → в токены")
    lines.append(f"━━━━━━━━━━━━━━\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰")
    return "\n".join(lines)
async def check_referral_activation(uid: int, u: dict, bot):
    oc = u["owned_cases"]
    ref_by = oc.get("__ref_by__")
    if not ref_by or oc.get("__ref_done__"):
        return
    if int(get_stats(u).get("clicks", 0)) < 25:
        return

    oc["__ref_done__"] = True
    new_bonus = 1_000_000
    u["balance"] += new_bonus
    oc["__ref_pick__"] = int(oc.get("__ref_pick__", 0)) + 1
    mark_dirty(uid, u)

    inv_u = get_user(ref_by)
    inv_bonus = max(1_000_000, int(inv_u["balance"] * 0.10))
    inv_u["balance"] += inv_bonus
    inv_u["owned_cases"]["__ref_pick__"] = int(inv_u["owned_cases"].get("__ref_pick__", 0)) + 1
    add_stat(inv_u, "refs", 1)
    mark_dirty(ref_by, inv_u)

    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🎁 Выбрать любой кейс", callback_data="ref_choose_0")]]
    )
    for target, msg_txt in (
        (uid, f"🎉 <b>Реферальный бонус активирован!</b>\nВы получили <b>+{fmt_smart(new_bonus)} 💰</b> и <b>1 бесплатный кейс на выбор</b>!"),
        (ref_by, f"📣 <b>Ваш друг активировал рефералку!</b>\nНаграда: <b>+{fmt_smart(inv_bonus)} 💰 (+10% от баланса)</b> и <b>1 любой кейс на выбор</b>!")
    ):
        try:
            await bot.send_message(int(target), msg_txt, reply_markup=kb)
        except Exception:
            pass

@router.message(CommandStart())
async def cmd_start(m: Message, command: CommandObject, state: FSMContext):
    await state.clear()
    uid = m.from_user.id
    u = get_user(m.from_user)

    arg = (command.args or "").strip()
    if arg.startswith("ref_"):
        ref_id = arg.replace("ref_", "", 1)
        if ref_id.isdigit() and ref_id != str(uid) and not u["owned_cases"].get("__ref_by__"):
            if int(get_stats(u).get("clicks", 0)) < 5:
                u["owned_cases"]["__ref_by__"] = ref_id
                mark_dirty(uid, u)

    await m.answer(
        f"🎰 <b>Казино &amp; Кликер v2.0</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"👑 Титул: <b>{esc(u['status'])}</b>\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n"
        f"━━━━━━━━━━━━━━\n"
        f"Используйте компактное меню внизу 👇",
        reply_markup=main_menu_kb()
    )

@router.message(F.text == "🔙 В меню")
async def back_main(m: Message, state: FSMContext):
    await state.clear()
    u = get_user(m.from_user)
    await m.answer(
        f"🏠 <b>Главное меню</b>\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰",
        reply_markup=main_menu_kb()
    )

@router.message(F.text == "⛏️ Фармилка")
async def open_farm(m: Message, state: FSMContext):
    await state.clear()
    u = get_user(m.from_user)
    await m.answer(
        f"⛏️ <b>Фармилка</b>\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> токенов\n"
        f"⚡ Доход за клик: <b>+{fmt_smart(get_click_power(u))}</b>\n"
        f"⬆️ Цена улучшения: <b>{fmt_smart(u['cost'])}</b> токенов",
        reply_markup=farm_kb(u["cost"])
    )

@router.message(F.text == "💰 Кликать")
async def farm_click(m: Message):
    uid = m.from_user.id
    now = time.time()
    if now - last_click_ts.get(uid, 0) < 0.35:
        return
    last_click_ts[uid] = now

    u = get_user(m.from_user)
    gain = get_click_power(u)
    u["balance"] += gain
    add_stat(u, "clicks", 1)
    mark_dirty(uid, u)

    ref_by = u["owned_cases"].get("__ref_by__")
    if ref_by and u["owned_cases"].get("__ref_done__"):
        inv_u = get_user(ref_by)
        inv_u["balance"] += max(1, int(gain * 0.05))
        mark_dirty(ref_by, inv_u)

    await check_referral_activation(uid, u, m.bot)
    await m.answer(
        f"💰 <b>+{fmt_num(gain)}</b> токенов! (Баланс: <b>{fmt_smart(u['balance'])}</b>)",
        reply_markup=farm_kb(u["cost"])
    )

@router.message(F.text.startswith("⬆️ Апгрейд"))
async def farm_upgrade(m: Message):
    u = get_user(m.from_user)
    if u["balance"] < u["cost"]:
        return await m.answer(
            f"❌ Не хватает токенов! Нужно <b>{fmt_smart(u['cost'])}</b>, у вас <b>{fmt_smart(u['balance'])}</b>.",
            reply_markup=farm_kb(u["cost"])
        )
    u["balance"] -= u["cost"]
    u["a"], u["cost"] = calc_next_upgrade(u["a"], u["cost"])
    mark_dirty(m.from_user.id, u)
    await m.answer(
        f"✅ Фармилка улучшена!\n"
        f"⚡ Новый доход: <b>+{fmt_smart(get_click_power(u))}</b> за клик\n"
        f"⬆️ Следующий апгрейд: <b>{fmt_smart(u['cost'])}</b> токенов\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b>",
        reply_markup=farm_kb(u["cost"])
    )
@router.message(F.text == "🎰 Игры")
async def open_games_hub(m: Message, state: FSMContext):
    await state.clear()
    u = get_user(m.from_user)
    await m.answer(
        f"🎰 <b>Игровой зал (10 режимов + PvP)</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n"
        f"Выберите игру:",
        reply_markup=games_hub_kb()
    )

@router.message(F.text == "🏙️ Империя")
async def open_empire_hub(m: Message, state: FSMContext):
    await state.clear()
    u = get_user(m.from_user)
    await m.answer(
        f"🏙️ <b>Империя и Торговля</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n"
        f"Выберите раздел:",
        reply_markup=empire_hub_kb()
    )

@router.message(F.text == "👤 Профиль")
async def open_profile_hub(m: Message, state: FSMContext):
    await state.clear()
    u = get_user(m.from_user)
    await m.answer(render_profile_text(u), reply_markup=profile_hub_kb(m.from_user.id))

@router.callback_query(F.data == "pr_back")
async def cb_profile_back(c: CallbackQuery):
    u = get_user(c.from_user)
    await c.answer()
    await c.message.edit_text(render_profile_text(u), reply_markup=profile_hub_kb(c.from_user.id))

@router.callback_query(F.data.startswith("pr_top_"))
async def cb_top_board(c: CallbackQuery):
    cat = c.data.replace("pr_top_", "")
    await c.answer()
    txt = get_top_board(cat, str(c.from_user.id))
    try:
        await c.message.edit_text(txt, reply_markup=top_hub_kb(cat))
    except Exception:
        pass
@router.callback_query(F.data == "pr_fame")
async def cb_fame_menu(c: CallbackQuery):
    u = get_user(c.from_user)
    lvl = get_fame_level(u)
    cur = get_fame_info(lvl)
    nxt = get_next_fame_info(lvl)
    await c.answer()
    if nxt:
        nxt_txt = (
            f"🚀 Следующая: <b>{esc(nxt['name'])}</b>\n"
            f"• Клик <b>+{nxt['click_pct']}%</b> | Бизнес <b>+{nxt['biz_pct']}%</b> | Банк <b>+{nxt['bank_pct']}%</b>\n"
            f"• Цена: <b>{fmt_smart(nxt['cost'])}</b> 💰"
        )
    else:
        nxt_txt = "🏆 <b>Достигнута максимальная Абсолютная Слава III!</b>"

    txt = (
        f"🌌 <b>Лиги Славы ({lvl}/24)</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"⭐ Текущая: <b>{esc(cur['name'])}</b>\n"
        f"• Клик: <b>+{cur['click_pct']}%</b> | Бизнес: <b>+{cur['biz_pct']}%</b> | Банк: <b>+{cur['bank_pct']}%</b>\n\n"
        f"{nxt_txt}\n"
        f"━━━━━━━━━━━━━━\n"
        f"⚠️ <i>Сбрасываются баланс и фармилка. Титулы, кейсы, вечные бусты и бизнесы остаются!</i>"
    )
    await c.message.edit_text(txt, reply_markup=fame_hub_kb(u))

@router.callback_query(F.data == "pr_fame_up")
async def cb_fame_up(c: CallbackQuery):
    u = get_user(c.from_user)
    lvl = get_fame_level(u)
    nxt = get_next_fame_info(lvl)
    if not nxt:
        return await c.answer("Вы уже на максимуме!", show_alert=True)
    if u["balance"] < nxt["cost"]:
        return await c.answer(f"❌ Нужно {short_num(nxt['cost'])} 💰!", show_alert=True)

    u["balance"], u["a"], u["cost"] = 100, 1, 100
    u["owned_cases"]["__prestige__"] = lvl + 1
    if lvl + 1 == 24:
        grant_status(u, "🌌 Легенда Славы", equip=True)
    mark_dirty(c.from_user.id, u)
    top_cache["time"] = 0
    await c.answer(f"🎉 Получена {nxt['name']}!", show_alert=True)
    await cb_fame_menu(c)

@router.callback_query(F.data == "pr_bonus")
async def cb_daily_bonus(c: CallbackQuery):
    u = get_user(c.from_user)
    now = time.time()
    if now - int(u.get("last_bonus", 0)) < 86400:
        rem = int(86400 - (now - int(u["last_bonus"])))
        return await c.answer(f"⏳ Через {rem // 3600} ч. {(rem % 3600) // 60} мин.", show_alert=True)

    mult = 1 + (get_fame_level(u) // 3)
    pool = [
        {"type": "coins", "w": 55},
        {"type": "click", "w": 20},
        {"type": "case", "name": "📦 Обычный кейс", "w": 12},
        {"type": "case", "name": "💼 Бизнес-кейс", "w": 6},
        {"type": "case", "name": "🔥 Мифический кейс", "w": 4},
        {"type": "case", "name": "👑 Кейс Статусов", "w": 3},
    ]
    pick = random.choices(pool, weights=[x["w"] for x in pool], k=1)[0]
    u["last_bonus"] = int(now)

    if pick["type"] == "coins":
        rew = random.randint(10_000, 75_000) * mult
        u["balance"] += rew
        r_txt = f"💰 <b>+{fmt_smart(rew)}</b> токенов"
    elif pick["type"] == "click":
        bst = random.randint(10, 40) * mult
        add_bonus_click(u, bst)
        r_txt = f"⛏️ Вечный клик <b>+{fmt_num(bst)}</b>"
    else:
        cname = pick["name"]
        u["owned_cases"][cname] = int(u["owned_cases"].get(cname, 0)) + 1
        r_txt = f"📦 Кейс в инвентарь: <b>{esc(cname)}</b>"

    mark_dirty(c.from_user.id, u)
    await c.answer("🎁 Бонус получен!")
    await c.message.edit_text(
        f"🎁 <b>Ежедневный бонус!</b>\n━━━━━━━━━━━━━━\nНаграда: {r_txt}\n💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")]])
    )

@router.callback_query(F.data.in_({"pr_quests", "pr_quests_claim"}))
async def cb_daily_quests(c: CallbackQuery):
    u = get_user(c.from_user)
    dq = get_daily_quests(u)
    all_done = all(t["prog"] >= t["goal"] for t in dq["tasks"])

    if c.data == "pr_quests_claim":
        if not all_done or dq.get("claimed_chest"):
            return await c.answer("❌ Награда недоступна!", show_alert=True)
        dq["claimed_chest"] = True
        u["owned_cases"]["👑 Кейс Статусов"] = int(u["owned_cases"].get("👑 Кейс Статусов", 0)) + 1
        add_bonus_click(u, 50)
        mark_dirty(c.from_user.id, u)
        await c.answer("🎉 Сундук дня получен!", show_alert=True)
    else:
        await c.answer()

    lines = ["📋 <b>Ежедневные контракты</b>", "━━━━━━━━━━━━━━"]
    for t in dq["tasks"]:
        mark = "✅" if t["prog"] >= t["goal"] else "⏳"
        lines.append(f"{mark} {esc(t['name'])}: <b>{t['prog']}/{t['goal']}</b>")
    lines.append("━━━━━━━━━━━━━━\n🎁 Награда за 3/3: <b>👑 Кейс Статусов</b> + <b>+50 клик</b>")

    rows = []
    if all_done and not dq.get("claimed_chest"):
        rows.append([InlineKeyboardButton(text="🎁 Забрать Сундук Дня", callback_data="pr_quests_claim")])
    rows.append([InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")])
    await c.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

def _apply_ach_reward(u: dict, a: dict):
    if a["rtype"] == "coins":
        u["balance"] += int(a["rval"])
    elif a["rtype"] == "click":
        add_bonus_click(u, int(a["rval"]))
    elif a["rtype"] == "case":
        cname = a["rval"]
        u["owned_cases"][cname] = int(u["owned_cases"].get(cname, 0)) + 1
    elif a["rtype"] == "status":
        grant_status(u, a["rval"], equip=True)

@router.callback_query(F.data.startswith("pr_ach_"))
async def cb_achievements(c: CallbackQuery):
    u = get_user(c.from_user)
    claimed = get_ach_claimed(u)
    parts = c.data.split("_")

    if parts[2] == "all":
        page = int(parts[3])
        got = 0
        for a in ACHIEVEMENTS:
            if a["id"] not in claimed and get_stat_val(u, a["stat"]) >= a["goal"]:
                claimed.append(a["id"])
                _apply_ach_reward(u, a)
                got += 1
        if got == 0:
            return await c.answer("Нет готовых наград!", show_alert=True)
        mark_dirty(c.from_user.id, u)
        await c.answer(f"🎉 Забрано наград: {got}!")
    else:
        page = int(parts[2])
        await c.answer()

    per_page = 6
    total_pages = (len(ACHIEVEMENTS) + per_page - 1) // per_page
    page = max(0, min(page, total_pages - 1))
    chunk = ACHIEVEMENTS[page * per_page:(page + 1) * per_page]
    ready = sum(1 for a in ACHIEVEMENTS if a["id"] not in claimed and get_stat_val(u, a["stat"]) >= a["goal"])

    lines = [f"🏅 <b>Достижения ({len(claimed)}/{len(ACHIEVEMENTS)})</b> | Стр. {page + 1}/{total_pages}", "━━━━━━━━━━━━━━"]
    for a in chunk:
        cur = get_stat_val(u, a["stat"])
        mark = "✅" if a["id"] in claimed else ("🎁" if cur >= a["goal"] else "🔒")
        lines.append(f"{mark} <b>{esc(a['name'])}</b> ({short_num(min(cur, a['goal']))}/{short_num(a['goal'])}) → <i>{esc(a['rlabel'])}</i>")

    rows = []
    if ready > 0:
        rows.append([InlineKeyboardButton(text=f"🎉 Забрать все ({ready})", callback_data=f"pr_ach_all_{page}")])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"pr_ach_{page - 1}"))
    nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"pr_ach_{page + 1}"))
    rows.append(nav)
    rows.append([InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")])
    await c.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

@router.callback_query(F.data.startswith("pr_titles_"))
async def cb_titles(c: CallbackQuery):
    u = get_user(c.from_user)
    parts = c.data.split("_")
    if parts[2] == "set":
        idx, page = int(parts[3]), int(parts[4])
        if 0 <= idx < len(u["owned_statuses"]):
            u["status"] = u["owned_statuses"][idx]
            mark_dirty(c.from_user.id, u)
            await c.answer(f"✅ Надет: {u['status']}")
    else:
        page = int(parts[2])
        await c.answer()

    sts = u["owned_statuses"]
    per_page = 6
    total_pages = max(1, (len(sts) + per_page - 1) // per_page)
    page = max(0, min(page, total_pages - 1))
    start = page * per_page

    rows, pair = [], []
    for i in range(start, min(start + per_page, len(sts))):
        mark = "✅ " if sts[i] == u["status"] else ""
        pair.append(InlineKeyboardButton(text=f"{mark}{sts[i]}", callback_data=f"pr_titles_set_{i}_{page}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)

    if total_pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"pr_titles_{page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
        if page < total_pages - 1:
            nav.append(InlineKeyboardButton(text="➡️", callback_data=f"pr_titles_{page + 1}"))
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")])
    await c.message.edit_text(
        f"👑 <b>Мои титулы ({len(sts)})</b>\nАктивен: <b>{esc(u['status'])}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
@router.callback_query(F.data.startswith("pr_inv_"))
async def cb_inventory(c: CallbackQuery, state: FSMContext):
    u = get_user(c.from_user)
    all_c = list(get_all_cases().values())
    parts = c.data.split("_")

    if parts[2] == "pick":
        idx = int(parts[3])
        if not (0 <= idx < len(all_c)):
            return await c.answer()
        case_obj = all_c[idx]
        cname = case_obj["name"]
        cnt = int(u["owned_cases"].get(cname, 0))
        if cnt <= 0:
            return await c.answer("❌ Кейсов нет!", show_alert=True)
        got_s, tot_s = get_unlocked_status_count(u, case_obj)
        lim_txt = "Безлимит открыт!" if got_s >= tot_s else f"Лимит: до 1 000 за раз (статусы {got_s}/{tot_s})"
        await c.answer()
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="🎉 Открыть 1", callback_data=f"pr_inv_open_{idx}_1"),
                    InlineKeyboardButton(text=f"💥 Все ({short_num(cnt)})", callback_data=f"pr_inv_open_{idx}_all"),
                ],
                [InlineKeyboardButton(text="✍️ Ввести своё число", callback_data=f"pr_inv_cust_{idx}")],
                [InlineKeyboardButton(text="🔙 К инвентарю", callback_data="pr_inv_0")],
            ]
        )
        return await c.message.edit_text(
            f"📦 <b>{esc(cname)}</b>\nВ наличии: <b>{fmt_num(cnt)} шт.</b>\n🔓 <i>{lim_txt}</i>",
            reply_markup=kb
        )

    if parts[2] == "open":
        idx, mode = int(parts[3]), parts[4]
        case_obj = all_c[idx]
        cname = case_obj["name"]
        cnt = int(u["owned_cases"].get(cname, 0))
        if cnt <= 0:
            return await c.answer("❌ Кейсов нет!", show_alert=True)
        got_s, tot_s = get_unlocked_status_count(u, case_obj)
        qty = 1 if mode == "1" else (cnt if got_s >= tot_s else min(cnt, 1_000))
        u["owned_cases"][cname] -= qty
        if u["owned_cases"][cname] <= 0:
            del u["owned_cases"][cname]
        res_txt = roll_cases_fast(u, case_obj, qty)
        mark_dirty(c.from_user.id, u)
        await c.answer(f"🎉 Открыто ×{qty}!")
        return await c.message.edit_text(
            res_txt,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 В инвентарь", callback_data="pr_inv_0")]])
        )
    if parts[2] == "cust":
        idx = int(parts[3])
        case_obj = all_c[idx]
        await state.set_state(HubStates.waiting_inv_custom)
        await state.update_data(case_name=case_obj["name"])
        await c.answer()
        return await c.message.answer(f"✍️ Введите количество <b>{esc(case_obj['name'])}</b> для открытия из инвентаря:")

    await c.answer()
    avail = [(i, c_obj, int(u["owned_cases"].get(c_obj["name"], 0))) for i, c_obj in enumerate(all_c)]
    avail = [x for x in avail if x[2] > 0]
    if not avail:
        return await c.message.edit_text(
            "📦 <b>Инвентарь пуст</b>\nКупите кейсы в разделе 🏙️ Империя → 📦 Кейсы.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")]])
        )
    rows, pair = [], []
    for idx, c_obj, cnt in avail:
        pair.append(InlineKeyboardButton(text=f"{c_obj['short']} ×{short_num(cnt)}", callback_data=f"pr_inv_pick_{idx}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")])
    await c.message.edit_text("📦 <b>Инвентарь кейсов</b>\nНажмите на кейс для открытия:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

@router.message(HubStates.waiting_inv_custom)
async def handle_inv_custom_qty(m: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    if not m.text or not m.text.isdigit() or int(m.text) <= 0:
        return await m.answer("❌ Введите положительное число!", reply_markup=main_menu_kb())
    u = get_user(m.from_user)
    cname = data.get("case_name", "")
    case_obj = find_case_by_name(cname)
    cnt = int(u["owned_cases"].get(cname, 0))
    if not case_obj or cnt <= 0:
        return await m.answer("❌ Кейс не найден в инвентаре.", reply_markup=main_menu_kb())

    qty = int(m.text)
    if qty > cnt:
        return await m.answer(f"❌ В инвентаре только <b>{fmt_num(cnt)} шт.</b>", reply_markup=main_menu_kb())
    got_s, tot_s = get_unlocked_status_count(u, case_obj)
    if got_s < tot_s and qty > 1_000:
        return await m.answer(
            f"⚠️ Пока не выбиты все статусы кейса ({got_s}/{tot_s}), максимум за раз — <b>1 000 шт.</b>!",
            reply_markup=main_menu_kb()
        )
    u["owned_cases"][cname] -= qty
    if u["owned_cases"][cname] <= 0:
        del u["owned_cases"][cname]
    res_txt = roll_cases_fast(u, case_obj, qty)
    mark_dirty(m.from_user.id, u)
    await m.answer(res_txt, reply_markup=main_menu_kb())

@router.callback_query(F.data == "pr_ref")
async def cb_ref_menu(c: CallbackQuery):
    u = get_user(c.from_user)
    me = await c.bot.get_me()
    link = f"https://t.me{me.username}?start=ref_{c.from_user.id}"
    refs = int(get_stats(u).get("refs", 0))
    picks = int(u["owned_cases"].get("__ref_pick__", 0))
    await c.answer()
    rows = []
    if picks > 0:
        rows.append([InlineKeyboardButton(text=f"🎁 Выбрать кейс ({picks} шт.)", callback_data="ref_choose_0")])
    rows.append([InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")])
    await c.message.edit_text(
        f"📣 <b>Реферальная система</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"👥 Приглашено друзей: <b>{refs}</b>\n"
        f"💸 Ваш кэшбэк: <b>+5%</b> от кликов друзей навсегда\n"
        f"🎁 Бонус (после 25 кликов друга): <b>+1M 💰</b> новичку, <b>+10% от баланса</b> пригласившему и <b>любой кейс на выбор</b> обоим!\n\n"
        f"🔗 Ваша ссылка:\n<code>{link}</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )

@router.callback_query(F.data.startswith("ref_choose_"))
async def cb_ref_choose(c: CallbackQuery):
    u = get_user(c.from_user)
    picks = int(u["owned_cases"].get("__ref_pick__", 0))
    if picks <= 0:
        return await c.answer("❌ Нет доступных выборов кейса!", show_alert=True)
    parts = c.data.split("_")
    const_cases = list(CASES.values())

    if parts[2] == "get":
        idx = int(parts[3])
        if 0 <= idx < len(const_cases):
            chosen = const_cases[idx]["name"]
            u["owned_cases"]["__ref_pick__"] = picks - 1
            u["owned_cases"][chosen] = int(u["owned_cases"].get(chosen, 0)) + 1
            mark_dirty(c.from_user.id, u)
            await c.answer(f"🎉 Выдан {chosen}!", show_alert=True)
            return await cb_ref_menu(c)

    await c.answer()
    rows, pair = [], []
    for i, c_obj in enumerate(const_cases):
        pair.append(InlineKeyboardButton(text=c_obj["short"], callback_data=f"ref_choose_get_{i}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="pr_ref")])
    await c.message.edit_text(
        f"🎁 <b>Выберите любой постоянный кейс</b> (доступно выборов: {picks}):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
@router.callback_query(F.data == "pr_promo")
async def cb_promo_ask(c: CallbackQuery, state: FSMContext):
    await state.set_state(HubStates.waiting_promo)
    await c.answer()
    await c.message.answer("🎟️ Введите промокод:")

@router.message(HubStates.waiting_promo)
async def handle_promo_input(m: Message, state: FSMContext):
    await state.clear()
    code = (m.text or "").strip().upper()
    if not code or code.startswith("__"):
        return await m.answer("❌ Промокод не найден!", reply_markup=main_menu_kb())
    u = get_user(m.from_user)
    used = u["owned_cases"].get("__used_promos__", [])
    if not isinstance(used, list):
        used = []
    if code in used:
        return await m.answer("⚠️ Вы уже активировали этот промокод!", reply_markup=main_menu_kb())
    res = supabase.table("promos").select("*").eq("code", code).execute()
    if not res.data or int(res.data[0]["uses_left"]) <= 0:
        return await m.answer("❌ Промокод не найден или закончился!", reply_markup=main_menu_kb())
    promo = res.data[0]
    used.append(code)
    u["owned_cases"]["__used_promos__"] = used
    u["balance"] += int(promo["reward"])
    mark_dirty(m.from_user.id, u)
    supabase.table("promos").update({"uses_left": int(promo["uses_left"]) - 1}).eq("code", code).execute()
    await m.answer(f"🎉 Промокод <b>{esc(code)}<
    /b> активирован! <b>+{fmt_smart(promo['reward'])}</b> 💰", reply_markup=main_menu_kb())

@router.callback_query(F.data.startswith("tst_"))
async def cb_tester_panel(c: CallbackQuery):
    if int(c.from_user.id) not in TESTER_IDS:
        return await c.answer("Нет доступа", show_alert=True)
    u = get_user(c.from_user)
    act = c.data.replace("tst_", "")

    if act == "coins":
        u["balance"] += 100_000_000_000
        mark_dirty(c.from_user.id, u)
        await c.answer("💰 +100B выдано!")
    elif act == "click":
        add_bonus_click(u, 10_000_000)
        mark_dirty(c.from_user.id, u)
        await c.answer("⛏️ +10M к клику выдано!")
    elif act == "timers":
        u["last_bonus"] = 0
        dep = get_bank_dep(u)
        if dep:
            dep["end_ts"] = int(time.time()) - 1
        mark_dirty(c.from_user.id, u)
        await c.answer("⏳ Таймеры бонуса и банка сброшены!")
    elif act == "wipe":
        u["balance"], u["a"], u["cost"] = 100, 1, 100
        u["owned_cases"]["__prestige__"] = 0
        u["owned_cases"]["__bonus_click__"] = 0
        u["owned_cases"]["__biz__"] = {}
        u["owned_cases"].pop("__bank__", None)
        mark_dirty(c.from_user.id, u)
        await c.answer("🔄 Профиль сброшен для теста новичка!", show_alert=True)
    else:
        await c.answer()

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="💰 +100B токенов", callback_data="tst_coins"),
                InlineKeyboardButton(text="⛏️ +10M клика", callback_data="tst_click"),
            ],
            [
                InlineKeyboardButton(text="⏳ Сбросить таймеры", callback_data="tst_timers"),
                InlineKeyboardButton(text="🔄 Вайп для теста", callback_data="tst_wipe"),
            ],
            [InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")],
        ]
    )
    await c.message.edit_text(
        f"🛠 <b>Тест-панель команды v2.0</b>\n━━━━━━━━━━━━━━\n"
        f"💵 Баланс: <b>{fmt_smart(u['balance'])}</b> 💰\n"
        f"⛏️ Клик: <b>+{fmt_smart(get_click_power(u))}</b>\n"
        f"👁️ <i>Вы скрыты из Топ-10, а обычные игроки видят v1 до команды /release.</i>",
        reply_markup=kb
    )

@router.callback_query(F.data == "noop")
async def cb_noop(c: CallbackQuery):
    await c.answer()

