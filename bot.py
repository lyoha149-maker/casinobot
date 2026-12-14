import telebot
from telebot import types
from supabase import create_client, Client
import os, random, time, threading
from http.server import HTTPServer, BaseHTTPRequestHandler

class KeepAliveHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive!")
    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

threading.Thread(target=lambda: HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8080))), KeepAliveHandler).serve_forever(), daemon=True).start()

TOKEN = "9119610486:AAGmG6daQb5LO8JNLjTME4Ji3b1z9_Pmz3U"
ADMIN_ID = 6962796379
SUPABASE_URL = "https://usfmwxlewlanosvtosrp.supabase.co"
SUPABASE_KEY = "sb_publishable_hR7Rh4NzpzKVoM-3HApD3Q_thaTiAgy"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
bot = telebot.TeleBot(TOKEN, num_threads=16)
active_games = {}
active_trades = {}

STATUSES = {
    "🥉 Бронза — 500": {"name": "🥉 Бронза", "price": 500},
    "🥈 Серебро — 1500": {"name": "🥈 Серебро", "price": 1500},
    "🥇 Золото — 5000": {"name": "🥇 Золото", "price": 5000},
    "💎 Мажор — 15000": {"name": "💎 Мажор", "price": 15000},
    "👑 Король Казино — 50000": {"name": "👑 Король Казино", "price": 50000},
}

CASES = {
    "📦 Обычный кейс — 400": {"name": "📦 Обычный кейс", "price": 400, "rewards": [
        {"label": "150 токенов", "type": "coins", "value": 150, "weight": 53},
        {"label": "600 токенов", "type": "coins", "value": 600, "weight": 30},
        {"label": "⛏️ Буст клика (+2 навсегда)", "type": "click", "value": 2, "weight": 15},
        {"label": "Эксклюзивный статус 🍀 Везунчик", "type": "status", "value": "🍀 Везунчик", "weight": 2},
    ]},
    "💼 Бизнес-кейс — 3000": {"name": "💼 Бизнес-кейс", "price": 3000, "rewards": [
        {"label": "1 200 токенов", "type": "coins", "value": 1200, "weight": 52},
        {"label": "5 000 токенов", "type": "coins", "value": 5000, "weight": 30},
        {"label": "⛏️ Буст клика (+10 навсегда)", "type": "click", "value": 10, "weight": 15},
        {"label": "Эксклюзивный статус 🎩 Акула бизнеса", "type": "status", "value": "🎩 Акула бизнеса", "weight": 3},
    ]},
    "🔥 Мифический кейс — 20000": {"name": "🔥 Мифический кейс", "price": 20000, "rewards": [
        {"label": "8 000 токенов", "type": "coins", "value": 8000, "weight": 53.5},
        {"label": "35 000 токенов", "type": "coins", "value": 35000, "weight": 30},
        {"label": "⛏️ Буст клика (+50 навсегда)", "type": "click", "value": 50, "weight": 15},
        {"label": "Легендарный статус 🐉 Повелитель Азарта", "type": "status", "value": "🐉 Повелитель Азарта", "weight": 1.5},
    ]},
}

user_cache = {}
db_lock = threading.Lock()

def get_user(user_id):
    uid = str(user_id)
    with db_lock:
        if uid in user_cache:
            return user_cache[uid]
        res = supabase.table("users").select("*").eq("user_id", uid).execute()
        if not res.data:
            new_user = {"user_id": uid, "balance": 100, "a": 1, "cost": 150, "last_bonus": 0, "status": "👶 Новичок"}
            supabase.table("users").insert(new_user).execute()
            user_cache[uid] = new_user
            return new_user
        user_cache[uid] = res.data[0]
        return user_cache[uid]

def update_user(user_id, u):
    uid = str(user_id)
    user_cache[uid] = u
    data = {"balance": u["balance"], "a": u["a"], "cost": u["cost"], "last_bonus": u["last_bonus"], "status": u["status"]}
    threading.Thread(target=lambda: supabase.table("users").update(data).eq("user_id", uid).execute(), daemon=True).start()

def main_menu_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("⛏️ Фармилка", "🎰 Казино")
    kb.row("👑 Магазин", "📦 Кейсы")
    kb.row("🏆 Топ", "🤝 Трейд")
    kb.row("🎟️ Промокод", "🎁 Бонус")
    kb.row("💵 Баланс")
    return kb



def shop_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for k in STATUSES: kb.row(k)
    kb.row("🔙 В меню")
    return kb

def cases_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for k in CASES: kb.row(k)
    kb.row("🔙 В меню")
    return kb

def farm_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("💰 Кликать")
    kb.row("⬆️ Улучшить фармилку", "🔙 В меню")
    return kb

def casino_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🎯 Границы x100", "💣 Сапёр")
    kb.row("🎲 Кости", "🎡 Рулетка")
    kb.row("🔙 В меню")
    return kb

def replay_kb(game_name):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(f"🔄 Сыграть снова: {game_name}")
    kb.row("🎰 Другая игра", "🔙 В меню")
    return kb

@bot.message_handler(commands=["give"])
def admin_give(m):
    if m.from_user.id != ADMIN_ID: return
    p = m.text.split()
    if len(p) != 3 or not p[2].lstrip("-").isdigit(): return bot.send_message(m.chat.id, "Формат: `/give ID СУММА`", parse_mode="Markdown")
    u = get_user(p[1]); u["balance"] += int(p[2]); update_user(p[1], u)
    bot.send_message(m.chat.id, f"✅ Игроку `{p[1]}` начислено **{p[2]}**. Баланс: **{u['balance']}**", parse_mode="Markdown")

@bot.message_handler(commands=["setclick"])
def admin_setclick(m):
    if m.from_user.id != ADMIN_ID: return
    p = m.text.split()
    if len(p) != 4 or not p[2].isdigit() or not p[3].isdigit(): return bot.send_message(m.chat.id, "Формат: `/setclick ID СИЛА ЦЕНА`", parse_mode="Markdown")
    u = get_user(p[1]); u["a"], u["cost"] = int(p[2]), int(p[3]); update_user(p[1], u)
    bot.send_message(m.chat.id, f"✅ Игроку `{p[1]}` установлен клик **+{u['a']}** (цена: **{u['cost']}**).", parse_mode="Markdown")

@bot.message_handler(commands=["all"])
def admin_give_all(m):
    if m.from_user.id != ADMIN_ID: return
    p = m.text.split()
    if len(p) != 2 or not p[1].isdigit(): return bot.send_message(m.chat.id, "Формат: `/all СУММА`", parse_mode="Markdown")
    amt = int(p[1]); res = supabase.table("users").select("user_id, balance").execute()
    for r in res.data:
        uid = str(r["user_id"])
        if uid in user_cache:
            user_cache[uid]["balance"] += amt
            update_user(uid, user_cache[uid])
        else:
            supabase.table("users").update({"balance": r["balance"] + amt}).eq("user_id", uid).execute()
    bot.send_message(m.chat.id, f"🎉 Всем ({len(res.data)} чел.) начислено по **{amt}** токенов!", parse_mode="Markdown")

@bot.message_handler(commands=["send"])
def admin_broadcast(m):
    if m.from_user.id != ADMIN_ID: return
    txt = m.text.replace("/send", "", 1).strip()
    if not txt: return bot.send_message(m.chat.id, "Формат: `/send Текст`", parse_mode="Markdown")
    res = supabase.table("users").select("user_id").execute(); s = b = 0
    for r in res.data:
        try: bot.send_message(int(r["user_id"]), txt); s += 1; time.sleep(0.05)
        except Exception: b += 1
    bot.send_message(m.chat.id, f"📢 Рассылка завершена!\n✅ Доставлено: **{s}**\n🚫 Блок: **{b}**", parse_mode="Markdown")

@bot.message_handler(commands=["start"])
def cmd_start(m):
    u = get_user(m.from_user.id); active_games.pop(m.from_user.id, None)
    bot.send_message(m.chat.id, f"Привет! Я бот-казино и кликер 🎰💸\n\n🔥 **Доступно:** Фармилка ⛏️, Магазин 👑, Кейсы 📦, Бонус 🎁, Трейды (`/trade`) и Казино 🎰\n💵 Твой баланс: **{u['balance']}** токенов", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "🔙 В меню")
def back_to_menu(m):
    active_games.pop(m.from_user.id, None); u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"🏠 Главное меню\n💵 Баланс: **{u['balance']}** токенов", parse_mode="Markdown", reply_markup=main_menu_kb())

top_cache = {"time": 0, "text": ""}

@bot.message_handler(func=lambda m: m.text == "🏆 Топ")
def show_top(m):
    now = time.time()
    if now - top_cache["time"] > 15 or not top_cache["text"]:
        res = supabase.table("users").select("user_id, balance, status").order("balance", desc=True).limit(10).execute()
        if not res.data:
            return bot.send_message(m.chat.id, "🏆 Список лидеров пока пуст!")
        lines = ["🏆 **ТОП-10 БОГАЧЕЙ КАЗИНО**\n"]
        medals = ["🥇", "🥈", "🥉"]
        for i, row in enumerate(res.data):
            place = medals[i] if i < 3 else f"**{i + 1}.**"
            lines.append(f"{place} {row['status']} (`{row['user_id']}`) — **{row['balance']}** 💰")
        top_cache["text"] = "\n".join(lines)
        top_cache["time"] = now
    bot.send_message(m.chat.id, top_cache["text"], parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(commands=["pay"])
def pay_user(m):
    parts = m.text.split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        return bot.send_message(m.chat.id, "💸 Формат: `/pay ID_ИГРОКА СУММА`", parse_mode="Markdown")
    target_id, amount, sender_id = parts[1], int(parts[2]), str(m.from_user.id)
    if target_id == sender_id or amount <= 0:
        return bot.send_message(m.chat.id, "❌ Неверная сумма или получатель!")
    sender = get_user(sender_id)
    if sender["balance"] < amount:
        return bot.send_message(m.chat.id, f"❌ Недостаточно средств! Баланс: **{sender['balance']}** 💰", parse_mode="Markdown")
    check = supabase.table("users").select("user_id").eq("user_id", target_id).execute()
    if not check.data:
        return bot.send_message(m.chat.id, "❌ Игрок с таким ID не найден!")
    target = get_user(target_id)
    sender["balance"] -= amount
    target["balance"] += amount
    update_user(sender_id, sender)
    update_user(target_id, target)
    bot.send_message(m.chat.id, f"✅ Переведено **{amount}** 💰 игроку `{target_id}`!", parse_mode="Markdown")
    try:
        bot.send_message(int(target_id), f"💸 Вам пришёл перевод **+{amount}** 💰 от `{sender_id}`!", parse_mode="Markdown")
    except Exception:
        pass
def trade_setup_kb(uid):
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("💰 Указать токены", callback_data="tr_coins"),
        types.InlineKeyboardButton("👑 Статус в трейд", callback_data="tr_status")
    )
    kb.row(
        types.InlineKeyboardButton("⛏️ Передать клик", callback_data="tr_click"),
        types.InlineKeyboardButton("🔄 Сбросить", callback_data="tr_reset")
    )
    kb.row(
        types.InlineKeyboardButton("📨 Отправить оффер", callback_data="tr_send"),
        types.InlineKeyboardButton("❌ Отмена", callback_data="tr_cancel")
    )
    return kb

def trade_summary_text(tr):
    items = []
    if tr["coins"] > 0:
        items.append(f"💰 **{tr['coins']}** токенов")
    if tr["status"]:
        items.append(f"👑 Статус **{tr['status']}**")
    if tr["click"] > 0:
        items.append(f"⛏️ **+{tr['click']}** к силе клика")
    offer = "\n".join(f"• {x}" for x in items) if items else "• Пока ничего не выбрано"
    return (
        f"🤝 **Создание трейда** для `{tr['to_id']}`\n\n"
        f"**Вы отдаёте:**\n{offer}\n\n"
        f"Выберите, что добавить в предложение:"
    )

@bot.message_handler(func=lambda m: m.text == "🤝 Трейд")
def ask_trade_id(m):
    active_games[m.from_user.id] = {"game": "trade_init", "step": "enter_trade_id"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True); kb.row("🔙 В меню")
    bot.send_message(m.chat.id, "🤝 Введите **ID игрока**, которому хотите предложить трейд (свой ID можно посмотреть в **💵 Баланс**):", parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(commands=["trade"])
def cmd_trade(m):
    parts = m.text.split()
    sender_id = str(m.from_user.id)
    if len(parts) != 2 or not parts[1].isdigit():
        return bot.send_message(m.chat.id, "🤝 Формат: `/trade ID_ИГРОКА`\nПосле этого вы сможете выбрать токены, статус или силу клика для обмена.", parse_mode="Markdown")
    target_id = parts[1]
    if target_id == sender_id:
        return bot.send_message(m.chat.id, "❌ Нельзя отправить трейд самому себе!")
    check = supabase.table("users").select("user_id").eq("user_id", target_id).execute()
    if not check.data:
        return bot.send_message(m.chat.id, "❌ Игрок с таким ID не найден!")
    active_games.pop(m.from_user.id, None)
    tr = {"from_id": sender_id, "to_id": target_id, "coins": 0, "status": None, "click": 0, "locked": False}
    active_trades[sender_id] = tr
    bot.send_message(m.chat.id, trade_summary_text(tr), parse_mode="Markdown", reply_markup=trade_setup_kb(sender_id))

@bot.callback_query_handler(func=lambda c: c.data.startswith("tr_"))
def handle_trade_callbacks(c):
    uid = str(c.from_user.id)
    data = c.data

    if data.startswith("tr_acc_") or data.startswith("tr_dec_"):
        sender_id = data.split("_")[2]
        tr = active_trades.get(sender_id)
        if not tr or not tr.get("locked") or tr["to_id"] != uid:
            return bot.answer_callback_query(c.id, "❌ Этот трейд уже неактуален!", show_alert=True)
        active_trades.pop(sender_id, None)

        if data.startswith("tr_dec_"):
            bot.answer_callback_query(c.id, "❌ Трейд отклонён")
            bot.edit_message_text("❌ Вы отклонили предложение трейда.", c.message.chat.id, c.message.message_id)
            try:
                bot.send_message(int(sender_id), f"❌ Игрок `{uid}` отклонил ваш трейд.", parse_mode="Markdown")
            except Exception:
                pass
            return

        sender = get_user(sender_id)
        receiver = get_user(uid)
        if sender["balance"] < tr["coins"]:
            return bot.answer_callback_query(c.id, "❌ У отправителя уже не хватает токенов!", show_alert=True)
        if tr["status"] and sender["status"] != tr["status"]:
            return bot.answer_callback_query(c.id, "❌ У отправителя изменился статус!", show_alert=True)
        if tr["click"] > 0 and (sender["a"] - tr["click"]) < 1:
            return bot.answer_callback_query(c.id, "❌ У отправителя недостаточно силы клика!", show_alert=True)

        sender["balance"] -= tr["coins"]
        receiver["balance"] += tr["coins"]
        if tr["status"]:
            receiver["status"] = tr["status"]
            sender["status"] = "👶 Новичок"
        if tr["click"] > 0:
            sender["a"] -= tr["click"]
            receiver["a"] += tr["click"]

        update_user(sender_id, sender)
        update_user(uid, receiver)
        bot.answer_callback_query(c.id, "✅ Трейд выполнен!")
        bot.edit_message_text(f"✅ **Трейд успешно завершён!**\nПолучено от `{sender_id}`.", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
        try:
            bot.send_message(int(sender_id), f"🤝 Игрок `{uid}` **принял** ваш трейд! Предметы переданы.", parse_mode="Markdown")
        except Exception:
            pass
        return

    tr = active_trades.get(uid)
    if not tr or tr.get("locked"):
        return bot.answer_callback_query(c.id, "❌ Активный трейд не найден.", show_alert=True)

    u = get_user(uid)
    if data == "tr_cancel":
        active_trades.pop(uid, None)
        bot.answer_callback_query(c.id, "Отменено")
        return bot.edit_message_text("❌ Создание трейда отменено.", c.message.chat.id, c.message.message_id)

    if data == "tr_reset":
        tr.update({"coins": 0, "status": None, "click": 0})
        bot.answer_callback_query(c.id, "Сброшено")
        return bot.edit_message_text(trade_summary_text(tr), c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=trade_setup_kb(uid))

    if data == "tr_status":
        if u["status"] == "👶 Новичок":
            return bot.answer_callback_query(c.id, "❌ Базовый статус 👶 Новичок нельзя передать!", show_alert=True)
        tr["status"] = None if tr["status"] else u["status"]
        bot.answer_callback_query(c.id, "Статус обновлён")
        return bot.edit_message_text(trade_summary_text(tr), c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=trade_setup_kb(uid))

    if data == "tr_coins":
        active_games[c.from_user.id] = {"game": "trade", "step": "trade_coins", "msg_id": c.message.message_id}
        bot.answer_callback_query(c.id)
        return bot.send_message(c.message.chat.id, f"💰 Введите сумму токенов для трейда (Ваш баланс: **{u['balance']}**):", parse_mode="Markdown")

    if data == "tr_click":
        max_give = u["a"] - 1
        if max_give <= 0:
            return bot.answer_callback_query(c.id, "❌ Минимальный клик +1 должен остаться у вас!", show_alert=True)
        active_games[c.from_user.id] = {"game": "trade", "step": "trade_click", "msg_id": c.message.message_id}
        bot.answer_callback_query(c.id)
        return bot.send_message(c.message.chat.id, f"⛏️ Сколько силы клика передать? (Максимум: **{max_give}**):", parse_mode="Markdown")

    if data == "tr_send":
        if tr["coins"] == 0 and not tr["status"] and tr["click"] == 0:
            return bot.answer_callback_query(c.id, "⚠️ Добавьте хотя бы что-то в трейд!", show_alert=True)
        tr["locked"] = True
        items = []
        if tr["coins"] > 0: items.append(f"💰 **{tr['coins']}** токенов")
        if tr["status"]: items.append(f"👑 Статус **{tr['status']}**")
        if tr["click"] > 0: items.append(f"⛏️ **+{tr['click']}** к силе клика")
        offer_txt = "\n".join(f"• {x}" for x in items)

        kb = types.InlineKeyboardMarkup()
        kb.row(
            types.InlineKeyboardButton("✅ Принять", callback_data=f"tr_acc_{uid}"),
            types.InlineKeyboardButton("❌ Отклонить", callback_data=f"tr_dec_{uid}")
        )
        try:
            bot.send_message(
                int(tr["to_id"]),
                f"🤝 **Вам пришёл трейд от `{uid}`!**\n\n**Вам предлагают:**\n{offer_txt}",
                parse_mode="Markdown",
                reply_markup=kb
            )
            bot.answer_callback_query(c.id, "📨 Оффер отправлен!")
            bot.edit_message_text(f"📨 Трейд отправлен игроку `{tr['to_id']}`! Ожидайте ответа.", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
        except Exception:
            active_trades.pop(uid, None)
            bot.answer_callback_query(c.id, "❌ Не удалось отправить сообщение игроку.", show_alert=True)
@bot.message_handler(commands=["newpromo"])
def create_promo(m):
    if m.from_user.id != ADMIN_ID:
        return
    parts = m.text.split()
    if len(parts) != 4 or not parts[2].isdigit() or not parts[3].isdigit():
        return bot.send_message(m.chat.id, "Формат: `/newpromo КОД НАГРАДА АКТИВАЦИЙ`", parse_mode="Markdown")
    code, reward, uses = parts[1].upper(), int(parts[2]), int(parts[3])
    supabase.table("promos").upsert({"code": code, "reward": reward, "uses_left": uses}).execute()
    bot.send_message(m.chat.id, f"🎟️ Промокод **`{code}`** создан! Награда: **{reward}** 💰 (активаций: **{uses}**)", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "🎟️ Промокод")
def ask_promo(m):
    active_games[m.from_user.id] = {"game": "promo", "step": "enter_promo"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🔙 В меню")
    bot.send_message(m.chat.id, "🎟️ Введите промокод:", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text == "💵 Баланс")
def check_balance(m):
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"👤 **Ваш профиль**\n🏅 Статус: **{u['status']}**\n💵 Баланс: **{u['balance']}** токенов\n⛏️ Клик: **+{u['a']}**\n🆔 ID: `{m.from_user.id}`", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "👑 Магазин")
def open_shop(m):
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"👑 **Магазин статусов**\n🏅 Текущий: **{u['status']}**\n💵 Баланс: **{u['balance']}** токенов\n\nВыберите статус:", parse_mode="Markdown", reply_markup=shop_kb())

@bot.message_handler(func=lambda m: m.text in STATUSES)
def buy_status(m):
    u = get_user(m.from_user.id); item = STATUSES[m.text]
    if u["status"] == item["name"]: return bot.send_message(m.chat.id, f"⚠️ У вас уже есть статус **{item['name']}**!", parse_mode="Markdown", reply_markup=shop_kb())
    if u["balance"] < item["price"]: return bot.send_message(m.chat.id, f"❌ Недостаточно токенов! Нужно **{item['price']}**.", parse_mode="Markdown", reply_markup=shop_kb())
    u["balance"] -= item["price"]; u["status"] = item["name"]; update_user(m.from_user.id, u)
    bot.send_message(m.chat.id, f"🎉 Вы купили статус **{item['name']}**!\n💵 Остаток: **{u['balance']}** токенов.", parse_mode="Markdown", reply_markup=shop_kb())

@bot.message_handler(func=lambda m: m.text == "📦 Кейсы")
def open_cases_menu(m):
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"📦 **Кейсы с наградами**\n💵 Баланс: **{u['balance']}** токенов\n\nВнутри падают токены, буст клика или **редчайшие статусы**, которых нет в магазине!\nВыберите кейс:", parse_mode="Markdown", reply_markup=cases_kb())

@bot.message_handler(func=lambda m: m.text in CASES)
def open_single_case(m):
    u = get_user(m.from_user.id); case = CASES[m.text]
    if u["balance"] < case["price"]: return bot.send_message(m.chat.id, f"❌ Не хватает токенов! Нужно **{case['price']}**.", parse_mode="Markdown", reply_markup=cases_kb())
    u["balance"] -= case["price"]
    msg = bot.send_message(m.chat.id, f"⏳ Открываем **{case['name']}**...", parse_mode="Markdown")
    time.sleep(1.2)
    won = random.choices(case["rewards"], weights=[r["weight"] for r in case["rewards"]], k=1)[0]
    extra = ""
    if won["type"] == "coins": u["balance"] += won["value"]
    elif won["type"] == "click": u["a"] += won["value"]
    elif won["type"] == "status":
        if u["status"] == won["value"]:
            comp = int(case["price"] * 1.5); u["balance"] += comp
            extra = f"\n♻️ Дубликат редкого статуса — компенсация **+{comp}** токенов!"
        else: u["status"] = won["value"]
    update_user(m.from_user.id, u)
    bot.edit_message_text(chat_id=m.chat.id, message_id=msg.message_id, text=f"🎉 **{case['name']} открыт!**\n🎁 Выпало: **{won['label']}**{extra}\n\n🏅 Статус: **{u['status']}**\n⛏️ Клик: **+{u['a']}**\n💵 Баланс: **{u['balance']}** токенов", parse_mode="Markdown")

click_counts = {}

@bot.message_handler(func=lambda m: m.text == "⛏️ Фармилка")
def open_farm(m):
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"⛏️ **Фармилка**\n💵 Баланс: **{u['balance']}** токенов\n⚡ Доход за клик: **+{u['a']}**", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "💰 Кликать")
def farm_click(m):
    uid = m.from_user.id
    u = get_user(uid)
    u["balance"] += u["a"]
    user_cache[str(uid)] = u
    click_counts[uid] = click_counts.get(uid, 0) + 1
    if click_counts[uid] % 5 == 0:
        update_user(uid, u)
    bot.send_message(m.chat.id, f"💰 **+{u['a']}** токенов! (Баланс: **{u['balance']}**)", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "⬆️ Улучшить фармилку")
def farm_upgrade(m):
    u = get_user(m.from_user.id)
    if u["balance"] < u["cost"]:
        return bot.send_message(m.chat.id, f"❌ Не хватает токенов! Нужно **{u['cost']}**, у тебя **{u['balance']}**.", parse_mode="Markdown", reply_markup=farm_kb())
    u["balance"] -= u["cost"]
    u["a"] = 10 if u["a"] == 1 else u["a"] + 20
    u["cost"] = int(round((u["cost"] * 2.5) / 50.0) * 50)
    update_user(m.from_user.id, u)
    bot.send_message(m.chat.id, f"✅ Фармилка улучшена!\n⚡ Новый доход: **+{u['a']}** за клик\n⬆️ Следующее улучшение: **{u['cost']}** токенов\n💵 Баланс: **{u['balance']}**", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "🎁 Бонус")
def daily_bonus(m):
    u = get_user(m.from_user.id); now = time.time()
    if now - u["last_bonus"] >= 86400:
        rew = random.randint(150, 500); u["balance"] += rew; u["last_bonus"] = now; update_user(m.from_user.id, u)
        bot.send_message(m.chat.id, f"🎁 Ежедневный подарок: **+{rew}** токенов!\n💵 Баланс: **{u['balance']}**", parse_mode="Markdown", reply_markup=main_menu_kb())
    else:
        rem = int(86400 - (now - u["last_bonus"]))
        bot.send_message(m.chat.id, f"⏳ Следующий бонус через **{rem // 3600} ч. {(rem % 3600) // 60} мин.**", parse_mode="Markdown", reply_markup=main_menu_kb())
def mines_kb(st, reveal=False):
    kb = types.InlineKeyboardMarkup(row_width=5)
    btns = []
    for i in range(25):
        if i in st["opened"]:
            btns.append(types.InlineKeyboardButton("💎", callback_data="m_ignore"))
        elif reveal and i in st["bombs"]:
            btns.append(types.InlineKeyboardButton("💣", callback_data="m_ignore"))
        else:
            btns.append(types.InlineKeyboardButton("⬜", callback_data=f"m_cell_{i}"))
    kb.add(*btns)
    if not reveal and len(st["opened"]) > 0:
        win = int(st["bet"] * st["mult"])
        kb.add(types.InlineKeyboardButton(f"💰 Забрать {win} (x{st['mult']})", callback_data="m_cashout"))
    return kb

@bot.callback_query_handler(func=lambda c: c.data.startswith("m_"))
def handle_mines_cb(c):
    uid = c.from_user.id
    st = active_games.get(uid)
    if not st or st.get("game") != "💣 Сапёр" or st.get("step") != "mines_play":
        return bot.answer_callback_query(c.id, "❌ Игра уже завершена!", show_alert=True)
    if c.data == "m_ignore":
        return bot.answer_callback_query(c.id)

    u = get_user(uid)
    if c.data == "m_cashout":
        win = int(st["bet"] * st["mult"])
        u["balance"] += win
        update_user(uid, u)
        active_games.pop(uid, None)
        bot.answer_callback_query(c.id, f"💰 Забрано +{win}!")
        bot.edit_message_text(f"💰 **Вы забрали выигрыш: +{win}** (x{st['mult']})!\n💵 Баланс: **{u['balance']}**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st, reveal=True))
        return bot.send_message(c.message.chat.id, "Хотите сыграть ещё раз?", reply_markup=replay_kb("💣 Сапёр"))

    idx = int(c.data.split("_")[2])
    if idx in st["opened"]:
        return bot.answer_callback_query(c.id)

    if idx in st["bombs"]:
        active_games.pop(uid, None)
        bot.answer_callback_query(c.id, "💥 БАБАХ!")
        bot.edit_message_text(f"💥 **БАБАХ! Вы попали на мину!**\nСтавка **{st['bet']}** сгорела.", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st, reveal=True))
        return bot.send_message(c.message.chat.id, "Хотите сыграть ещё раз?", reply_markup=replay_kb("💣 Сапёр"))

    st["opened"].add(idx)
    safe_left = 25 - st["bomb_count"] - (len(st["opened"]) - 1)
    total_left = 25 - (len(st["opened"]) - 1)
    st["mult"] = round(st["mult"] * (total_left / safe_left) * 0.97, 2)
    bot.answer_callback_query(c.id, f"💎 Чисто! x{st['mult']}")

    if len(st["opened"]) == 25 - st["bomb_count"]:
        win = int(st["bet"] * st["mult"])
        u["balance"] += win
        update_user(uid, u)
        active_games.pop(uid, None)
        bot.edit_message_text(f"🏆 **ПОЛНАЯ ЗАЧИСТКА!** Выигрыш: **+{win}** (x{st['mult']})!", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st, reveal=True))
        return bot.send_message(c.message.chat.id, "Хотите сыграть ещё раз?", reply_markup=replay_kb("💣 Сапёр"))

    bot.edit_message_text(
        f"💣 **Сапёр 5×5** | Бомб: **{st['bomb_count']}**\n"
        f"Ставка: **{st['bet']}** | Множитель: **x{st['mult']}**",
        c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st)
    )

@bot.message_handler(func=lambda m: m.text in ("🎰 Казино", "🎰 Другая игра"))
def open_casino(m):
    active_games.pop(m.from_user.id, None); u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"🎰 Казино | Баланс: **{u['balance']}** токенов\nВыберите игру:", parse_mode="Markdown", reply_markup=casino_kb())

@bot.message_handler(func=lambda m: m.text in ("🎯 Границы x100", "💣 Сапёр", "🎲 Кости", "🎡 Рулетка") or (m.text and m.text.startswith("🔄 Сыграть снова: ")))
def select_game(m):
    game_name = m.text.replace("🔄 Сыграть снова: ", "", 1) if m.text.startswith("🔄 Сыграть снова: ") else m.text
    if game_name not in ("🎯 Границы x100", "💣 Сапёр", "🎲 Кости", "🎡 Рулетка"):
        return
    u = get_user(m.from_user.id)
    if u["balance"] <= 0: return bot.send_message(m.chat.id, "❌ У тебя 0 токенов! Иди в фармилку ⛏️", reply_markup=main_menu_kb())
    active_games[m.from_user.id] = {"game": game_name, "step": "bet"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True); kb.row(str(u["balance"])); kb.row("🔙 В меню")
    bot.send_message(m.chat.id, f"🎮 **{game_name}** | Баланс: **{u['balance']}**\nВведите ставку:", parse_mode="Markdown", reply_markup=kb)

def handle_steps(m):
    uid = m.from_user.id
    u = get_user(uid)
    if uid not in active_games:
        return bot.send_message(m.chat.id, "🤔 Пользуйся кнопками меню:", reply_markup=main_menu_kb())
    st = active_games[uid]
    game = st["game"]
        if st["step"] == "enter_trade_id":
        active_games.pop(uid, None)
        target_id = m.text.strip()
        sender_id = str(uid)
        if not target_id.isdigit() or target_id == sender_id:
            return bot.send_message(m.chat.id, "❌ Неверный ID игрока!", reply_markup=main_menu_kb())
        if target_id not in user_cache:
            check = supabase.table("users").select("user_id").eq("user_id", target_id).execute()
            if not check.data:
                return bot.send_message(m.chat.id, "❌ Игрок с таким ID не найден!", reply_markup=main_menu_kb())
        tr = {"from_id": sender_id, "to_id": target_id, "coins": 0, "status": None, "click": 0, "locked": False}
        active_trades[sender_id] = tr
        bot.send_message(m.chat.id, "👇 Настройте предложение:", reply_markup=main_menu_kb())
        return bot.send_message(m.chat.id, trade_summary_text(tr), parse_mode="Markdown", reply_markup=trade_setup_kb(sender_id))

    if st["step"] == "trade_coins":
        active_games.pop(uid, None)
        tr = active_trades.get(str(uid))
        if not tr or tr.get("locked"):
            return bot.send_message(m.chat.id, "❌ Трейд уже неактивен.", reply_markup=main_menu_kb())
        if not m.text.isdigit() or int(m.text) < 0 or int(m.text) > u["balance"]:
            return bot.send_message(m.chat.id, f"⚠️ Неверная сумма! Доступно: **{u['balance']}**. Нажмите кнопку в трейде снова.", parse_mode="Markdown")
        tr["coins"] = int(m.text)
        bot.send_message(m.chat.id, f"✅ Сумма **{tr['coins']}** 💰 установлена в трейде!")
        try:
            bot.edit_message_text(trade_summary_text(tr), m.chat.id, st["msg_id"], parse_mode="Markdown", reply_markup=trade_setup_kb(str(uid)))
        except Exception:
            bot.send_message(m.chat.id, trade_summary_text(tr), parse_mode="Markdown", reply_markup=trade_setup_kb(str(uid)))
        return

    if st["step"] == "trade_click":
        active_games.pop(uid, None)
        tr = active_trades.get(str(uid))
        if not tr or tr.get("locked"):
            return bot.send_message(m.chat.id, "❌ Трейд уже неактивен.", reply_markup=main_menu_kb())
        max_give = u["a"] - 1
        if not m.text.isdigit() or int(m.text) < 0 or int(m.text) > max_give:
            return bot.send_message(m.chat.id, f"⚠️ Неверное число! Максимум можно передать: **{max_give}**. Нажмите кнопку в трейде снова.", parse_mode="Markdown")
        tr["click"] = int(m.text)
        bot.send_message(m.chat.id, f"✅ В трейд добавлено **+{tr['click']}** ⛏️ к клику!")
        try:
            bot.edit_message_text(trade_summary_text(tr), m.chat.id, st["msg_id"], parse_mode="Markdown", reply_markup=trade_setup_kb(str(uid)))
        except Exception:
            bot.send_message(m.chat.id, trade_summary_text(tr), parse_mode="Markdown", reply_markup=trade_setup_kb(str(uid)))
        return

    if st["step"] == "enter_promo":
        active_games.pop(uid, None)
        code = m.text.strip().upper()
        res = supabase.table("promos").select("*").eq("code", code).execute()
        if not res.data or res.data[0]["uses_left"] <= 0:
            return bot.send_message(m.chat.id, "❌ Промокод не найден или закончился!", reply_markup=main_menu_kb())
        promo = res.data[0]
        u["balance"] += promo["reward"]
        update_user(uid, u)
        supabase.table("promos").update({"uses_left": promo["uses_left"] - 1}).eq("code", code).execute()
        return bot.send_message(m.chat.id, f"🎉 Промокод **`{code}`** активирован! **+{promo['reward']}** 💰", parse_mode="Markdown", reply_markup=main_menu_kb())

    if st["step"] == "bet":
        if not m.text.isdigit():
            return bot.send_message(m.chat.id, "⚠️ Введи ставку цифрами!")
        bet = int(m.text)
        if bet <= 0 or bet > u["balance"]:
            return bot.send_message(m.chat.id, f"❌ Неверная ставка! Баланс: {u['balance']}")
        u["balance"] -= bet
        update_user(uid, u)
        st["bet"] = bet
        if game == "🎯 Границы x100":
            st.update({"step": "bounds_guess", "secret": random.randint(1, 100), "min": 1, "max": 100, "mult": 100.0})
            bot.send_message(m.chat.id, "🔢 Загадано от **1 до 100** (x100). Введи число:", parse_mode="Markdown", reply_markup=types.ReplyKeyboardRemove())
        elif game == "💣 Сапёр":
            st["step"] = "mines_bombs"
            kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row("3", "5", "10", "15")
            kb.row("🔙 В меню")
            bot.send_message(m.chat.id, "💣 Сколько бомб поставить на поле 5×5? (Выбери кнопку или введи число от **1 до 24**):", parse_mode="Markdown", reply_markup=kb)
        elif game == "🎲 Кости":
            st["step"] = "dice_pick"
            kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row("1-3 (x2)", "4-6 (x2)")
            kb.row("1", "2", "3", "4", "5", "6")
            bot.send_message(m.chat.id, "🎲 Выбери диапазон (x2) или число (x6):", reply_markup=kb)
        elif game == "🎡 Рулетка":
            st["step"] = "roulette_pick"
            kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row("🔴 Красный (x2)", "⚫ Чёрный (x2)")
            kb.row("🧶 Мохнатый (x5)")
            bot.send_message(m.chat.id, "🎡 Выбери ставку:", reply_markup=kb)
        return

    if st["step"] == "mines_bombs":
        if not m.text.isdigit() or not (1 <= int(m.text) <= 24):
            return bot.send_message(m.chat.id, "⚠️ Введи количество бомб от **1 до 24**!", parse_mode="Markdown")
        b_cnt = int(m.text)
        bombs = set(random.sample(range(25), b_cnt))
        st.update({"step": "mines_play", "bomb_count": b_cnt, "bombs": bombs, "opened": set(), "mult": 1.0})
        bot.send_message(m.chat.id, "🎮 Поле создано! Открывай клетки:", reply_markup=types.ReplyKeyboardRemove())
        bot.send_message(
            m.chat.id,
            f"💣 **Сапёр 5×5** | Бомб: **{b_cnt}**\n"
            f"Ставка: **{st['bet']}** | Множитель: **x1.0**",
            parse_mode="Markdown",
            reply_markup=mines_kb(st)
        )
        return

    if st["step"] == "bounds_guess":
        if not m.text.isdigit():
            return bot.send_message(m.chat.id, "⚠️ Введи число от 1 до 100!")
        g = int(m.text)
        sec = st["secret"]
        if g == sec:
            win = int(st["bet"] * st["mult"])
            u["balance"] += win
            update_user(uid, u)
            active_games.pop(uid, None)
            return bot.send_message(m.chat.id, f"🔥 **ПОПАДАНИЕ!** Число: {sec}\n💰 Выигрыш: **+{win}** (x{st['mult']})\n💵 Баланс: {u['balance']}", parse_mode="Markdown", reply_markup=replay_kb("🎯 Границы x100"))
        if g < st["min"] or g > st["max"]:
            st["mult"] = round(st["mult"] * 0.25, 1)
            if st["mult"] < 1.0:
                active_games.pop(uid, None)
                bot.send_message(m.chat.id, f"🤦‍♂️ Мимо границ {st['min']}-{st['max']}! Проигрыш. Было: {sec}", reply_markup=replay_kb("🎯 Границы x100"))
            else:
                bot.send_message(m.chat.id, f"🤦‍♂️ Мимо границ **{st['min']}-{st['max']}**! Штраф до **x{st['mult']}**. Введи число:", parse_mode="Markdown")
        else:
            if g < sec:
                st["min"] = g + 1
                d = "⬆️ БОЛЬШЕ"
            else:
                st["max"] = g - 1
                d = "⬇️ МЕНЬШЕ"
            st["mult"] = round(st["mult"] / 2.5, 1)
            if st["mult"] < 1.0:
                active_games.pop(uid, None)
                bot.send_message(m.chat.id, f"💀 Икс упал ниже x1! Было загадано: **{sec}**", parse_mode="Markdown", reply_markup=replay_kb("🎯 Границы x100"))
            else:
                bot.send_message(m.chat.id, f"{d} | Границы: **{st['min']}-{st['max']}** | Икс: **x{st['mult']}**", parse_mode="Markdown")
        return

    if st["step"] == "dice_pick":
        if m.text not in ("1-3 (x2)", "4-6 (x2)", "1", "2", "3", "4", "5", "6"):
            return bot.send_message(m.chat.id, "Нажми кнопку!")
        dice = random.randint(1, 6)
        win = 0
        if (m.text == "1-3 (x2)" and dice <= 3) or (m.text == "4-6 (x2)" and dice >= 4):
            win = st["bet"] * 2
        elif m.text.isdigit() and int(m.text) == dice:
            win = st["bet"] * 6
        active_games.pop(uid, None)
        if win > 0:
            u["balance"] += win
            update_user(uid, u)
            bot.send_message(m.chat.id, f"🎲 Выпало **{dice}**! Выигрыш: **+{win}**!", parse_mode="Markdown", reply_markup=replay_kb("🎲 Кости"))
        else:
            bot.send_message(m.chat.id, f"🎲 Выпало **{dice}**. Не зашло!", parse_mode="Markdown", reply_markup=replay_kb("🎲 Кости"))
        return

    if st["step"] == "roulette_pick":
        if m.text not in ("🔴 Красный (x2)", "⚫ Чёрный (x2)", "🧶 Мохнатый (x5)"):
            return bot.send_message(m.chat.id, "Выбери кнопку!")
        roll = random.randint(1, 11)
        res, mult = ("🔴 Красный (x2)", 2) if roll <= 5 else (("⚫ Чёрный (x2)", 2) if roll <= 10 else ("🧶 Мохнатый (x5)", 5))
        active_games.pop(uid, None)
        if m.text == res:
            win = st["bet"] * mult
            u["balance"] += win
            update_user(uid, u)
            bot.send_message(m.chat.id, f"🎡 Выпал {res}! Выигрыш: **+{win}**!", parse_mode="Markdown", reply_markup=replay_kb("🎡 Рулетка"))
        else:
            bot.send_message(m.chat.id, f"🎡 Выпал {res}. Проигрыш!", parse_mode="Markdown", reply_markup=replay_kb("🎡 Рулетка"))
        return

if __name__ == "__main__":
    bot.infinity_polling(skip_pending=True)
