import asyncio
import time
from aiogram import Router, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

import database as db
from config import ADMIN_ID, TESTER_ID, TESTER_IDS
from database import supabase, user_cache, get_user, mark_dirty, fmt_smart, esc, is_event_active, event_time_left

router = Router()
release_approvals: set[int] = set()

def _render_release_status() -> tuple[str, InlineKeyboardMarkup]:
    a_ok = "✅" if ADMIN_ID in release_approvals else "⏳"
    t_ok = "✅" if TESTER_ID in release_approvals else "⏳"
    txt = (
        f"🚀 <b>Протокол запуска релиза v2.0</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"{a_ok} Директор Казино (<code>{ADMIN_ID}</code>)\n"
        f"{t_ok} Тестировщик (<code>{TESTER_ID}</code>)\n"
        f"━━━━━━━━━━━━━━\n"
        f"Для публичного запуска нужно подтверждение <b>2 из 2</b>:"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(text="✅ Подтвердить релиз v2.0", callback_data="rel_confirm"),
            InlineKeyboardButton(text="❌ Сбросить", callback_data="rel_cancel"),
        ]]
    )
    return txt, kb

@router.message(Command("release"))
async def cmd_release_v2(m: Message, command: CommandObject):
    if m.from_user.id not in TESTER_IDS:
        return
    arg = (command.args or "").strip().lower()
    if arg in ("off", "0", "false"):
        release_approvals.clear()
        db.release_v2_flag = False
        supabase.table("promos").upsert({"code": "__RELEASE_V2__", "reward": 0, "uses_left": 0}).execute()
        return await m.answer("🔒 Режим v2.0 закрыт для обычных игроков (работает только для команды).")

    if db.release_v2_flag:
        return await m.answer("✅ Релиз v2.0 уже открыт для всех игроков! (Выключить: <code>/release off</code>)")

    release_approvals.add(m.from_user.id)
    txt, kb = _render_release_status()
    for tid in TESTER_IDS:
        try:
            await m.bot.send_message(tid, txt, reply_markup=kb)
        except Exception:
            pass

@router.callback_query(F.data.in_({"rel_confirm", "rel_cancel"}))
async def cb_release_vote(c: CallbackQuery):
    if c.from_user.id not in TESTER_IDS:
        return await c.answer("Нет доступа", show_alert=True)

    if c.data == "rel_cancel":
        release_approvals.clear()
        await c.answer("Сброшено")
        return await c.message.edit_text("❌ Подтверждение релиза сброшено.")

    release_approvals.add(c.from_user.id)
    if len(release_approvals) >= 2:
        db.release_v2_flag = True
        supabase.table("promos").upsert({"code": "__RELEASE_V2__", "reward": 1, "uses_left": 0}).execute()
        await c.answer("🚀 РЕЛИЗ v2.0 ЗАПУЩЕН!", show_alert=True)
        for tid in TESTER_IDS:
            try:
                await c.bot.send_message(tid, "🎉 <b>ОБА ТЕСТИРОВЩИКА ПОДТВЕРДИЛИ ЗАПУСК!</b>\n🚀 <b>Релиз v2.0 открыт для всех игроков!</b>")
            except Exception:
                pass
        return

    await c.answer("✅ Ваш голос учтён! Ждём второго тестировщика.")
    txt, kb = _render_release_status()
    await c.message.edit_text(txt, reply_markup=kb)


@router.message(Command("give"))
async def cmd_give(m: Message, command: CommandObject):
    if m.from_user.id != ADMIN_ID:
        return
    parts = (command.args or "").split()
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        return await m.answer("Формат: <code>/give ID СУММА</code>")
    u = get_user(parts[0])
    u["balance"] += int(parts[1])
    mark_dirty(parts[0], u)
    await m.answer(f"✅ Игроку <code>{parts[0]}</code> начислено <b>{fmt_smart(parts[1])}</b>. Баланс: <b>{fmt_smart(u['balance'])}</b>")

@router.message(Command("setclick"))
async def cmd_setclick(m: Message, command: CommandObject):
    if m.from_user.id != ADMIN_ID:
        return
    parts = (command.args or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        return await m.answer("Формат: <code>/setclick ID СИЛА ЦЕНА</code>")
    u = get_user(parts[0])
    u["a"], u["cost"] = int(parts[1]), int(parts[2])
    mark_dirty(parts[0], u)
    await m.answer(f"✅ Игроку <code>{parts[0]}</code> установлен клик <b>+{fmt_smart(u['a'])}</b>.")
@router.message(Command("all"))
async def cmd_give_all(m: Message, command: CommandObject):
    if m.from_user.id != ADMIN_ID:
        return
    arg = (command.args or "").strip()
    if not arg.isdigit():
        return await m.answer("Формат: <code>/all СУММА</code>")
    amt = int(arg)
    res = supabase.table("users").select("user_id, balance").execute()
    for r in res.data:
        uid = str(r["user_id"])
        if uid in user_cache:
            user_cache[uid]["balance"] += amt
            mark_dirty(uid, user_cache[uid])
        else:
            supabase.table("users").update({"balance": int(r["balance"]) + amt}).eq("user_id", uid).execute()
    await m.answer(f"🎉 Всем ({len(res.data)} чел.) начислено по <b>{fmt_smart(amt)}</b> токенов!")

@router.message(Command("newpromo"))
async def cmd_newpromo(m: Message, command: CommandObject):
    if m.from_user.id != ADMIN_ID:
        return
    parts = (command.args or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        return await m.answer("Формат: <code>/newpromo КОД НАГРАДА АКТИВАЦИЙ</code>")
    code, reward, uses = parts[0].upper(), int(parts[1]), int(parts[2])
    supabase.table("promos").upsert({"code": code, "reward": reward, "uses_left": uses}).execute()
    await m.answer(f"🎟️ Промокод <b>{esc(code)}</b> создан! Награда: <b>{fmt_smart(reward)}</b> 💰 (активаций: <b>{uses}</b>)")

@router.message(Command("event"))
async def cmd_event(m: Message, command: CommandObject):
    if m.from_user.id != ADMIN_ID:
        return
    arg = (command.args or "").strip()
    if not arg.isdigit():
        status = f"Активен ({event_time_left()})" if is_event_active() else "Выключен"
        return await m.answer(f"🌌 Статус ивента: <b>{status}</b>\nЗапуск: <code>/event 7</code> | Стоп: <code>/event 0</code>")
    days = int(arg)
    if days <= 0:
        db.event_end_ts = 0
        supabase.table("promos").upsert({"code": "__EVENT_END__", "reward": 0, "uses_left": 0}).execute()
        return await m.answer("🛑 Ивент остановлен!")
    db.event_end_ts = int(time.time() + days * 86400)
    supabase.table("promos").upsert({"code": "__EVENT_END__", "reward": db.event_end_ts, "uses_left": 0}).execute()
    await m.answer(f"🎉 <b>Ивент запущен на {days} дн.!</b>")

@router.message(Command("send"))
async def cmd_send(m: Message, command: CommandObject):
    if m.from_user.id != ADMIN_ID:
        return
    txt = (command.args or "").strip()
    if not txt:
        return await m.answer("Формат: <code>/send Текст рассылки</code>")
    res = supabase.table("users").select("user_id").execute()
    s = b = 0
    for r in res.data:
        try:
            await m.bot.send_message(int(r["user_id"]), txt)
            s += 1
            await asyncio.sleep(0.05)
        except Exception:
            b += 1
    await m.answer(f"📢 Рассылка завершена!\n✅ Доставлено: <b>{s}</b>\n🚫 Блок: <b>{b}</b>")
