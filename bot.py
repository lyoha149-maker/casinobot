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

TOKEN = "9119610486:AAF82yXAZuQ9ZstQgfJCXgQ7QXyDhldxOgQ"
ADMIN_ID = 6962796379
SUPABASE_URL = "https://usfmwxlewlanosvtosrp.supabase.co"
SUPABASE_KEY = "sb_publishable_hR7Rh4NzpzKVoM-3HApD3Q_thaTiAgy"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
bot = telebot.TeleBot(TOKEN)
active_games = {}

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
    kb.row("🏆 Топ", "🎟️ Промокод")
    kb.row("🎁 Бонус", "💵 Баланс")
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
    for r in res.data: supabase.table("users").update({"balance": r["balance"] + amt}).eq("user_id", r["user_id"]).execute()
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
    bot.send_message(m.chat.id, f"Привет! Я бот-казино и кликер 🎰💸\n\n🔥 **Доступно:** Фармилка ⛏️, Магазин 👑, Кейсы 📦, Бонус 🎁 и Казино 🎰\n💵 Твой баланс: **{u['balance']}** токенов", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "🔙 В меню")
def back_to_menu(m):
    active_games.pop(m.from_user.id, None); u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"🏠 Главное меню\n💵 Баланс: **{u['balance']}** токенов", parse_mode="Markdown", reply_markup=main_menu_kb())
@bot.message_handler(func=lambda m: m.text == "🏆 Топ")
def show_top(m):
    res = supabase.table("users").select("user_id, balance, status").order("balance", desc=True).limit(10).execute()
    if not res.data:
        return bot.send_message(m.chat.id, "🏆 Список лидеров пока пуст!")
    lines = ["🏆 **ТОП-10 БОГАЧЕЙ КАЗИНО**\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, row in enumerate(res.data):
        place = medals[i] if i < 3 else f"**{i + 1}.**"
        lines.append(f"{place} {row['status']} (`{row['user_id']}`) — **{row['balance']}** 💰")
    bot.send_message(m.chat.id, "\n".join(lines), parse_mode="Markdown", reply_markup=main_menu_kb())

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

def tap_inline_kb(power):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(f"⛏️ ТАПНУТЬ (+{power})", callback_data="tap_coin"))
    kb.add(types.InlineKeyboardButton("⬆️ Улучшить фармилку", callback_data="tap_upgrade_info"))
    return kb

@bot.message_handler(func=lambda m: m.text == "⛏️ Фармилка")
def open_farm(m):
    u = get_user(m.from_user.id)
    bot.send_message(
        m.chat.id,
        f"⛏️ **Скоростная фармилка**\n"
        f"💵 Баланс: **{u['balance']}** токенов\n"
        f"⚡ Доход за тап: **+{u['a']}**",
        parse_mode="Markdown",
        reply_markup=tap_inline_kb(u["a"])
    )

@bot.callback_query_handler(func=lambda c: c.data == "tap_coin")
def handle_inline_tap(c):
    uid = c.from_user.id
    u = get_user(uid)
    u["balance"] += u["a"]
    user_cache[str(uid)] = u

    click_counts[uid] = click_counts.get(uid, 0) + 1
    if click_counts[uid] % 5 == 0:
        update_user(uid, u)

    bot.answer_callback_query(c.id, f"+{u['a']} 💰")
    try:
        bot.edit_message_text(
            chat_id=c.message.chat.id,
            message_id=c.message.message_id,
            text=(
                f"⛏️ **Скоростная фармилка**\n"
                f"💵 Баланс: **{u['balance']}** токенов\n"
                f"⚡ Доход за тап: **+{u['a']}**"
            ),
            parse_mode="Markdown",
            reply_markup=tap_inline_kb(u["a"])
        )
    except Exception:
        pass

@bot.callback_query_handler(func=lambda c: c.data == "tap_upgrade_info")
def handle_inline_upgrade_info(c):
    u = get_user(c.from_user.id)
    next_a = 10 if u["a"] == 1 else u["a"] + 20
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(f"✅ Купить за {u['cost']} 💰", callback_data="tap_buy_upgrade"))
    kb.add(types.InlineKeyboardButton("🔙 Назад к тапам", callback_data="tap_back"))
    bot.answer_callback_query(c.id)
    bot.edit_message_text(
        chat_id=c.message.chat.id,
        message_id=c.message.message_id,
        text=(
            f"⬆️ **Улучшение фармилки**\n"
            f"💵 Баланс: **{u['balance']}** токенов\n\n"
            f"Сейчас: **+{u['a']}** за тап\n"
            f"После улучшения: **+{next_a}** за тап\n"
            f"💰 Стоимость: **{u['cost']}** токенов"
        ),
        parse_mode="Markdown",
        reply_markup=kb
    )

@bot.callback_query_handler(func=lambda c: c.data == "tap_buy_upgrade")
def handle_inline_buy_upgrade(c):
    uid = c.from_user.id
    u = get_user(uid)
    if u["balance"] < u["cost"]:
        return bot.answer_callback_query(c.id, f"❌ Не хватает токенов! Нужно {u['cost']}", show_alert=True)
    u["balance"] -= u["cost"]
    u["a"] = 10 if u["a"] == 1 else u["a"] + 20
    u["cost"] = int(round((u["cost"] * 2.5) / 50.0) * 50)
    update_user(uid, u)
    bot.answer_callback_query(c.id, f"✅ Улучшено до +{u['a']} за тап!")
    bot.edit_message_text(
        chat_id=c.message.chat.id,
        message_id=c.message.message_id,
        text=(
            f"⛏️ **Скоростная фармилка**\n"
            f"💵 Баланс: **{u['balance']}** токенов\n"
            f"⚡ Доход за тап: **+{u['a']}**"
        ),
        parse_mode="Markdown",
        reply_markup=tap_inline_kb(u["a"])
    )

@bot.callback_query_handler(func=lambda c: c.data == "tap_back")
def handle_inline_back(c):
    u = get_user(c.from_user.id)
    bot.answer_callback_query(c.id)
    bot.edit_message_text(
        chat_id=c.message.chat.id,
        message_id=c.message.message_id,
        text=(
            f"⛏️ **Скоростная фармилка**\n"
            f"💵 Баланс: **{u['balance']}** токенов\n"
            f"⚡ Доход за тап: **+{u['a']}**"
        ),
        parse_mode="Markdown",
        reply_markup=tap_inline_kb(u["a"])
    )

@bot.message_handler(func=lambda m: m.text == "🎁 Бонус")
def daily_bonus(m):
    u = get_user(m.from_user.id); now = time.time()
    if now - u["last_bonus"] >= 86400:
        rew = random.randint(150, 500); u["balance"] += rew; u["last_bonus"] = now; update_user(m.from_user.id, u)
        bot.send_message(m.chat.id, f"🎁 Ежедневный подарок: **+{rew}** токенов!\n💵 Баланс: **{u['balance']}**", parse_mode="Markdown", reply_markup=main_menu_kb())
    else:
        rem = int(86400 - (now - u["last_bonus"]))
        bot.send_message(m.chat.id, f"⏳ Следующий бонус через **{rem // 3600} ч. {(rem % 3600) // 60} мин.**", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "🎰 Казино")
def open_casino(m):
    active_games.pop(m.from_user.id, None); u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"🎰 Казино | Баланс: **{u['balance']}** токенов\nВыберите игру:", parse_mode="Markdown", reply_markup=casino_kb())

@bot.message_handler(func=lambda m: m.text in ("🎯 Границы x100", "💣 Сапёр", "🎲 Кости", "🎡 Рулетка"))
def select_game(m):
    u = get_user(m.from_user.id)
    if u["balance"] <= 0: return bot.send_message(m.chat.id, "❌ У тебя 0 токенов! Иди в фармилку ⛏️", reply_markup=main_menu_kb())
    active_games[m.from_user.id] = {"game": m.text, "step": "bet"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True); kb.row(str(u["balance"])); kb.row("🔙 В меню")
    bot.send_message(m.chat.id, f"🎮 **{m.text}** | Баланс: **{u['balance']}**\nВведите ставку:", parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(func=lambda m: True)
def handle_steps(m):
    uid = m.from_user.id
    u = get_user(uid)
    if uid not in active_games:
        return bot.send_message(m.chat.id, "🤔 Пользуйся кнопками меню:", reply_markup=main_menu_kb())
    st = active_games[uid]
    game = st["game"]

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
            st.update({"step": "mines_pick", "bomb": random.randint(1, 4)})
            kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row("1", "2", "3", "4")
            bot.send_message(m.chat.id, "💣 Выбирай клетку (1-4):", reply_markup=kb)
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
            return bot.send_message(m.chat.id, f"🔥 **ПОПАДАНИЕ!** Число: {sec}\n💰 Выигрыш: **+{win}** (x{st['mult']})\n💵 Баланс: {u['balance']}", parse_mode="Markdown", reply_markup=casino_kb())
        if g < st["min"] or g > st["max"]:
            st["mult"] = round(st["mult"] * 0.25, 1)
            if st["mult"] < 1.0:
                active_games.pop(uid, None)
                bot.send_message(m.chat.id, f"🤦‍♂️ Мимо границ {st['min']}-{st['max']}! Проигрыш. Было: {sec}", reply_markup=casino_kb())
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
                bot.send_message(m.chat.id, f"💀 Икс упал ниже x1! Было загадано: **{sec}**", parse_mode="Markdown", reply_markup=casino_kb())
            else:
                bot.send_message(m.chat.id, f"{d} | Границы: **{st['min']}-{st['max']}** | Икс: **x{st['mult']}**", parse_mode="Markdown")
        return

    if st["step"] == "mines_pick":
        if m.text not in ("1", "2", "3", "4"):
            return bot.send_message(m.chat.id, "Выбери 1, 2, 3 или 4!")
        active_games.pop(uid, None)
        if int(m.text) == st["bomb"]:
            bot.send_message(m.chat.id, f"💥 БАБАХ! Бомба в клетке {st['bomb']}.", reply_markup=casino_kb())
        else:
            win = int(st["bet"] * 1.3)
            u["balance"] += win
            update_user(uid, u)
            bot.send_message(m.chat.id, f"💎 Чисто! Бомба в {st['bomb']}. Выигрыш: **+{win}** (x1.3)", parse_mode="Markdown", reply_markup=casino_kb())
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
            bot.send_message(m.chat.id, f"🎲 Выпало **{dice}**! Выигрыш: **+{win}**!", parse_mode="Markdown", reply_markup=casino_kb())
        else:
            bot.send_message(m.chat.id, f"🎲 Выпало **{dice}**. Не зашло!", parse_mode="Markdown", reply_markup=casino_kb())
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
            bot.send_message(m.chat.id, f"🎡 Выпал {res}! Выигрыш: **+{win}**!", parse_mode="Markdown", reply_markup=casino_kb())
        else:
            bot.send_message(m.chat.id, f"🎡 Выпал {res}. Не повезло!", reply_markup=casino_kb())

print("Бот запущен со всеми обновами...")
bot.infinity_polling(skip_pending=True, allowed_updates=["message", "callback_query"])
