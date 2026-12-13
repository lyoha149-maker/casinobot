import telebot
from telebot import types
import json
import os
import random
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

class KeepAliveHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive!")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()


    

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), KeepAliveHandler)
    server.serve_forever()

threading.Thread(target=run_web_server, daemon=True).start()


# 1. Вставь токен своего бота от @BotFather (внутри кавычек)
TOKEN = "9119610486:AAGCBpb8mqh9cQ5IVW8Eki0lV7xIvBbPARU"

# 2. Вставь свой числовой Telegram ID (узнать можно через @userinfobot)
ADMIN_ID = 6962796379

bot = telebot.TeleBot(TOKEN)
DB_FILE = "users.json"

def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def get_user(user_id):
    db = load_db()
    uid = str(user_id)
    if uid not in db:
        db[uid] = {"balance": 100, "a": 1, "cost": 150, "last_bonus": 0}
        save_db(db)
    return db[uid]

def update_user(user_id, user_data):
    db = load_db()
    db[str(user_id)] = user_data
    save_db(db)

active_games = {}

def main_menu_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("⛏️ Фармилка", "🎰 Казино")
    kb.row("🎁 Бонус", "💵 Баланс")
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
def admin_give(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 3 or not parts[2].lstrip("-").isdigit():
        bot.send_message(message.chat.id, "Формат: `/give ID СУММА`", parse_mode="Markdown")
        return
    user = get_user(parts[1])
    user["balance"] += int(parts[2])
    update_user(parts[1], user)
    bot.send_message(message.chat.id, f"✅ Игроку `{parts[1]}` начислено **{parts[2]}**. Баланс: **{user['balance']}**", parse_mode="Markdown")

@bot.message_handler(commands=["setclick"])
def admin_setclick(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 4 or not parts[2].isdigit() or not parts[3].isdigit():
        bot.send_message(message.chat.id, "Формат: `/setclick ID СИЛА ЦЕНА`", parse_mode="Markdown")
        return
    user = get_user(parts[1])
    user["a"] = int(parts[2])
    user["cost"] = int(parts[3])
    update_user(parts[1], user)
    bot.send_message(message.chat.id, f"✅ Игроку `{parts[1]}` установлен клик **+{user['a']}** (цена: **{user['cost']}**).", parse_mode="Markdown")

@bot.message_handler(commands=["all"])
def admin_give_all(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        bot.send_message(message.chat.id, "Формат: `/all СУММА`", parse_mode="Markdown")
        return
    amount = int(parts[1])
    db = load_db()
    for uid in db:
        db[uid]["balance"] += amount
    save_db(db)
    bot.send_message(message.chat.id, f"🎉 Всем ({len(db)} чел.) начислено по **{amount}** токенов!", parse_mode="Markdown")

@bot.message_handler(commands=["send"])
def admin_broadcast(message):
    if message.from_user.id != ADMIN_ID:
        return
    text = message.text.replace("/send", "", 1).strip()
    if not text:
        bot.send_message(message.chat.id, "Формат: `/send Текст вашей рассылки`", parse_mode="Markdown")
        return
    db = load_db()
    sent = 0
    blocked = 0
    for uid in db:
        try:
            bot.send_message(int(uid), text)
            sent += 1
            time.sleep(0.05)
        except Exception:
            blocked += 1
    bot.send_message(message.chat.id, f"📢 Рассылка завершена!\n✅ Доставлено: **{sent}** чел.\n🚫 Заблокировали: **{blocked}** чел.", parse_mode="Markdown")

@bot.message_handler(commands=["start"])
def cmd_start(message):
    user = get_user(message.from_user.id)
    active_games.pop(message.from_user.id, None)
    text = (
        "Привет! Я бот-казино и кликер 🎰💸\n\n"
        "🔥 **Что доступно:**\n"
        "⛏️ Многоуровневая прокачка фармилки (10, 30, 50...)\n"
        "🎁 Ежедневные подарки каждые 24 часа\n"
        "🎯 Игры «Границы x100», «Сапёр» 💣, «Кости» 🎲 и «Рулетка» 🎡\n"
        "✅ Весь прогресс сохраняется автоматически!\n\n"
        f"💵 Твой баланс: **{user['balance']}** токенов"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "🔙 В меню")
def back_to_menu(message):
    active_games.pop(message.from_user.id, None)
    user = get_user(message.from_user.id)
    bot.send_message(message.chat.id, f"🏠 Главное меню\n💵 Баланс: **{user['balance']}** токенов", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "💵 Баланс")
def check_balance(message):
    user = get_user(message.from_user.id)
    bot.send_message(message.chat.id, f"💵 Ваш баланс: **{user['balance']}** токенов\n⛏️ Доход за клик: **+{user['a']}**\n🆔 Ваш ID: `{message.from_user.id}`", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "⛏️ Фармилка")
def open_farm(message):
    user = get_user(message.from_user.id)
    bot.send_message(message.chat.id, f"⛏️ Кликай, чтобы копить баблишко!\nТекущий доход: **+{user['a']}** за клик.", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "💰 Кликать")
def do_click(message):
    user = get_user(message.from_user.id)
    user["balance"] += user["a"]
    update_user(message.from_user.id, user)
    bot.send_message(message.chat.id, f"+{user['a']} tokens (Баланс: {user['balance']})", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "⬆️ Улучшить фармилку")
def upgrade_info(message):
    user = get_user(message.from_user.id)
    next_a = 10 if user["a"] == 1 else user["a"] + 20
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("✅ Купить улучшение", "⛏️ Фармилка")
    text = f"⛏️ **Улучшение фармилки**\n💵 Ваш баланс: {user['balance']} токенов\n\nТекущий доход: +{user['a']} за клик\nПосле улучшения: +{next_a} за клик\n💰 Стоимость: **{user['cost']}** токенов"
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text == "✅ Купить улучшение")
def buy_upgrade(message):
    user = get_user(message.from_user.id)
    if user["balance"] < user["cost"]:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств! На вашем балансе: {user['balance']} токенов.", reply_markup=farm_kb())
        return
    user["balance"] -= user["cost"]
    user["a"] = 10 if user["a"] == 1 else user["a"] + 20
    user["cost"] = int(round((user["cost"] * 2.5) / 50.0) * 50)
    update_user(message.from_user.id, user)
    bot.send_message(message.chat.id, f"✅ Улучшение куплено!\nТеперь вы получаете **+{user['a']}** токенов за клик.\nСледующий уровень будет стоить: **{user['cost']}** токенов.", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "🎁 Бонус")
def daily_bonus(message):
    user = get_user(message.from_user.id)
    now = time.time()
    cooldown = 86400
    if now - user["last_bonus"] >= cooldown:
        reward = random.randint(150, 500)
        user["balance"] += reward
        user["last_bonus"] = now
        update_user(message.from_user.id, user)
        bot.send_message(message.chat.id, f"🎁 Вы забрали ежедневный подарок: **+{reward}** токенов!\n💵 Ваш баланс: **{user['balance']}** токенов.\nПриходите за следующим через 24 часа!", parse_mode="Markdown", reply_markup=main_menu_kb())
    else:
        left = int(cooldown - (now - user["last_bonus"]))
        hours = left // 3600
        mins = (left % 3600) // 60
        bot.send_message(message.chat.id, f"⏳ Вы уже забирали подарок сегодня!\nСледующий бонус будет доступен через **{hours} ч. {mins} мин.**", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "🎰 Казино")
def open_casino(message):
    user = get_user(message.from_user.id)
    active_games.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, f"🎰 Выберите игру (Баланс: **{user['balance']}** токенов):", parse_mode="Markdown", reply_markup=casino_kb())

@bot.message_handler(func=lambda m: m.text in ("🎯 Границы x100", "💣 Сапёр", "🎲 Кости", "🎡 Рулетка"))
def ask_bet(message):
    user = get_user(message.from_user.id)
    if user["balance"] <= 0:
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        kb.row("⛏️ Фармилка", "🎁 Бонус")
        bot.send_message(message.chat.id, "💸 На балансе 0! Иди покликай в фармилке или забери бонус.", reply_markup=kb)
        return
    active_games[message.from_user.id] = {"game": message.text, "step": "bet"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(str(user["balance"]), "🎰 Казино")
    bot.send_message(message.chat.id, f"Игра **{message.text}**\n💵 Ваш баланс: {user['balance']} токенов.\nВведите сумму ставки (или нажмите кнопку ва-банк):", parse_mode="Markdown", reply_markup=kb)
@bot.message_handler(func=lambda m: True)
def handle_steps(message):
    uid = message.from_user.id
    user = get_user(uid)

    if uid not in active_games:
        bot.send_message(message.chat.id, "🤔 Не понял тебя, пользуйся кнопками меню ниже:", reply_markup=main_menu_kb())
        return

    state = active_games[uid]
    game = state["game"]

    if state["step"] == "bet":
        if not message.text.isdigit():
            bot.send_message(message.chat.id, "⚠️ Введи сумму ставки цифрами!")
            return
        bet = int(message.text)
        if bet <= 0 or bet > user["balance"]:
            bot.send_message(message.chat.id, f"❌ Недостаточно средств или неверная ставка! Баланс: {user['balance']}")
            return

        user["balance"] -= bet
        update_user(uid, user)
        state["bet"] = bet

        if game == "🎯 Границы x100":
            state["step"] = "bounds_guess"
            state["secret"] = random.randint(1, 100)
            state["min"] = 1
            state["max"] = 100
            state["mult"] = 100.0
            bot.send_message(message.chat.id, "🔢 Я загадал число от **1 до 100**!\nСтартовый множитель: **x100**.\nВведи число:", parse_mode="Markdown", reply_markup=types.ReplyKeyboardRemove())
        elif game == "💣 Сапёр":
            state["step"] = "mines_pick"
            state["bomb"] = random.randint(1, 4)
            kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row("1", "2", "3", "4")
            bot.send_message(message.chat.id, "💣 Перед тобой 4 клетки, в одной спрятана бомба. Выбирай (1-4):", reply_markup=kb)
        elif game == "🎲 Кости":
            state["step"] = "dice_pick"
            kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row("1-3 (x2)", "4-6 (x2)")
            kb.row("1", "2", "3", "4", "5", "6")
            bot.send_message(message.chat.id, "🎲 Кубик брошен! Выбери диапазон (x2) или точное число (x6):", reply_markup=kb)
        elif game == "🎡 Рулетка":
            state["step"] = "roulette_pick"
            kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row("🔴 Красный (x2)", "⚫ Чёрный (x2)")
            kb.row("🧶 Мохнатый (x5)")
            bot.send_message(message.chat.id, "🎡 Выбери ставку:", reply_markup=kb)
        return

    if state["step"] == "bounds_guess":
        if not message.text.isdigit():
            bot.send_message(message.chat.id, "⚠️ Введи число от 1 до 100!")
            return
        guess = int(message.text)
        secret = state["secret"]

        if guess == secret:
            win = int(state["bet"] * state["mult"])
            user["balance"] += win
            update_user(uid, user)
            active_games.pop(uid, None)
            bot.send_message(message.chat.id, f"🔥 **ПОПАДАНИЕ!** Загаданное число: {secret}\n💰 Выигрыш: **+{win}** (x{state['mult']})\n💵 Баланс: {user['balance']}", parse_mode="Markdown", reply_markup=casino_kb())
            return

        if guess < state["min"] or guess > state["max"]:
            state["mult"] = round(state["mult"] * 0.25, 1)
            if state["mult"] < 1.0:
                active_games.pop(uid, None)
                bot.send_message(message.chat.id, f"🤦‍♂️ Ты назвал {guess}, хотя границы от {state['min']} до {state['max']}!\n💀 Штраф добил множитель ниже x1 — проигрыш! Было загадано: {secret}", reply_markup=casino_kb())
            else:
                bot.send_message(message.chat.id, f"🤦‍♂️ Куда мимо?! Границы уже от **{state['min']} до {state['max']}**!\n⚡ Жёсткий штраф! Множитель упал до: **x{state['mult']}**\nВведи нормальное число:", parse_mode="Markdown")
        else:
            if guess < secret:
                state["min"] = guess + 1
                direction = "⬆️ Число БОЛЬШЕ"
            else:
                state["max"] = guess - 1
                direction = "⬇️ Число МЕНЬШЕ"

            state["mult"] = round(state["mult"] / 2.5, 1)
            if state["mult"] < 1.0:
                active_games.pop(uid, None)
                bot.send_message(message.chat.id, f"💀 Попытки сгорели (икс упал ниже x1)! Загаданное число было: **{secret}**", parse_mode="Markdown", reply_markup=casino_kb())
            else:
                bot.send_message(message.chat.id, f"{direction}\n📏 Границы: от **{state['min']} до {state['max']}**\n📉 Новый множитель: **x{state['mult']}**\nВведи следующее число:", parse_mode="Markdown")
        return

    if state["step"] == "mines_pick":
        if message.text not in ("1", "2", "3", "4"):
            bot.send_message(message.chat.id, "Выбери кнопку 1, 2, 3 или 4!")
            return
        pick = int(message.text)
        active_games.pop(uid, None)
        if pick == state["bomb"]:
            bot.send_message(message.chat.id, f"💥 БАБАХ! Бомба была в клетке {state['bomb']}. Ставка сгорела.", reply_markup=casino_kb())
        else:
            win = int(state["bet"] * 1.3)
            user["balance"] += win
            update_user(uid, user)
            bot.send_message(message.chat.id, f"💎 Чисто! Бомба была в клетке {state['bomb']}.\nВыигрыш: **+{win}** (x1.3)", parse_mode="Markdown", reply_markup=casino_kb())
        return

    if state["step"] == "dice_pick":
        dice = random.randint(1, 6)
        pick = message.text
        win = 0
        if pick == "1-3 (x2)" and dice <= 3:
            win = state["bet"] * 2
        elif pick == "4-6 (x2)" and dice >= 4:
            win = state["bet"] * 2
        elif pick in ("1", "2", "3", "4", "5", "6") and int(pick) == dice:
            win = state["bet"] * 6
        elif pick not in ("1-3 (x2)", "4-6 (x2)", "1", "2", "3", "4", "5", "6"):
            bot.send_message(message.chat.id, "Нажми на одну из кнопок выбора!")
            return

        active_games.pop(uid, None)
        if win > 0:
            user["balance"] += win
            update_user(uid, user)
            bot.send_message(message.chat.id, f"🎲 Выпало **{dice}**! Выигрыш: **+{win}** токенов!", parse_mode="Markdown", reply_markup=casino_kb())
        else:
            bot.send_message(message.chat.id, f"🎲 Выпало **{dice}**. Ставка не зашла!", parse_mode="Markdown", reply_markup=casino_kb())
        return

    if state["step"] == "roulette_pick":
        if message.text not in ("🔴 Красный (x2)", "⚫ Чёрный (x2)", "🧶 Мохнатый (x5)"):
            bot.send_message(message.chat.id, "Выбери ставку кнопкой!")
            return
        roll = random.randint(1, 11)
        if roll <= 5:
            res = "🔴 Красный (x2)"
            mult = 2
        elif roll <= 10:
            res = "⚫ Чёрный (x2)"
            mult = 2
        else:
            res = "🧶 Мохнатый (x5)"
            mult = 5

        active_games.pop(uid, None)
        if message.text == res:
            win = state["bet"] * mult
            user["balance"] += win
            update_user(uid, user)
            bot.send_message(message.chat.id, f"🎡 Выпал {res}!\nВыигрыш: **+{win}** токенов!", parse_mode="Markdown", reply_markup=casino_kb())
        else:
            bot.send_message(message.chat.id, f"🎡 Выпал {res}. Не повезло!", reply_markup=casino_kb())

print("Бот запущен...")
bot.infinity_polling(skip_pending=True)
