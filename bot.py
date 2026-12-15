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

TOKEN = os.environ.get("TOKEN")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
ADMIN_ID = 6962796379
SUPABASE_URL = "https://usfmwxlewlanosvtosrp.supabase.co"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
bot = telebot.TeleBot(TOKEN, num_threads=16)
active_games = {}
active_trades = {}
active_duels = {}

STATUSES = {
    "🥉 Бронза — 500": {"name": "🥉 Бронза", "price": 500},
    "🥈 Серебро — 1500": {"name": "🥈 Серебро", "price": 1500},
    "🥇 Золото — 5000": {"name": "🥇 Золото", "price": 5000},
    "💎 Мажор — 15000": {"name": "💎 Мажор", "price": 15000},
    "👑 Король Казино — 50000": {"name": "👑 Король Казино", "price": 50000},
    "💠 Миллиардер — 100000000": {"name": "💠 Миллиардер", "price": 100000000},
    "🌌 Властелин Вселенной — 1000000000": {"name": "🌌 Властелин Вселенной", "price": 1000000000},
    "♾️ Абсолют Казино — 25000000000": {"name": "♾️ Абсолют Казино", "price": 25000000000},
}

CASES = {
    "📦 Обычный кейс — 400": {"name": "📦 Обычный кейс", "price": 400, "rewards": [
        {"label": "150 токенов", "type": "coins", "value": 150, "weight": 58},
        {"label": "650 токенов", "type": "coins", "value": 650, "weight": 33},
        {"label": "⛏️ Буст клика (+1 навсегда)", "type": "click", "value": 1, "weight": 5},
        {"label": "Редкий статус 🎲 Игрок Удачи", "type": "status", "value": "🎲 Игрок Удачи", "weight": 2.5},
        {"label": "Эксклюзивный статус 🍀 Везунчик", "type": "status", "value": "🍀 Везунчик", "weight": 1.5},
    ]},
    "💼 Бизнес-кейс — 3000": {"name": "💼 Бизнес-кейс", "price": 3000, "rewards": [
        {"label": "1 200 токенов", "type": "coins", "value": 1200, "weight": 57},
        {"label": "5 200 токенов", "type": "coins", "value": 5200, "weight": 33},
        {"label": "⛏️ Буст клика (+3 навсегда)", "type": "click", "value": 3, "weight": 5},
        {"label": "Редкий статус 💼 Магнат", "type": "status", "value": "💼 Магнат", "weight": 3},
        {"label": "Эксклюзивный статус 🎩 Акула бизнеса", "type": "status", "value": "🎩 Акула бизнеса", "weight": 2},
    ]},
    "🔥 Мифический кейс — 20000": {"name": "🔥 Мифический кейс", "price": 20000, "rewards": [
        {"label": "8 000 токенов", "type": "coins", "value": 8000, "weight": 59},
        {"label": "36 000 токенов", "type": "coins", "value": 36000, "weight": 33},
        {"label": "⛏️ Буст клика (+10 навсегда)", "type": "click", "value": 10, "weight": 5},
        {"label": "Мифический статус 🔥 Феникс", "type": "status", "value": "🔥 Феникс", "weight": 2},
        {"label": "Легендарный статус 🐉 Повелитель Азарта", "type": "status", "value": "🐉 Повелитель Азарта", "weight": 1},
    ]},
}
CASES.update({
    "👑 Императорский кейс — 75000": {"name": "👑 Императорский кейс", "price": 75000, "rewards": [
        {"label": "30 000 токенов", "type": "coins", "value": 30000, "weight": 60},
        {"label": "135 000 токенов", "type": "coins", "value": 135000, "weight": 33},
        {"label": "⛏️ Буст клика (+30 навсегда)", "type": "click", "value": 30, "weight": 5},
        {"label": "Царский статус ⚔️ Владыка Трона", "type": "status", "value": "⚔️ Владыка Трона", "weight": 1.3},
        {"label": "Божественный статус 👑 Император Азарта", "type": "status", "value": "👑 Император Азарта", "weight": 0.7},
    ]},
    "🪐 Космический кейс — 250000": {"name": "🪐 Космический кейс", "price": 250000, "rewards": [
        {"label": "100 000 токенов", "type": "coins", "value": 100000, "weight": 60.8},
        {"label": "450 000 токенов", "type": "coins", "value": 450000, "weight": 33},
        {"label": "⛏️ Буст клика (+80 навсегда)", "type": "click", "value": 80, "weight": 5},
        {"label": "Звёздный статус ☄️ Космический Скиталец", "type": "status", "value": "☄️ Космический Скиталец", "weight": 0.8},
        {"label": "Внеземной статус 🛸 Властелин Галактики", "type": "status", "value": "🛸 Властелин Галактики", "weight": 0.4},
    ]},
    "💎 Бриллиантовый кейс — 50000000": {"name": "💎 Бриллиантовый кейс", "price": 50000000, "rewards": [
        {"label": "20 000 000 токенов", "type": "coins", "value": 20000000, "weight": 60},
        {"label": "90 000 000 токенов", "type": "coins", "value": 90000000, "weight": 33},
        {"label": "⛏️ Буст клика (+5 000 навсегда)", "type": "click", "value": 5000, "weight": 5},
        {"label": "Элитный статус 💎 Бриллиантовый Барон", "type": "status", "value": "💎 Бриллиантовый Барон", "weight": 1.4},
        {"label": "Ультра-статус 👑 Повелитель Триллионов", "type": "status", "value": "👑 Повелитель Триллионов", "weight": 0.6},
    ]},
    "🔱 Олимпийский кейс — 1000000000": {"name": "🔱 Олимпийский кейс", "price": 1000000000, "rewards": [
        {"label": "400 000 000 токенов", "type": "coins", "value": 400000000, "weight": 60.5},
        {"label": "1 800 000 000 токенов", "type": "coins", "value": 1800000000, "weight": 33},
        {"label": "⛏️ Буст клика (+50 000 навсегда)", "type": "click", "value": 50000, "weight": 5},
        {"label": "Божественный статус ⚡ Зевс Азарта", "type": "status", "value": "⚡ Зевс Азарта", "weight": 1.1},
        {"label": "Мифический статус 🔱 Бог Олимпа", "type": "status", "value": "🔱 Бог Олимпа", "weight": 0.4},
    ]},
})

EVENT_CASES = {
    "🌌 Ивент-кейс Матрицы — 500": {"name": "🌌 Ивент-кейс Матрицы", "price": 500, "rewards": [
        {"label": "250 токенов", "type": "coins", "value": 250, "weight": 5300},
        {"label": "850 токенов", "type": "coins", "value": 850, "weight": 4300},
        {"label": "⛏️ Буст клика (+1 навсегда)", "type": "click", "value": 1, "weight": 200},
        {"label": "Ивент-статус 👾 Сбой Системы (1.8%)", "type": "status", "value": "👾 Сбой Системы", "weight": 179},
        {"label": "Редкий ивент-статус 📟 Архитектор Кода (0.2%)", "type": "status", "value": "📟 Архитектор Кода", "weight": 20},
        {"label": "Глитч-статус 🌌 Ошибка Матрицы (0.01%)", "type": "status", "value": "🌌 Ошибка Матрицы", "weight": 1},
    ]},
}

BUSINESSES = [
    {"id": "cafe", "name": "☕ Кофейня у Казино", "base_price": 10_000_000, "base_inc": 1_500_000},
    {"id": "cars", "name": "🏎️ Автосалон Люкс", "base_price": 100_000_000, "base_inc": 18_000_000},
    {"id": "bank", "name": "🏦 Подпольный Банк", "base_price": 1_000_000_000, "base_inc": 200_000_000},
    {"id": "mars", "name": "🛰️ Космопорт Марс", "base_price": 25_000_000_000, "base_inc": 6_000_000_000},
]
ACHIEVEMENTS = [
    {"id": "clk_50", "name": "👆 Разминка пальцев", "desc": "Сделать 50 кликов", "stat": "clicks", "goal": 50, "rtype": "coins", "rval": 2500, "rlabel": "2 500 💰"},
    {"id": "clk_250", "name": "⛏️ Уверенный шахтёр", "desc": "Сделать 250 кликов", "stat": "clicks", "goal": 250, "rtype": "click", "rval": 10, "rlabel": "+10 к клику"},
    {"id": "clk_1000", "name": "⚒️ Работяга-стахановец", "desc": "Сделать 1 000 кликов", "stat": "clicks", "goal": 1000, "rtype": "click", "rval": 35, "rlabel": "+35 к клику"},
    {"id": "clk_5000", "name": "🦾 Киборг-кликер", "desc": "Сделать 5 000 кликов", "stat": "clicks", "goal": 5000, "rtype": "status", "rval": "🦾 Киборг-кликер", "rlabel": "Статус 🦾 Киборг-кликер"},
    {"id": "clk_15000", "name": "⚡ Громовержец кликов", "desc": "Сделать 15 000 кликов", "stat": "clicks", "goal": 15000, "rtype": "click", "rval": 500, "rlabel": "+500 к клику"},
    {"id": "clk_50000", "name": "🌋 Титан Фармилки", "desc": "Сделать 50 000 кликов", "stat": "clicks", "goal": 50000, "rtype": "status", "rval": "🌋 Титан Фармилки", "rlabel": "Статус 🌋 Титан Фармилки"},

    {"id": "cs_5", "name": "📦 Любопытный новичок", "desc": "Открыть 5 кейсов", "stat": "cases", "goal": 5, "rtype": "case", "rval": "📦 Обычный кейс", "rlabel": "📦 Обычный кейс"},
    {"id": "cs_25", "name": "🎁 Открыватель коробок", "desc": "Открыть 25 кейсов", "stat": "cases", "goal": 25, "rtype": "case", "rval": "💼 Бизнес-кейс", "rlabel": "💼 Бизнес-кейс"},
    {"id": "cs_100", "name": "🔥 Охотник за лутом", "desc": "Открыть 100 кейсов", "stat": "cases", "goal": 100, "rtype": "case", "rval": "🔥 Мифический кейс", "rlabel": "🔥 Мифический кейс"},
    {"id": "cs_500", "name": "👑 Кейс-магнат", "desc": "Открыть 500 кейсов", "stat": "cases", "goal": 500, "rtype": "case", "rval": "👑 Императорский кейс", "rlabel": "👑 Императорский кейс"},
    {"id": "cs_2500", "name": "🪐 Покоритель сундуков", "desc": "Открыть 2 500 кейсов", "stat": "cases", "goal": 2500, "rtype": "case", "rval": "🪐 Космический кейс", "rlabel": "🪐 Космический кейс"},
    {"id": "cs_10000", "name": "🛸 Хранитель Сундуков", "desc": "Открыть 10 000 кейсов", "stat": "cases", "goal": 10000, "rtype": "status", "rval": "🛸 Хранитель Сундуков", "rlabel": "Статус 🛸 Хранитель Сундуков"},

    {"id": "cas_5", "name": "🎲 Новичок за столом", "desc": "Выиграть 5 раз в казино", "stat": "casino_wins", "goal": 5, "rtype": "coins", "rval": 10000, "rlabel": "10 000 💰"},
    {"id": "cas_25", "name": "🎰 Завсегдатай казино", "desc": "Выиграть 25 раз в казино", "stat": "casino_wins", "goal": 25, "rtype": "coins", "rval": 75000, "rlabel": "75 000 💰"},
    {"id": "cas_100", "name": "🍀 Сын Фортуны", "desc": "Выиграть 100 раз в казино", "stat": "casino_wins", "goal": 100, "rtype": "case", "rval": "🪐 Космический кейс", "rlabel": "🪐 Космический кейс"},
    {"id": "cas_300", "name": "🃏 Легенда Вегаса", "desc": "Выиграть 300 раз в казино", "stat": "casino_wins", "goal": 300, "rtype": "status", "rval": "🃏 Легенда Вегаса", "rlabel": "Статус 🃏 Легенда Вегаса"},
    {"id": "duel_1", "name": "⚔️ Первая кровь", "desc": "Победить в 1 PvP-дуэли", "stat": "duel_wins", "goal": 1, "rtype": "coins", "rval": 15000, "rlabel": "15 000 💰"},
    {"id": "duel_10", "name": "🗡️ Гладиатор арены", "desc": "Победить в 10 PvP-дуэлях", "stat": "duel_wins", "goal": 10, "rtype": "case", "rval": "👑 Императорский кейс", "rlabel": "👑 Императорский кейс"},
    {"id": "duel_30", "name": "🛡️ Мастер клинка", "desc": "Победить в 30 PvP-дуэлях", "stat": "duel_wins", "goal": 30, "rtype": "case", "rval": "🪐 Космический кейс", "rlabel": "🪐 Космический кейс"},
    {"id": "duel_100", "name": "🩸 Непобедимый дуэлянт", "desc": "Победить в 100 PvP-дуэлях", "stat": "duel_wins", "goal": 100, "rtype": "status", "rval": "🩸 Непобедимый Дуэлянт", "rlabel": "Статус 🩸 Непобедимый Дуэлянт"},

    {"id": "bal_100k", "name": "💰 Первые сбережения", "desc": "Накопить 100 000 💰", "stat": "max_bal", "goal": 100_000, "rtype": "click", "rval": 15, "rlabel": "+15 к клику"},
    {"id": "bal_1m", "name": "💵 Первый миллион", "desc": "Накопить 1 000 000 💰", "stat": "max_bal", "goal": 1_000_000, "rtype": "click", "rval": 60, "rlabel": "+60 к клику"},
    {"id": "bal_100m", "name": "💎 Мультимиллионер", "desc": "Накопить 100 000 000 💰", "stat": "max_bal", "goal": 100_000_000, "rtype": "case", "rval": "💎 Бриллиантовый кейс", "rlabel": "💎 Бриллиантовый кейс"},
    {"id": "bal_10b", "name": "🏦 Олигарх сервера", "desc": "Накопить 10 000 000 000 💰", "stat": "max_bal", "goal": 10_000_000_000, "rtype": "status", "rval": "🏦 Олигарх Сервера", "rlabel": "Статус 🏦 Олигарх Сервера"},

    {"id": "biz_1", "name": "☕ Стартапер", "desc": "Купить первый бизнес", "stat": "biz_total", "goal": 1, "rtype": "coins", "rval": 5_000_000, "rlabel": "5 000 000 💰"},
    {"id": "biz_10", "name": "🏢 Монополист", "desc": "Достичь 10 уровней бизнесов", "stat": "biz_total", "goal": 10, "rtype": "case", "rval": "💎 Бриллиантовый кейс", "rlabel": "💎 Бриллиантовый кейс"},
    {"id": "biz_25", "name": "🏙️ Император корпораций", "desc": "Достичь 25 уровней бизнесов", "stat": "biz_total", "goal": 25, "rtype": "case", "rval": "🔱 Олимпийский кейс", "rlabel": "🔱 Олимпийский кейс"},

    {"id": "pr_1", "name": "♻️ Новая жизнь", "desc": "Получить 1-й Престиж", "stat": "prestige", "goal": 1, "rtype": "case", "rval": "💎 Бриллиантовый кейс", "rlabel": "💎 Бриллиантовый кейс"},
    {"id": "pr_3", "name": "🌟 Мастер перерождений", "desc": "Получить 3-й Престиж", "stat": "prestige", "goal": 3, "rtype": "status", "rval": "🌟 Феникс Престижа", "rlabel": "Статус 🌟 Феникс Престижа"},

    {"id": "bank_1", "name": "🏛️ Рантье", "desc": "Забрать прибыль с вклада в банке", "stat": "bank_claims", "goal": 1, "rtype": "coins", "rval": 100000, "rlabel": "100 000 💰"},
    {"id": "tr_1", "name": "🤝 Торговец", "desc": "Завершить 1 трейд с игроком", "stat": "trades", "goal": 1, "rtype": "coins", "rval": 25000, "rlabel": "25 000 💰"},
    {"id": "st_8", "name": "👑 Коллекционер титулов", "desc": "Собрать 8 разных статусов", "stat": "statuses", "goal": 8, "rtype": "status", "rval": "👑 Коллекционер Титулов", "rlabel": "Статус 👑 Коллекционер Титулов"},
]
def load_event_ts():
    try:
        res = supabase.table("promos").select("reward").eq("code", "__EVENT_END__").execute()
        if res.data:
            return int(res.data[0]["reward"])
    except Exception:
        pass
    return 0

event_end_ts = load_event_ts()

def is_event_active():
    return time.time() < event_end_ts

def get_active_cases():
    d = dict(CASES)
    if is_event_active():
        d.update(EVENT_CASES)
    return d

def event_time_left():
    rem = int(event_end_ts - time.time())
    if rem <= 0:
        return ""
    days = rem // 86400
    hours = (rem % 86400) // 3600
    mins = (rem % 3600) // 60
    return f"{days}д {hours}ч {mins}м"

def fmt_num(n):
    return f"{int(n):,}".replace(",", " ")

def fmt_btn(label):
    if " — " in label:
        name, num = label.rsplit(" — ", 1)
        if num.isdigit():
            return f"{name} — {fmt_num(int(num))}"
    return label

def cases_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for k in get_active_cases().keys():
        kb.row(fmt_btn(k))
    kb.row("🔙 В меню")
    return kb

user_cache = {}
db_lock = threading.RLock()
top_cache = {"time": 0, "text": ""}

def get_stats(u):
    s = u.get("owned_cases", {}).get("__stats__")
    if not isinstance(s, dict):
        s = {}
        u["owned_cases"]["__stats__"] = s
    return s

def add_stat(u, key, val=1):
    s = get_stats(u)
    s[key] = int(s.get(key, 0)) + int(val)

def get_ach_claimed(u):
    c = u.get("owned_cases", {}).get("__ach_claimed__")
    if not isinstance(c, list):
        c = []
        u["owned_cases"]["__ach_claimed__"] = c
    return c

def get_stat_val(u, stat_key):
    if stat_key == "max_bal":
        return max(int(u["balance"]), int(get_stats(u).get("max_bal", 0)))
    if stat_key == "biz_total":
        return sum(int(v) for v in get_biz_levels(u).values())
    if stat_key == "prestige":
        return get_prestige(u)
    if stat_key == "statuses":
        return len(u.get("owned_statuses", []))
    return int(get_stats(u).get(stat_key, 0))

def check_and_notify_ach(uid, u):
    s = get_stats(u)
    if u["balance"] > int(s.get("max_bal", 0)):
        s["max_bal"] = int(u["balance"])
    claimed = get_ach_claimed(u)
    notified = u["owned_cases"].get("__ach_notif__")
    if not isinstance(notified, list):
        notified = []
        u["owned_cases"]["__ach_notif__"] = notified
    newly = []
    for a in ACHIEVEMENTS:
        if a["id"] not in claimed and a["id"] not in notified:
            if get_stat_val(u, a["stat"]) >= a["goal"]:
                notified.append(a["id"])
                newly.append(a["name"])
    if newly:
        try:
            bot.send_message(int(uid), f"🏅 **Достижение выполнено!**\n• " + "\n• ".join(newly) + "\n\nЗаберите награду в разделе **🏅 Достижения**!", parse_mode="Markdown")
        except Exception:
            pass
def get_prestige(u):
    return int(u.get("owned_cases", {}).get("__prestige__", 0))

def set_prestige(u, val):
    u["owned_cases"]["__prestige__"] = int(val)

def get_prestige_cost(p_lvl):
    return 100_000_000 * (5 ** p_lvl)

def get_click_power(u):
    p_lvl = get_prestige(u)
    return int(u["a"] * (1.0 + p_lvl * 0.5))

def get_biz_levels(u):
    b = u.get("owned_cases", {}).get("__biz__")
    if not isinstance(b, dict):
        b = {}
        u["owned_cases"]["__biz__"] = b
    return b

def calc_biz_hourly(u):
    lvls = get_biz_levels(u)
    tot = 0
    for b in BUSINESSES:
        lvl = lvls.get(b["id"], 0)
        if lvl > 0:
            tot += b["base_inc"] * lvl
    return tot

def get_biz_pending(u):
    hourly = calc_biz_hourly(u)
    if hourly <= 0:
        return 0, 0
    ts = u.get("owned_cases", {}).get("__biz_ts__", 0)
    if not ts:
        u["owned_cases"]["__biz_ts__"] = int(time.time())
        return 0, 0
    elapsed = min(86400, max(0, time.time() - ts))
    earned = int((hourly / 3600.0) * elapsed)
    return earned, int(elapsed)

def get_bank_dep(u):
    d = u.get("owned_cases", {}).get("__bank__")
    return d if isinstance(d, dict) and d.get("amount", 0) > 0 else None

def get_user(user_id_or_obj):
    if hasattr(user_id_or_obj, "id"):
        uid = str(user_id_or_obj.id)
        uname = user_id_or_obj.username.lower() if user_id_or_obj.username else ""
    else:
        uid = str(user_id_or_obj)
        uname = None

    with db_lock:
        if uid in user_cache:
            u = user_cache[uid]
        else:
            res = supabase.table("users").select("*").eq("user_id", uid).execute()
            if not res.data:
                new_user = {
                    "user_id": uid, "balance": 100, "a": 1, "cost": 150,
                    "last_bonus": 0, "status": "👶 Новичок",
                    "owned_statuses": ["👶 Новичок"], "owned_cases": {},
                    "username": uname or ""
                }
                supabase.table("users").insert(new_user).execute()
                user_cache[uid] = new_user
                return new_user
            u = res.data[0]
            user_cache[uid] = u

        if uname is not None and u.get("username") != uname:
            u["username"] = uname
            update_user(uid, u)
        if not u.get("owned_statuses"):
            u["owned_statuses"] = ["👶 Новичок"]
        if u["status"] not in u["owned_statuses"]:
            u["owned_statuses"].append(u["status"])
        if not isinstance(u.get("owned_cases"), dict):
            u["owned_cases"] = {}
        return u

def update_user(user_id, u):
    uid = str(user_id)
    with db_lock:
        check_and_notify_ach(uid, u)
        user_cache[uid] = u
        data = {
            "balance": u["balance"],
            "a": u["a"],
            "cost": u["cost"],
            "last_bonus": u["last_bonus"],
            "status": u["status"],
            "owned_statuses": u.get("owned_statuses", ["👶 Новичок"]),
            "owned_cases": u.get("owned_cases", {}),
            "username": u.get("username", "")
        }
    threading.Thread(target=lambda d=data, i=uid: supabase.table("users").update(d).eq("user_id", i).execute(), daemon=True).start()
def find_target_id(query):
    q = query.strip().lstrip("@").lower()
    if not q:
        return None
    if q.isdigit():
        if q in user_cache:
            return q
        res = supabase.table("users").select("user_id").eq("user_id", q).execute()
        return str(res.data[0]["user_id"]) if res.data else None
    with db_lock:
        for uid, u in user_cache.items():
            if u.get("username") == q:
                return uid
    res = supabase.table("users").select("user_id").eq("username", q).execute()
    return str(res.data[0]["user_id"]) if res.data else None

def user_tag(uid):
    u = get_user(uid)
    uname = u.get("username", "")
    return f"@{uname.replace('_', '\\_')}" if uname else "Игрок без @username"

def main_menu_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("⛏️ Фармилка", "🎰 Казино")
    kb.row("⚔️ Дуэли", "🏅 Достижения")
    kb.row("👑 Магазин", "📦 Кейсы")
    kb.row("🏢 Бизнесы", "🏦 Банк")
    kb.row("♻️ Престиж", "🤝 Трейд")
    kb.row("🏆 Топ", "🎁 Бонус")
    kb.row("🎟️ Промокод", "💵 Баланс")
    return kb

def shop_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for k in STATUSES:
        kb.row(fmt_btn(k))
    kb.row("🔙 В меню")
    return kb

def farm_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("💰 Кликать")
    kb.row("⬆️ Улучшить фармилку", "🔙 В меню")
    return kb

def casino_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🎯 Границы x25", "💣 Сапёр")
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
    bot.send_message(m.chat.id, f"✅ Игроку `{p[1]}` начислено **{fmt_num(p[2])}**. Баланс: **{fmt_num(u['balance'])}**", parse_mode="Markdown")

@bot.message_handler(commands=["setclick"])
def admin_setclick(m):
    if m.from_user.id != ADMIN_ID: return
    p = m.text.split()
    if len(p) != 4 or not p[2].isdigit() or not p[3].isdigit(): return bot.send_message(m.chat.id, "Формат: `/setclick ID СИЛА ЦЕНА`", parse_mode="Markdown")
    u = get_user(p[1]); u["a"], u["cost"] = int(p[2]), int(p[3]); update_user(p[1], u)
    bot.send_message(m.chat.id, f"✅ Игроку `{p[1]}` установлен клик **+{fmt_num(u['a'])}** (цена: **{fmt_num(u['cost'])}**).", parse_mode="Markdown")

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
    bot.send_message(m.chat.id, f"🎉 Всем ({len(res.data)} чел.) начислено по **{fmt_num(amt)}** токенов!", parse_mode="Markdown")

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

def ach_menu_data(u, page=0):
    claimed = get_ach_claimed(u)
    per_page = 8
    total_pages = (len(ACHIEVEMENTS) + per_page - 1) // per_page
    page = max(0, min(page, total_pages - 1))
    start = page * per_page
    chunk = ACHIEVEMENTS[start:start + per_page]

    ready_cnt = sum(1 for a in ACHIEVEMENTS if a["id"] not in claimed and get_stat_val(u, a["stat"]) >= a["goal"])
    lines = [
        f"🏅 **Достижения ({len(claimed)} / {len(ACHIEVEMENTS)})** | Стр. {page + 1}/{total_pages}\n",
        f"🎁 Доступно к получению: **{ready_cnt}**\n"
    ]
    kb = types.InlineKeyboardMarkup()
    if ready_cnt > 0:
        kb.add(types.InlineKeyboardButton(f"🎉 Забрать все доступные ({ready_cnt})", callback_data=f"ach_all_{page}"))

    for a in chunk:
        cur = get_stat_val(u, a["stat"])
        goal = a["goal"]
        if a["id"] in claimed:
            mark = "✅"
        elif cur >= goal:
            mark = "🎁"
            kb.add(types.InlineKeyboardButton(f"🎁 Забрать: {a['name']} ({a['rlabel']})", callback_data=f"ach_get_{a['id']}_{page}"))
        else:
            mark = "🔒"
        lines.append(f"{mark} **{a['name']}** — {a['desc']} (`{fmt_num(min(cur, goal))}/{fmt_num(goal)}`) → _{a['rlabel']}_")

    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton("⬅️ Назад", callback_data=f"ach_pg_{page - 1}"))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton("Вперёд ➡️", callback_data=f"ach_pg_{page + 1}"))
    if nav:
        kb.row(*nav)
    return "\n".join(lines), kb

def grant_ach_reward(u, a):
    if a["rtype"] == "coins":
        u["balance"] += a["rval"]
    elif a["rtype"] == "click":
        u["a"] += a["rval"]
    elif a["rtype"] == "case":
        cname = a["rval"]
        u["owned_cases"][cname] = u["owned_cases"].get(cname, 0) + 1
    elif a["rtype"] == "status":
        st_name = a["rval"]
        if st_name not in u["owned_statuses"]:
            u["owned_statuses"].append(st_name)
        u["status"] = st_name

@bot.message_handler(func=lambda m: m.text == "🏅 Достижения")
def open_ach(m):
    u = get_user(m.from_user)
    txt, kb = ach_menu_data(u, 0)
    bot.send_message(m.chat.id, txt, parse_mode="Markdown", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("ach_"))
def handle_ach_cb(c):
    with db_lock:
        u = get_user(c.from_user)
        claimed = get_ach_claimed(u)
        parts = c.data.split("_")
        if parts[1] == "pg":
            page = int(parts[2])
            bot.answer_callback_query(c.id)
        elif parts[1] == "get":
            aid, page = parts[2], int(parts[3])
            a = next((x for x in ACHIEVEMENTS if x["id"] == aid), None)
            if not a or aid in claimed or get_stat_val(u, a["stat"]) < a["goal"]:
                return bot.answer_callback_query(c.id, "❌ Награда недоступна!", show_alert=True)
            claimed.append(aid)
            grant_ach_reward(u, a)
            update_user(c.from_user.id, u)
            bot.answer_callback_query(c.id, f"🎉 Получено: {a['rlabel']}!")
        elif parts[1] == "all":
            page = int(parts[2])
            got = 0
            for a in ACHIEVEMENTS:
                if a["id"] not in claimed and get_stat_val(u, a["stat"]) >= a["goal"]:
                    claimed.append(a["id"])
                    grant_ach_reward(u, a)
                    got += 1
            if got == 0:
                return bot.answer_callback_query(c.id, "❌ Нет доступных наград!", show_alert=True)
            update_user(c.from_user.id, u)
            bot.answer_callback_query(c.id, f"🎉 Собрано наград: {got}!")
        txt, kb = ach_menu_data(u, page)
        try:
            bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)
        except Exception:
            pass
def bank_menu_data(u):
    dep = get_bank_dep(u)
    kb = types.InlineKeyboardMarkup()
    if not dep:
        txt = (
            f"🏦 **Центральный Банк Казино**\n\n"
            f"💵 Ваш баланс: **{fmt_num(u['balance'])}** 💰\n"
            f"📌 Активный вклад: **нет**\n\n"
            f"**Доступные тарифы:**\n"
            f"• ⏳ **12 часов** → ставка **+15%**\n"
            f"• 💎 **24 часа** → ставка **+35%**\n\n"
            f"Выберите срок вклада:"
        )
        kb.row(
            types.InlineKeyboardButton("⏳ Вклад на 12 ч. (+15%)", callback_data="bnk_new_12"),
            types.InlineKeyboardButton("💎 Вклад на 24 ч. (+35%)", callback_data="bnk_new_24")
        )
        return txt, kb

    amt = int(dep["amount"])
    rate = float(dep["rate"])
    end_ts = int(dep["end_ts"])
    payout = int(amt * (1.0 + rate))
    rem = end_ts - int(time.time())
    if rem <= 0:
        txt = (
            f"🏦 **Центральный Банк Казино**\n\n"
            f"✅ **Ваш вклад созрел!**\n"
            f"• Тело вклада: **{fmt_num(amt)}** 💰\n"
            f"• Итоговая выплата (+{int(rate * 100)}%): **{fmt_num(payout)}** 💰"
        )
        kb.add(types.InlineKeyboardButton(f"💰 Забрать выплату ({fmt_num(payout)} 💰)", callback_data="bnk_claim"))
    else:
        hrs = rem // 3600
        mins = (rem % 3600) // 60
        txt = (
            f"🏦 **Центральный Банк Казино**\n\n"
            f"⏳ **Активный депозит:** **{fmt_num(amt)}** 💰 (+{int(rate * 100)}%)\n"
            f"💎 Ожидаемая выплата: **{fmt_num(payout)}** 💰\n"
            f"🕒 Осталось ждать: **{hrs} ч. {mins} мин.**"
        )
        kb.add(types.InlineKeyboardButton("🔄 Обновить таймер", callback_data="bnk_refresh"))
    return txt, kb

@bot.message_handler(func=lambda m: m.text == "🏦 Банк")
def open_bank(m):
    u = get_user(m.from_user)
    txt, kb = bank_menu_data(u)
    bot.send_message(m.chat.id, txt, parse_mode="Markdown", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("bnk_"))
def handle_bank_cb(c):
    with db_lock:
        u = get_user(c.from_user)
        if c.data == "bnk_refresh":
            bot.answer_callback_query(c.id, "Обновлено")
        elif c.data.startswith("bnk_new_"):
            if get_bank_dep(u):
                return bot.answer_callback_query(c.id, "⚠️ У вас уже открыт вклад!", show_alert=True)
            hrs = int(c.data.split("_")[2])
            rate = 0.15 if hrs == 12 else 0.35
            active_games[c.from_user.id] = {"game": "bank", "step": "bank_amount", "hours": hrs, "rate": rate, "msg_id": c.message.message_id}
            bot.answer_callback_query(c.id)
            return bot.send_message(c.message.chat.id, f"🏦 Введите сумму вклада на **{hrs} ч.** (+{int(rate * 100)}%) (Баланс: **{fmt_num(u['balance'])}** 💰):", parse_mode="Markdown")
        elif c.data == "bnk_claim":
            dep = get_bank_dep(u)
            if not dep or time.time() < dep["end_ts"]:
                return bot.answer_callback_query(c.id, "⏳ Срок вклада ещё не вышел!", show_alert=True)
            payout = int(dep["amount"] * (1.0 + dep["rate"]))
            u["balance"] += payout
            u["owned_cases"].pop("__bank__", None)
            add_stat(u, "bank_claims", 1)
            update_user(c.from_user.id, u)
            bot.answer_callback_query(c.id, f"💰 Получено +{fmt_num(payout)}!")
        txt, kb = bank_menu_data(u)
        try:
            bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)
        except Exception:
            pass

def biz_menu_data(u):
    lvls = get_biz_levels(u)
    hourly = calc_biz_hourly(u)
    pending, elapsed = get_biz_pending(u)
    lines = [
        f"🏢 **Империя бизнесов и монополий**\n",
        f"💵 Баланс: **{fmt_num(u['balance'])}** 💰",
        f"📈 Пассивный доход: **{fmt_num(hourly)}** 💰 / час",
        f"🏦 В сейфе сейчас: **{fmt_num(pending)}** 💰 (копится до 24 ч.)\n"
    ]
    kb = types.InlineKeyboardMarkup()
    if pending > 0:
        kb.add(types.InlineKeyboardButton(f"💰 Забрать из сейфа (+{fmt_num(pending)})", callback_data="biz_collect"))
    for i, b in enumerate(BUSINESSES):
        lvl = lvls.get(b["id"], 0)
        price = int(b["base_price"] * (2.2 ** lvl))
        lines.append(f"• **{b['name']}** [Ур. {lvl}] — +{fmt_num(b['base_inc'])}/ч (Апгрейд: **{fmt_num(price)}** 💰)")
        kb.add(types.InlineKeyboardButton(f"⬆️ {b['name']} (Ур.{lvl + 1} — {fmt_num(price)} 💰)", callback_data=f"biz_buy_{i}"))
    return "\n".join(lines), kb

@bot.message_handler(func=lambda m: m.text == "🏢 Бизнесы")
def open_biz(m):
    u = get_user(m.from_user)
    txt, kb = biz_menu_data(u)
    bot.send_message(m.chat.id, txt, parse_mode="Markdown", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "biz_collect" or c.data.startswith("biz_buy_"))
def handle_biz_cb(c):
    with db_lock:
        u = get_user(c.from_user)
        pending, _ = get_biz_pending(u)
        if c.data == "biz_collect":
            if pending <= 0:
                return bot.answer_callback_query(c.id, "⏳ В сейфе пока пусто!", show_alert=True)
            u["balance"] += pending
            u["owned_cases"]["__biz_ts__"] = int(time.time())
            update_user(c.from_user.id, u)
            bot.answer_callback_query(c.id, f"💰 Собрано +{fmt_num(pending)}!")
        elif c.data.startswith("biz_buy_"):
            idx = int(c.data.split("_")[2])
            if 0 <= idx < len(BUSINESSES):
                b = BUSINESSES[idx]
                lvls = get_biz_levels(u)
                lvl = lvls.get(b["id"], 0)
                price = int(b["base_price"] * (2.2 ** lvl))
                if u["balance"] < price:
                    return bot.answer_callback_query(c.id, f"❌ Нужно {fmt_num(price)} 💰!", show_alert=True)
                if pending > 0:
                    u["balance"] += pending
                u["balance"] -= price
                lvls[b["id"]] = lvl + 1
                u["owned_cases"]["__biz_ts__"] = int(time.time())
                update_user(c.from_user.id, u)
                bot.answer_callback_query(c.id, f"✅ {b['name']} улучшен до Ур.{lvl + 1}!")
        txt, kb = biz_menu_data(u)
        try:
            bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)
        except Exception:
            pass

def prestige_menu_data(u):
    p_lvl = get_prestige(u)
    cost = get_prestige_cost(p_lvl)
    cur_bonus = p_lvl * 50
    next_bonus = (p_lvl + 1) * 50
    txt = (
        f"♻️ **Система Престижа (Перерождения)**\n\n"
        f"⭐ Текущий уровень: **Престиж {p_lvl}** (+{cur_bonus}% к доходу с клика)\n"
        f"🚀 Следующий уровень: **Престиж {p_lvl + 1}** (+{next_bonus}% к доходу с клика)\n\n"
        f"💎 **Стоимость перерождения:** **{fmt_num(cost)}** 💰\n"
        f"💵 Ваш баланс: **{fmt_num(u['balance'])}** 💰\n\n"
        f"⚠️ *При перерождении обнуляются баланс и уровень фармилки, но ваши статусы, кейсы и бизнесы сохраняются навсегда!*"
    )
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(f"♻️ Переродиться (Престиж {p_lvl + 1})", callback_data="pr_do"))
    return txt, kb

@bot.message_handler(func=lambda m: m.text == "♻️ Престиж")
def open_prestige(m):
    u = get_user(m.from_user)
    txt, kb = prestige_menu_data(u)
    bot.send_message(m.chat.id, txt, parse_mode="Markdown", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "pr_do")
def handle_prestige_cb(c):
    with db_lock:
        u = get_user(c.from_user)
        p_lvl = get_prestige(u)
        cost = get_prestige_cost(p_lvl)
        if u["balance"] < cost:
            return bot.answer_callback_query(c.id, f"❌ Недостаточно токенов! Нужно {fmt_num(cost)} 💰", show_alert=True)
        u["balance"] = 100
        u["a"] = 1
        u["cost"] = 150
        set_prestige(u, p_lvl + 1)
        update_user(c.from_user.id, u)
        top_cache["time"] = 0
        bot.answer_callback_query(c.id, f"🎉 Вы получили Престиж {p_lvl + 1}!")
        txt, kb = prestige_menu_data(u)
        try:
            bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)
        except Exception:
            pass
@bot.message_handler(func=lambda m: m.text == "⚔️ Дуэли")
def ask_duel_target(m):
    get_user(m.from_user)
    active_games[m.from_user.id] = {"game": "duel", "step": "duel_target"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🔙 В меню")
    bot.send_message(m.chat.id, "⚔️ Введите **@username** игрока, которого вызываете на дуэль:", parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(commands=["duel"])
def cmd_duel(m):
    get_user(m.from_user)
    parts = m.text.split()
    sender_id = str(m.from_user.id)
    if len(parts) != 2:
        return bot.send_message(m.chat.id, "⚔️ Формат: `/duel @username`", parse_mode="Markdown")
    target_id = find_target_id(parts[1])
    if not target_id or target_id == sender_id:
        return bot.send_message(m.chat.id, "❌ Игрок не найден или указан свой ник!")
    active_games[m.from_user.id] = {"game": "duel", "step": "duel_bet", "to_id": target_id}
    u = get_user(sender_id)
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🔙 В меню")
    bot.send_message(m.chat.id, f"⚔️ Вызов для {user_tag(target_id)}!\nВведите сумму ставки (Баланс: **{fmt_num(u['balance'])}** 💰):", parse_mode="Markdown", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dl_"))
def handle_duel_cb(c):
    with db_lock:
        uid = str(c.from_user.id)
        parts = c.data.split("_")

        if parts[1] == "mode":
            mode = parts[2]
            st = active_games.pop(c.from_user.id, None)
            if not st or st.get("step") != "duel_mode":
                return bot.answer_callback_query(c.id, "❌ Вызов устарел.", show_alert=True)
            u = get_user(uid)
            bet = st["bet"]
            if u["balance"] < bet:
                return bot.answer_callback_query(c.id, "❌ Не хватает токенов!", show_alert=True)
            u["balance"] -= bet
            update_user(uid, u)
            duel_id = f"{uid}_{int(time.time())}"
            active_duels[duel_id] = {"from_id": uid, "to_id": st["to_id"], "bet": bet, "mode": mode, "moves": {}}
            m_name = "🎲 Кости" if mode == "dice" else "✊✌️✋ КНБ"
            kb = types.InlineKeyboardMarkup()
            kb.row(
                types.InlineKeyboardButton("✅ Принять бой", callback_data=f"dl_acc_{duel_id}"),
                types.InlineKeyboardButton("❌ Отказаться", callback_data=f"dl_dec_{duel_id}")
            )
            try:
                bot.send_message(
                    int(st["to_id"]),
                    f"⚔️ **ВЫЗОВ НА ДУЭЛЬ от {user_tag(uid)}!**\n• Режим: **{m_name}**\n• Ставка: **{fmt_num(bet)}** 💰\n• Призовой фонд (с учётом 5% комсы): **{fmt_num(int(bet * 1.95))}** 💰",
                    parse_mode="Markdown", reply_markup=kb
                )
                bot.answer_callback_query(c.id, "📨 Вызов отправлен!")
                bot.edit_message_text(f"⚔️ Вызов ({m_name}) на **{fmt_num(bet)}** 💰 отправлен {user_tag(st['to_id'])}!", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
            except Exception:
                u["balance"] += bet
                update_user(uid, u)
                active_duels.pop(duel_id, None)
                bot.answer_callback_query(c.id, "❌ Не удалось отправить вызов.", show_alert=True)
            return

        if parts[1] == "dec":
            duel_id = f"{parts[2]}_{parts[3]}"
            dl = active_duels.pop(duel_id, None)
            if not dl or dl["to_id"] != uid:
                return bot.answer_callback_query(c.id, "❌ Дуэль неактуальна.", show_alert=True)
            sender = get_user(dl["from_id"])
            sender["balance"] += dl["bet"]
            update_user(dl["from_id"], sender)
            bot.answer_callback_query(c.id, "Отклонено")
            bot.edit_message_text("❌ Вы отклонили вызов на дуэль.", c.message.chat.id, c.message.message_id)
            try:
                bot.send_message(int(dl["from_id"]), f"❌ {user_tag(uid)} отклонил вашу дуэль. Ставка возвращена.", parse_mode="Markdown")
            except Exception:
                pass
            return

        if parts[1] == "acc":
            duel_id = f"{parts[2]}_{parts[3]}"
            dl = active_duels.get(duel_id)
            if not dl or dl["to_id"] != uid:
                return bot.answer_callback_query(c.id, "❌ Дуэль неактуальна.", show_alert=True)
            rec = get_user(uid)
            if rec["balance"] < dl["bet"]:
                return bot.answer_callback_query(c.id, f"❌ Нужно {fmt_num(dl['bet'])} 💰!", show_alert=True)
            rec["balance"] -= dl["bet"]
            update_user(uid, rec)

            if dl["mode"] == "dice":
                active_duels.pop(duel_id, None)
                r1, r2 = random.randint(1, 6), random.randint(1, 6)
                while r1 == r2:
                    r1, r2 = random.randint(1, 6), random.randint(1, 6)
                win_id = dl["from_id"] if r1 > r2 else dl["to_id"]
                lose_id = dl["to_id"] if r1 > r2 else dl["from_id"]
                prize = int(dl["bet"] * 1.95)
                fee = dl["bet"] * 2 - prize
                winner = get_user(win_id)
                winner["balance"] += prize
                add_stat(winner, "duel_wins", 1)
                update_user(win_id, winner)
                if fee > 0:
                    adm = get_user(ADMIN_ID)
                    adm["balance"] += fee
                    update_user(ADMIN_ID, adm)
                res_txt = (
                    f"🎲 **Итоги дуэли в кости!**\n"
                    f"• {user_tag(dl['from_id'])}: **{r1}**\n"
                    f"• {user_tag(dl['to_id'])}: **{r2}**\n\n"
                    f"🏆 Победитель: {user_tag(win_id)} (**+{fmt_num(prize)}** 💰)!"
                )
                bot.answer_callback_query(c.id, "🎲 Бросок сделан!")
                bot.edit_message_text(res_txt, c.message.chat.id, c.message.message_id, parse_mode="Markdown")
                try:
                    bot.send_message(int(dl["from_id"]), res_txt, parse_mode="Markdown")
                except Exception:
                    pass
                return

            kb = types.InlineKeyboardMarkup()
            kb.row(
                types.InlineKeyboardButton("✊ Камень", callback_data=f"dl_rps_{duel_id}_r"),
                types.InlineKeyboardButton("✌️ Ножницы", callback_data=f"dl_rps_{duel_id}_s"),
                types.InlineKeyboardButton("✋ Бумага", callback_data=f"dl_rps_{duel_id}_p")
            )
            bot.answer_callback_query(c.id, "⚔️ Бой начался!")
            bot.edit_message_text("✊✌️✋ **Выберите ваш ход в КНБ:**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)
            try:
                bot.send_message(int(dl["from_id"]), f"⚔️ {user_tag(uid)} принял дуэль в КНБ! Выберите ваш ход:", parse_mode="Markdown", reply_markup=kb)
            except Exception:
                pass
            return

        if parts[1] == "rps":
            duel_id = f"{parts[2]}_{parts[3]}"
            move = parts[4]
            dl = active_duels.get(duel_id)
            if not dl or uid not in (dl["from_id"], dl["to_id"]):
                return bot.answer_callback_query(c.id, "❌ Дуэль завершена.", show_alert=True)
            dl["moves"][uid] = move
            names = {"r": "✊ Камень", "s": "✌️ Ножницы", "p": "✋ Бумага"}
            bot.answer_callback_query(c.id, f"Выбрано: {names[move]}")
            bot.edit_message_text(f"✅ Ваш выбор: **{names[move]}**. Ждём соперника...", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
            if len(dl["moves"]) < 2:
                return
            active_duels.pop(duel_id, None)
            m1 = dl["moves"][dl["from_id"]]
            m2 = dl["moves"][dl["to_id"]]
            if m1 == m2:
                u1, u2 = get_user(dl["from_id"]), get_user(dl["to_id"])
                u1["balance"] += dl["bet"]
                u2["balance"] += dl["bet"]
                update_user(dl["from_id"], u1)
                update_user(dl["to_id"], u2)
                txt = f"🤝 **Ничья в КНБ!** Оба выбрали **{names[m1]}**. Ставки возвращены!"
            else:
                beats = {("r", "s"), ("s", "p"), ("p", "r")}
                win_id = dl["from_id"] if (m1, m2) in beats else dl["to_id"]
                prize = int(dl["bet"] * 1.95)
                fee = dl["bet"] * 2 - prize
                winner = get_user(win_id)
                winner["balance"] += prize
                add_stat(winner, "duel_wins", 1)
                update_user(win_id, winner)
                if fee > 0:
                    adm = get_user(ADMIN_ID)
                    adm["balance"] += fee
                    update_user(ADMIN_ID, adm)
                txt = (
                    f"✊✌️✋ **Итоги дуэли в КНБ!**\n"
                    f"• {user_tag(dl['from_id'])}: **{names[m1]}**\n"
                    f"• {user_tag(dl['to_id'])}: **{names[m2]}**\n\n"
                    f"🏆 Победитель: {user_tag(win_id)} (**+{fmt_num(prize)}** 💰)!"
                )
            for pid in (dl["from_id"], dl["to_id"]):
                try:
                    bot.send_message(int(pid), txt, parse_mode="Markdown")
                except Exception:
                    pass

@bot.message_handler(commands=["start"])
def cmd_start(m):
    u = get_user(m.from_user)
    active_games.pop(m.from_user.id, None)
    claimed = get_ach_claimed(u)
    text = (
        f"🎰 **Добро пожаловать в Казино & Кликер!** 💸\n\n"
        f"🔥 **Новое глобальное обновление:**\n"
        f"• 🏅 **32 Достижения** — выполняй задания и забирай редкие статусы, кейсы и бусты!\n"
        f"• ⚔️ **PvP-Дуэли** — сражайся с игроками в Кости или КНБ на ставку.\n"
        f"• 🏦 **Банк** — вкладывай токены под **+15% (12 ч.)** или **+35% (24 ч.)**.\n"
        f"• 🔄 **Встречный обмен в трейдах** — отвечай своим лотом на любое предложение!\n\n"
        f"🏅 Статус: **{u['status']}** | ⭐ Престиж: **{get_prestige(u)}** | 🏆 Ачивки: **{len(claimed)}/{len(ACHIEVEMENTS)}**\n"
        f"💵 Баланс: **{fmt_num(u['balance'])}** токенов"
    )
    bot.send_message(m.chat.id, text, parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "🔙 В меню")
def back_to_menu(m):
    active_games.pop(m.from_user.id, None)
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"🏠 Главное меню\n💵 Баланс: **{fmt_num(u['balance'])}** токенов", parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(func=lambda m: m.text == "🏆 Топ")
def show_top(m):
    get_user(m.from_user)
    now = time.time()
    if now - top_cache["time"] > 15 or not top_cache["text"]:
        res = supabase.table("users").select("user_id, balance, status, username, owned_cases").order("balance", desc=True).limit(10).execute()
        if not res.data:
            return bot.send_message(m.chat.id, "🏆 Список лидеров пока пуст!")
        lines = ["🏆 **ТОП-10 БОГАЧЕЙ КАЗИНО**\n"]
        medals = ["🥇", "🥈", "🥉"]
        for i, row in enumerate(res.data):
            place = medals[i] if i < 3 else f"**{i + 1}.**"
            safe_uname = row["username"].replace("_", "\\_") if row.get("username") else ""
            name = f"@{safe_uname}" if safe_uname else "Без юзернейма"
            oc = row.get("owned_cases") if isinstance(row.get("owned_cases"), dict) else {}
            p_lvl = int(oc.get("__prestige__", 0))
            p_tag = f" [⭐P{p_lvl}]" if p_lvl > 0 else ""
            lines.append(f"{place} {row['status']}{p_tag} ({name}) — **{fmt_num(row['balance'])}** 💰")
        top_cache["text"] = "\n".join(lines)
        top_cache["time"] = now
    bot.send_message(m.chat.id, top_cache["text"], parse_mode="Markdown", reply_markup=main_menu_kb())

@bot.message_handler(commands=["pay"])
def pay_user(m):
    get_user(m.from_user)
    parts = m.text.split()
    if len(parts) != 3 or not parts[2].isdigit():
        return bot.send_message(m.chat.id, "💸 Формат: `/pay @username СУММА`", parse_mode="Markdown")
    sender_id = str(m.from_user.id)
    target_id = find_target_id(parts[1])
    amount = int(parts[2])
    if not target_id:
        return bot.send_message(m.chat.id, "❌ Игрок с таким @username не найден!")
    if target_id == sender_id or amount <= 0:
        return bot.send_message(m.chat.id, "❌ Неверная сумма или получатель!")
    sender = get_user(sender_id)
    if sender["balance"] < amount:
        return bot.send_message(m.chat.id, f"❌ Недостаточно средств! Баланс: **{fmt_num(sender['balance'])}** 💰", parse_mode="Markdown")
    target = get_user(target_id)
    sender["balance"] -= amount
    target["balance"] += amount
    update_user(sender_id, sender)
    update_user(target_id, target)
    bot.send_message(m.chat.id, f"✅ Переведено **{fmt_num(amount)}** 💰 игроку {user_tag(target_id)}!", parse_mode="Markdown")
    try:
        bot.send_message(int(target_id), f"💸 Вам пришёл перевод **+{fmt_num(amount)}** 💰 от {user_tag(sender_id)}!", parse_mode="Markdown")
    except Exception:
        pass
def get_item_base_price(kind, name):
    if kind == "case":
        all_c = dict(CASES)
        all_c.update(EVENT_CASES)
        for v in all_c.values():
            if v["name"] == name:
                return v["price"]
        return 500
    if kind == "status":
        for v in STATUSES.values():
            if v["name"] == name:
                return v["price"]
        prices = {
            "🎲 Игрок Удачи": 1500,
            "🍀 Везунчик": 2500,
            "💼 Магнат": 8000,
            "🎩 Акула бизнеса": 15000,
            "👾 Сбой Системы": 15000,
            "🎁 Баловень Судьбы": 50000,
            "🔥 Феникс": 60000,
            "🐉 Повелитель Азарта": 120000,
            "📟 Архитектор Кода": 150000,
            "🦾 Киборг-кликер": 200000,
            "⚔️ Владыка Трона": 300000,
            "👑 Император Азарта": 600000,
            "☄️ Космический Скиталец": 1000000,
            "🛸 Властелин Галактики": 1800000,
            "🌌 Ошибка Матрицы": 2000000,
            "🃏 Легенда Вегаса": 3000000,
            "👑 Коллекционер Титулов": 5000000,
            "🌋 Титан Фармилки": 10000000,
            "🛸 Хранитель Сундуков": 25000000,
            "🩸 Непобедимый Дуэлянт": 50000000,
            "💎 Бриллиантовый Барон": 150000000,
            "👑 Повелитель Триллионов": 400000000,
            "🌟 Феникс Престижа": 1000000000,
            "⚡ Зевс Азарта": 3000000000,
            "🏦 Олигарх Сервера": 5000000000,
            "🔱 Бог Олимпа": 8000000000
        }
        return prices.get(name, 500)
    return 0

def calc_lot_fees(lot):
    coin_fee = int(lot["coins"] * 0.05) if lot["coins"] > 0 else 0
    click_fee = int(lot["click"] * 0.05) if lot["click"] > 0 else 0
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
        token_comp += int(get_item_base_price("status", st) * 0.05)
    return {
        "coin_fee": coin_fee,
        "net_coins": lot["coins"] - coin_fee,
        "click_fee": click_fee,
        "net_click": lot["click"] - click_fee,
        "case_tax": case_tax,
        "token_comp": token_comp
    }

def format_lot_lines(lot, fees, net_view=False):
    items = []
    if not net_view:
        if lot["coins"] > 0:
            items.append(f"💰 **{fmt_num(lot['coins'])}** токенов (получит: **{fmt_num(fees['net_coins'])}**, комса 5%: **{fmt_num(fees['coin_fee'])}**)")
        if lot["click"] > 0:
            items.append(f"⛏️ **+{fmt_num(lot['click'])}** клика (получит: **+{fmt_num(fees['net_click'])}**, комса 5%: **+{fmt_num(fees['click_fee'])}**)")
        for st in lot["statuses"]:
            items.append(f"👑 Статус **{st}**")
        for cname, qty in lot["cases"].items():
            if qty > 0:
                tax = fees["case_tax"].get(cname, 0)
                note = f"получит: ×{qty - tax}, комса: ×{tax}" if tax > 0 else "комса 5% токенами"
                items.append(f"📦 **{cname} ×{qty}** ({note})")
    else:
        if fees["net_coins"] > 0:
            items.append(f"💰 **{fmt_num(fees['net_coins'])}** токенов")
        for st in lot["statuses"]:
            items.append(f"👑 Статус **{st}**")
        if fees["net_click"] > 0:
            items.append(f"⛏️ **+{fmt_num(fees['net_click'])}** к силе клика")
        for cname, qty in lot["cases"].items():
            net_q = qty - fees["case_tax"].get(cname, 0)
            if net_q > 0:
                items.append(f"📦 **{cname} ×{net_q}**")
    return "\n".join(f"• {x}" for x in items) if items else "• Ничего"

def empty_lot():
    return {"coins": 0, "statuses": [], "click": 0, "cases": {}}

def refund_lot(uid, lot, fees):
    u = get_user(uid)
    u["balance"] += lot["coins"] + fees["token_comp"]
    for st in lot["statuses"]:
        if st not in u["owned_statuses"]:
            u["owned_statuses"].append(st)
        u["status"] = st
    if lot["click"] > 0:
        u["a"] += lot["click"]
    for cname, qty in lot["cases"].items():
        if qty > 0:
            u["owned_cases"][cname] = u["owned_cases"].get(cname, 0) + qty
    update_user(uid, u)

def deliver_lot(to_uid, lot, fees):
    u = get_user(to_uid)
    u["balance"] += fees["net_coins"]
    for st in lot["statuses"]:
        if st not in u["owned_statuses"]:
            u["owned_statuses"].append(st)
        u["status"] = st
    if fees["net_click"] > 0:
        u["a"] += fees["net_click"]
    for cname, qty in lot["cases"].items():
        net_q = qty - fees["case_tax"].get(cname, 0)
        if net_q > 0:
            u["owned_cases"][cname] = u["owned_cases"].get(cname, 0) + net_q
    add_stat(u, "trades", 1)
    update_user(to_uid, u)

    tot_adm = fees["coin_fee"] + fees["token_comp"]
    if tot_adm > 0 or fees["click_fee"] > 0 or fees["case_tax"]:
        adm = get_user(ADMIN_ID)
        adm["balance"] += tot_adm
        adm["a"] += fees["click_fee"]
        for cname, tax_q in fees["case_tax"].items():
            adm["owned_cases"][cname] = adm["owned_cases"].get(cname, 0) + tax_q
        update_user(ADMIN_ID, adm)

def trade_setup_kb(is_counter=False):
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("💰 Токены", callback_data="tr_coins"),
        types.InlineKeyboardButton("⛏️ Сила клика", callback_data="tr_click")
    )
    kb.row(
        types.InlineKeyboardButton("👑 Статусы (+)", callback_data="tr_st_menu"),
        types.InlineKeyboardButton("📦 Кейсы (+)", callback_data="tr_cs_menu")
    )
    send_label = "🔄 Отправить встречный оффер" if is_counter else "📨 Отправить оффер"
    kb.row(
        types.InlineKeyboardButton("🔄 Сбросить всё", callback_data="tr_reset"),
        types.InlineKeyboardButton(send_label, callback_data="tr_send")
    )
    kb.row(types.InlineKeyboardButton("❌ Отмена", callback_data="tr_cancel"))
    return kb

def trade_summary_text(tr, editor_uid):
    is_counter = (editor_uid == tr["to_id"])
    lot = tr["lot2"] if is_counter else tr["lot1"]
    fees = calc_lot_fees(lot)
    partner = tr["from_id"] if is_counter else tr["to_id"]
    head = f"🔄 **Встречный обмен** для {user_tag(partner)}" if is_counter else f"🤝 **Мульти-трейд** для {user_tag(partner)}"
    extra_top = ""
    if is_counter:
        f1 = calc_lot_fees(tr["lot1"])
        extra_top = f"\n**Игрок {user_tag(partner)} предлагает вам:**\n{format_lot_lines(tr['lot1'], f1, net_view=True)}\n"
    comp = f"\n💸 **Доп. комиссия (5%):** **{fmt_num(fees['token_comp'])}** 💰 (спишется с вас)" if fees["token_comp"] > 0 else ""
    return f"{head}{extra_top}\n**Вы отдаёте:**\n{format_lot_lines(lot, fees, net_view=False)}{comp}\n\nНастройте ваше предложение:"

def find_user_editing_trade(uid):
    for tid, tr in active_trades.items():
        if tr.get("editor") == uid:
            return tid, tr
    return None, None

@bot.message_handler(func=lambda m: m.text == "🤝 Трейд")
def ask_trade_id(m):
    get_user(m.from_user)
    active_games[m.from_user.id] = {"game": "trade_init", "step": "enter_trade_id"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🔙 В меню")
    bot.send_message(m.chat.id, "🤝 Введите **@username** игрока, которому хотите предложить трейд:", parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(commands=["trade"])
def cmd_trade(m):
    get_user(m.from_user)
    parts = m.text.split()
    sender_id = str(m.from_user.id)
    if len(parts) != 2:
        return bot.send_message(m.chat.id, "🤝 Формат: `/trade @username`", parse_mode="Markdown")
    target_id = find_target_id(parts[1])
    if not target_id or target_id == sender_id:
        return bot.send_message(m.chat.id, "❌ Игрок не найден или указан свой @username!")
    active_games.pop(m.from_user.id, None)
    tid = f"{sender_id}_{int(time.time())}"
    tr = {"id": tid, "from_id": sender_id, "to_id": target_id, "lot1": empty_lot(), "lot2": empty_lot(), "state": "edit1", "editor": sender_id}
    active_trades[tid] = tr
    bot.send_message(m.chat.id, trade_summary_text(tr, sender_id), parse_mode="Markdown", reply_markup=trade_setup_kb(False))

@bot.callback_query_handler(func=lambda c: c.data.startswith("tr_"))
def handle_trade_callbacks(c):
    with db_lock:
        uid = str(c.from_user.id)
        data = c.data

        if data.startswith("tr_acc_") or data.startswith("tr_dec_") or data.startswith("tr_cnt_"):
            parts = data.split("_")
            tid = f"{parts[2]}_{parts[3]}"
            tr = active_trades.get(tid)
            if not tr:
                return bot.answer_callback_query(c.id, "❌ Трейд уже неактуален!", show_alert=True)

            if data.startswith("tr_dec_"):
                active_trades.pop(tid, None)
                if tr["state"] in ("wait2", "edit2"):
                    refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
                elif tr["state"] == "wait1":
                    refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
                    refund_lot(tr["to_id"], tr["lot2"], calc_lot_fees(tr["lot2"]))
                other = tr["from_id"] if uid == tr["to_id"] else tr["to_id"]
                bot.answer_callback_query(c.id, "❌ Трейд отклонён")
                bot.edit_message_text("❌ Вы отклонили предложение трейда.", c.message.chat.id, c.message.message_id)
                try:
                    bot.send_message(int(other), f"❌ Игрок {user_tag(uid)} отклонил трейд. Все зарезервированные вещи возвращены!", parse_mode="Markdown")
                except Exception:
                    pass
                return

            if data.startswith("tr_cnt_"):
                if tr["state"] != "wait2" or tr["to_id"] != uid:
                    return bot.answer_callback_query(c.id, "❌ Действие недоступно.", show_alert=True)
                tr["state"] = "edit2"
                tr["editor"] = uid
                bot.answer_callback_query(c.id, "🔄 Соберите ваш ответный лот!")
                return bot.edit_message_text(trade_summary_text(tr, uid), c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=trade_setup_kb(True))

            if data.startswith("tr_acc_"):
                if tr["state"] == "wait2" and tr["to_id"] == uid:
                    active_trades.pop(tid, None)
                    deliver_lot(tr["to_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
                    s1 = get_user(tr["from_id"])
                    add_stat(s1, "trades", 1)
                    update_user(tr["from_id"], s1)
                    bot.answer_callback_query(c.id, "✅ Трейд выполнен!")
                    bot.edit_message_text(f"✅ **Трейд выполнен!** Получено от {user_tag(tr['from_id'])}.", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
                    try:
                        bot.send_message(int(tr["from_id"]), f"🤝 {user_tag(uid)} **принял** ваш трейд!", parse_mode="Markdown")
                    except Exception:
                        pass
                    return
                if tr["state"] == "wait1" and tr["from_id"] == uid:
                    active_trades.pop(tid, None)
                    deliver_lot(tr["to_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
                    deliver_lot(tr["from_id"], tr["lot2"], calc_lot_fees(tr["lot2"]))
                    bot.answer_callback_query(c.id, "✅ Встречный обмен завершён!")
                    bot.edit_message_text(f"✅ **Взаимный трейд завершён!** Вы получили лот от {user_tag(tr['to_id'])}.", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
                    try:
                        bot.send_message(int(tr["to_id"]), f"🤝 {user_tag(uid)} **подтвердил** встречный трейд! Вы получили его лот.", parse_mode="Markdown")
                    except Exception:
                        pass
                    return
                return bot.answer_callback_query(c.id, "❌ Недоступно.", show_alert=True)
        tid, tr = find_user_editing_trade(uid)
        if not tr:
            return bot.answer_callback_query(c.id, "❌ Активный редактор трейда не найден.", show_alert=True)

        is_counter = (tr["state"] == "edit2")
        lot = tr["lot2"] if is_counter else tr["lot1"]
        u = get_user(uid)

        if data == "tr_back":
            bot.answer_callback_query(c.id)
            return bot.edit_message_text(trade_summary_text(tr, uid), c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=trade_setup_kb(is_counter))

        if data == "tr_cancel":
            active_trades.pop(tid, None)
            if is_counter:
                refund_lot(tr["from_id"], tr["lot1"], calc_lot_fees(tr["lot1"]))
                try:
                    bot.send_message(int(tr["from_id"]), f"❌ {user_tag(uid)} отменил встречный трейд. Ваш лот возвращён.", parse_mode="Markdown")
                except Exception:
                    pass
            bot.answer_callback_query(c.id, "Отменено")
            return bot.edit_message_text("❌ Создание трейда отменено.", c.message.chat.id, c.message.message_id)

        if data == "tr_reset":
            if is_counter:
                tr["lot2"] = empty_lot()
            else:
                tr["lot1"] = empty_lot()
            bot.answer_callback_query(c.id, "Сброшено")
            return bot.edit_message_text(trade_summary_text(tr, uid), c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=trade_setup_kb(is_counter))

        if data == "tr_st_menu" or data.startswith("tr_st_tog_"):
            tradable_sts = [s for s in u["owned_statuses"] if s != "👶 Новичок"]
            if not tradable_sts:
                return bot.answer_callback_query(c.id, "❌ У вас нет редких статусов!", show_alert=True)
            if data.startswith("tr_st_tog_"):
                idx = int(data.split("_")[3])
                if 0 <= idx < len(tradable_sts):
                    st_name = tradable_sts[idx]
                    if st_name in lot["statuses"]:
                        lot["statuses"].remove(st_name)
                    else:
                        lot["statuses"].append(st_name)
            kb = types.InlineKeyboardMarkup()
            for i, st_name in enumerate(tradable_sts):
                mark = "✅ " if st_name in lot["statuses"] else "➕ "
                fee_p = int(get_item_base_price("status", st_name) * 0.05)
                kb.add(types.InlineKeyboardButton(f"{mark}{st_name} (комса {fmt_num(fee_p)} 💰)", callback_data=f"tr_st_tog_{i}"))
            kb.add(types.InlineKeyboardButton("🔙 Готово", callback_data="tr_back"))
            bot.answer_callback_query(c.id)
            return bot.edit_message_text("👑 **Выберите статусы для трейда:**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)

        if data == "tr_cs_menu":
            avail = [(k, v) for k, v in u["owned_cases"].items() if not k.startswith("__") and isinstance(v, int) and v > 0]
            if not avail:
                return bot.answer_callback_query(c.id, "❌ У вас нет кейсов в инвентаре!", show_alert=True)
            kb = types.InlineKeyboardMarkup()
            for i, (cname, cnt) in enumerate(avail):
                in_tr = lot["cases"].get(cname, 0)
                kb.add(types.InlineKeyboardButton(f"📦 {cname} (в трейде: {in_tr} / всего: {cnt})", callback_data=f"tr_cs_pick_{i}"))
            kb.add(types.InlineKeyboardButton("🔙 Назад", callback_data="tr_back"))
            bot.answer_callback_query(c.id)
            return bot.edit_message_text("📦 **Выберите тип кейса:**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)

        if data.startswith("tr_cs_pick_"):
            avail = [(k, v) for k, v in u["owned_cases"].items() if not k.startswith("__") and isinstance(v, int) and v > 0]
            idx = int(data.split("_")[3])
            if not (0 <= idx < len(avail)):
                return bot.answer_callback_query(c.id)
            cname, cnt = avail[idx]
            active_games[c.from_user.id] = {"game": "trade", "step": "trade_case_qty", "cname": cname, "msg_id": c.message.message_id}
            bot.answer_callback_query(c.id)
            return bot.send_message(c.message.chat.id, f"📦 Сколько **{cname}** добавить? (Доступно: **{cnt}**, `0` чтобы убрать):", parse_mode="Markdown")

        if data == "tr_coins":
            active_games[c.from_user.id] = {"game": "trade", "step": "trade_coins", "msg_id": c.message.message_id}
            bot.answer_callback_query(c.id)
            return bot.send_message(c.message.chat.id, f"💰 Введите сумму токенов (Баланс: **{fmt_num(u['balance'])}**):", parse_mode="Markdown")

        if data == "tr_click":
            max_give = u["a"] - 1
            if max_give <= 0:
                return bot.answer_callback_query(c.id, "❌ Минимальный клик +1 должен остаться у вас!", show_alert=True)
            active_games[c.from_user.id] = {"game": "trade", "step": "trade_click", "msg_id": c.message.message_id}
            bot.answer_callback_query(c.id)
            return bot.send_message(c.message.chat.id, f"⛏️ Сколько базового клика передать? (Макс: **{fmt_num(max_give)}**):", parse_mode="Markdown")

        if data == "tr_send":
            has_cases = any(v > 0 for v in lot["cases"].values())
            if lot["coins"] == 0 and not lot["statuses"] and lot["click"] == 0 and not has_cases:
                return bot.answer_callback_query(c.id, "⚠️ Добавьте хотя бы что-то в трейд!", show_alert=True)

            fees = calc_lot_fees(lot)
            need_coins = lot["coins"] + fees["token_comp"]
            if u["balance"] < need_coins:
                return bot.answer_callback_query(c.id, f"❌ Не хватает токенов! Нужно {fmt_num(need_coins)}", show_alert=True)
            for st in lot["statuses"]:
                if st not in u["owned_statuses"]:
                    return bot.answer_callback_query(c.id, f"❌ У вас нет статуса {st}!", show_alert=True)
            if lot["click"] > 0 and (u["a"] - lot["click"]) < 1:
                return bot.answer_callback_query(c.id, "❌ Недостаточно клика!", show_alert=True)
            for cname, qty in lot["cases"].items():
                if qty > 0 and u["owned_cases"].get(cname, 0) < qty:
                    return bot.answer_callback_query(c.id, f"❌ Не хватает кейсов {cname}!", show_alert=True)

            u["balance"] -= need_coins
            for st in lot["statuses"]:
                u["owned_statuses"].remove(st)
            if u["status"] not in u["owned_statuses"]:
                u["status"] = u["owned_statuses"][-1] if u["owned_statuses"] else "👶 Новичок"
            if lot["click"] > 0:
                u["a"] -= lot["click"]
            for cname, qty in lot["cases"].items():
                if qty > 0:
                    u["owned_cases"][cname] -= qty
                    if u["owned_cases"][cname] <= 0:
                        del u["owned_cases"][cname]
            update_user(uid, u)

            tr["editor"] = None
            if not is_counter:
                tr["state"] = "wait2"
                kb = types.InlineKeyboardMarkup()
                kb.row(
                    types.InlineKeyboardButton("✅ Принять", callback_data=f"tr_acc_{tid}"),
                    types.InlineKeyboardButton("🔄 Встречный трейд", callback_data=f"tr_cnt_{tid}")
                )
                kb.row(types.InlineKeyboardButton("❌ Отклонить", callback_data=f"tr_dec_{tid}"))
                try:
                    bot.send_message(
                        int(tr["to_id"]),
                        f"🤝 **Мульти-трейд от {user_tag(uid)}!**\n\n**Вы получите (после комсы 5%):**\n{format_lot_lines(lot, fees, net_view=True)}",
                        parse_mode="Markdown", reply_markup=kb
                    )
                    bot.answer_callback_query(c.id, "📨 Оффер отправлен!")
                    bot.edit_message_text(f"📨 Трейд отправлен {user_tag(tr['to_id'])}! Ожидаем ответа.", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
                except Exception:
                    refund_lot(uid, lot, fees)
                    active_trades.pop(tid, None)
                    bot.answer_callback_query(c.id, "❌ Ошибка отправки. Всё возвращено.", show_alert=True)
            else:
                tr["state"] = "wait1"
                f1 = calc_lot_fees(tr["lot1"])
                kb = types.InlineKeyboardMarkup()
                kb.row(
                    types.InlineKeyboardButton("✅ Подтвердить обмен", callback_data=f"tr_acc_{tid}"),
                    types.InlineKeyboardButton("❌ Отклонить", callback_data=f"tr_dec_{tid}")
                )
                try:
                    bot.send_message(
                        int(tr["from_id"]),
                        f"🔄 **Встречный трейд от {user_tag(uid)}!**\n\n**Вы отдаёте:**\n{format_lot_lines(tr['lot1'], f1, net_view=False)}\n\n**Вы получите взамен (после комсы 5%):**\n{format_lot_lines(lot, fees, net_view=True)}",
                        parse_mode="Markdown", reply_markup=kb
                    )
                    bot.answer_callback_query(c.id, "🔄 Встречный оффер отправлен!")
                    bot.edit_message_text(f"🔄 Встречный трейд отправлен {user_tag(tr['from_id'])}! Ожидаем подтверждения.", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
                except Exception:
                    refund_lot(uid, lot, fees)
                    refund_lot(tr["from_id"], tr["lot1"], f1)
                    active_trades.pop(tid, None)
                    bot.answer_callback_query(c.id, "❌ Ошибка отправки. Всё возвращено.", show_alert=True)

@bot.message_handler(commands=["newpromo"])
def create_promo(m):
    if m.from_user.id != ADMIN_ID:
        return
    parts = m.text.split()
    if len(parts) != 4 or not parts[2].isdigit() or not parts[3].isdigit():
        return bot.send_message(m.chat.id, "Формат: `/newpromo КОД НАГРАДА АКТИВАЦИЙ`", parse_mode="Markdown")
    code, reward, uses = parts[1].upper(), int(parts[2]), int(parts[3])
    supabase.table("promos").upsert({"code": code, "reward": reward, "uses_left": uses}).execute()
    bot.send_message(m.chat.id, f"🎟️ Промокод **`{code}`** создан! Награда: **{fmt_num(reward)}** 💰 (активаций: **{uses}**)", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "🎟️ Промокод")
def ask_promo(m):
    active_games[m.from_user.id] = {"game": "promo", "step": "enter_promo"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🔙 В меню")
    bot.send_message(m.chat.id, "🎟️ Введите промокод:", reply_markup=kb)

def run_case_reward(u, case):
    won = random.choices(case["rewards"], weights=[r["weight"] for r in case["rewards"]], k=1)[0]
    extra = ""
    if won["type"] == "coins":
        u["balance"] += won["value"]
    elif won["type"] == "click":
        u["a"] += won["value"]
    elif won["type"] == "status":
        if won["value"] in u["owned_statuses"]:
            comp = int(case["price"] * 1.5)
            u["balance"] += comp
            extra = f"\n♻️ Дубликат редкого статуса — компенсация **+{fmt_num(comp)}** токенов!"
        else:
            u["owned_statuses"].append(won["value"])
            u["status"] = won["value"]
    return won, extra

@bot.message_handler(func=lambda m: m.text == "💵 Баланс")
def check_balance(m):
    u = get_user(m.from_user)
    cases_list = [f"{k} ×{v}" for k, v in u["owned_cases"].items() if not k.startswith("__") and isinstance(v, int) and v > 0]
    cases_txt = ", ".join(cases_list) if cases_list else "пусто"
    p_lvl = get_prestige(u)
    hourly = calc_biz_hourly(u)
    claimed = get_ach_claimed(u)
    dep = get_bank_dep(u)
    dep_txt = f"{fmt_num(dep['amount'])} 💰 (+{int(dep['rate'] * 100)}%)" if dep else "нет"
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(f"🏅 Сменить статус ({len(u['owned_statuses'])})", callback_data="st_menu"))
    if cases_list:
        kb.add(types.InlineKeyboardButton("📦 Открыть кейс из инвентаря", callback_data="inv_cases"))
    bot.send_message(
        m.chat.id,
        f"👤 **Ваш профиль**\n"
        f"🏅 Активный статус: **{u['status']}**\n"
        f"⭐ Престиж: **{p_lvl}** (бонус клика: **+{p_lvl * 50}%**)\n"
        f"🏆 Достижения: **{len(claimed)} / {len(ACHIEVEMENTS)}**\n"
        f"💵 Баланс: **{fmt_num(u['balance'])}** токенов\n"
        f"🏦 Вклад в банке: **{dep_txt}**\n"
        f"⛏️ Доход за клик: **+{fmt_num(get_click_power(u))}** (база: +{fmt_num(u['a'])})\n"
        f"🏢 Доход с бизнесов: **{fmt_num(hourly)}** 💰 / час\n"
        f"📦 Кейсы в инвентаре: **{cases_txt}**\n"
        f"👤 Юзернейм: {user_tag(m.from_user.id)}",
        parse_mode="Markdown",
        reply_markup=kb
    )

@bot.callback_query_handler(func=lambda c: c.data == "st_menu" or c.data.startswith("st_set_"))
def handle_status_switch(c):
    u = get_user(c.from_user.id)
    if c.data.startswith("st_set_"):
        idx = int(c.data.split("_")[2])
        if 0 <= idx < len(u["owned_statuses"]):
            u["status"] = u["owned_statuses"][idx]
            update_user(c.from_user.id, u)
            bot.answer_callback_query(c.id, f"✅ Надет статус: {u['status']}")
    kb = types.InlineKeyboardMarkup()
    for i, st_name in enumerate(u["owned_statuses"]):
        mark = "✅ " if st_name == u["status"] else ""
        kb.add(types.InlineKeyboardButton(f"{mark}{st_name}", callback_data=f"st_set_{i}"))
    try:
        bot.edit_message_text(
            f"🏅 **Ваши открытые статусы**\nАктивный сейчас: **{u['status']}**\n\nНажмите на статус, чтобы надеть его:",
            c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb
        )
    except Exception:
        pass

@bot.message_handler(func=lambda m: m.text == "👑 Магазин")
def open_shop(m):
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"👑 **Магазин статусов**\n🏅 Текущий: **{u['status']}**\n💵 Баланс: **{fmt_num(u['balance'])}** токенов\n\nВыберите статус:", parse_mode="Markdown", reply_markup=shop_kb())

@bot.message_handler(func=lambda m: m.text and any(fmt_btn(k) == m.text for k in STATUSES))
def buy_status(m):
    u = get_user(m.from_user.id)
    key = next(k for k in STATUSES if fmt_btn(k) == m.text)
    item = STATUSES[key]
    if item["name"] in u["owned_statuses"]:
        u["status"] = item["name"]
        update_user(m.from_user.id, u)
        return bot.send_message(m.chat.id, f"⚠️ Этот статус уже есть в коллекции! Надели **{item['name']}**.", parse_mode="Markdown", reply_markup=shop_kb())
    if u["balance"] < item["price"]:
        return bot.send_message(m.chat.id, f"❌ Недостаточно токенов! Нужно **{fmt_num(item['price'])}**.", parse_mode="Markdown", reply_markup=shop_kb())
    u["balance"] -= item["price"]
    u["status"] = item["name"]
    u["owned_statuses"].append(item["name"])
    update_user(m.from_user.id, u)
    bot.send_message(m.chat.id, f"🎉 Вы купили статус **{item['name']}**! Он сохранён в коллекции.\n💵 Остаток: **{fmt_num(u['balance'])}** токенов.", parse_mode="Markdown", reply_markup=shop_kb())

@bot.message_handler(commands=["event"])
def cmd_event(m):
    global event_end_ts
    if m.from_user.id != ADMIN_ID:
        return
    parts = m.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        status = f"Активен (осталось: {event_time_left()})" if is_event_active() else "Выключен"
        return bot.send_message(m.chat.id, f"🌌 Статус ивента: **{status}**\nЗапустить: `/event 7` (на 7 дней)\nВыключить: `/event 0`", parse_mode="Markdown")
    days = int(parts[1])
    if days <= 0:
        event_end_ts = 0
        supabase.table("promos").upsert({"code": "__EVENT_END__", "reward": 0, "uses_left": 0}).execute()
        return bot.send_message(m.chat.id, "🛑 Ивент остановлен!", reply_markup=main_menu_kb())
    event_end_ts = int(time.time() + days * 86400)
    supabase.table("promos").upsert({"code": "__EVENT_END__", "reward": event_end_ts, "uses_left": 0}).execute()
    bot.send_message(m.chat.id, f"🎉 **Ивент запущен на {days} дн.!**\nВ меню 📦 Кейсы появился **🌌 Ивент-кейс Матрицы — 500** с шансом **0.01%** на статус **🌌 Ошибка Матрицы**!", parse_mode="Markdown", reply_markup=main_menu_kb())


def open_cases_bulk(u, case, qty):
    tot_coins, tot_click, new_sts, dup_cnt = 0, 0, [], 0
    weights = [r["weight"] for r in case["rewards"]]
    for _ in range(qty):
        won = random.choices(case["rewards"], weights=weights, k=1)[0]
        if won["type"] == "coins":
            u["balance"] += won["value"]
            tot_coins += won["value"]
        elif won["type"] == "click":
            u["a"] += won["value"]
            tot_click += won["value"]
        elif won["type"] == "status":
            if won["value"] in u["owned_statuses"]:
                comp = int(case["price"] * 1.5)
                u["balance"] += comp
                tot_coins += comp
                dup_cnt += 1
            else:
                u["owned_statuses"].append(won["value"])
                u["status"] = won["value"]
                new_sts.append(won["value"])
    add_stat(u, "cases", qty)
    res_lines = [f"🎉 **{case['name']} ×{qty} открыты!**\n"]
    if tot_coins > 0:
        res_lines.append(f"💰 Всего токенов: **+{fmt_num(tot_coins)}**")
    if tot_click > 0:
        res_lines.append(f"⛏️ Буст клика: **+{fmt_num(tot_click)}**")
    if new_sts:
        res_lines.append(f"👑 Новые статусы: **{', '.join(new_sts)}**")
    if dup_cnt > 0:
        res_lines.append(f"♻️ Дубликаты статусов ({dup_cnt} шт.) переведены в токены")
    res_lines.append(f"\n🏅 Статус: **{u['status']}** | ⛏️ Клик: **+{fmt_num(get_click_power(u))}**\n💵 Баланс: **{fmt_num(u['balance'])}** токенов")
    return "\n".join(res_lines)

@bot.message_handler(func=lambda m: m.text == "📦 Кейсы")
def open_cases_menu(m):
    u = get_user(m.from_user)
    ev_txt = f"\n\n🌌 **ИВЕНТ АКТИВЕН!** До конца: **{event_time_left()}**\nУспей выбить статус **🌌 Ошибка Матрицы** (шанс 0.01%)!" if is_event_active() else ""
    bot.send_message(m.chat.id, f"📦 **Кейсы с наградами**\n💵 Баланс: **{fmt_num(u['balance'])}** токенов{ev_txt}\n\nВыберите кейс:", parse_mode="Markdown", reply_markup=cases_kb())

@bot.callback_query_handler(func=lambda c: c.data == "inv_cases" or c.data.startswith("inv_open_"))
def handle_inv_cases(c):
    u = get_user(c.from_user)
    all_cases = dict(CASES)
    all_cases.update(EVENT_CASES)
    keys = list(all_cases.keys())
    if c.data.startswith("inv_open_"):
        parts = c.data.split("_")
        idx = int(parts[2])
        mode = parts[3] if len(parts) > 3 else "1"
        if 0 <= idx < len(keys):
            case = all_cases[keys[idx]]
            cname = case["name"]
            avail = u["owned_cases"].get(cname, 0)
            if not isinstance(avail, int) or avail <= 0:
                return bot.answer_callback_query(c.id, "❌ Такого кейса нет в инвентаре!", show_alert=True)
            qty = avail if mode == "all" else 1
            u["owned_cases"][cname] -= qty
            if u["owned_cases"][cname] <= 0:
                del u["owned_cases"][cname]
            if qty == 1:
                won, extra = run_case_reward(u, case)
                add_stat(u, "cases", 1)
                update_user(c.from_user.id, u)
                bot.answer_callback_query(c.id, "🎉 Кейс открыт!")
                return bot.edit_message_text(
                    f"🎉 **{cname} открыт из инвентаря!**\n"
                    f"🎁 Выпало: **{won['label']}**{extra}\n\n"
                    f"🏅 Статус: **{u['status']}**\n"
                    f"⛏️ Клик: **+{fmt_num(get_click_power(u))}**\n"
                    f"💵 Баланс: **{fmt_num(u['balance'])}** токенов",
                    c.message.chat.id, c.message.message_id, parse_mode="Markdown"
                )
            txt = open_cases_bulk(u, case, qty)
            update_user(c.from_user.id, u)
            bot.answer_callback_query(c.id, f"🎉 Открыто ×{qty}!")
            return bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="Markdown")
    kb = types.InlineKeyboardMarkup()
    for i, k in enumerate(keys):
        cname = all_cases[k]["name"]
        cnt = u["owned_cases"].get(cname, 0)
        if isinstance(cnt, int) and cnt > 0:
            if cnt > 1:
                kb.row(
                    types.InlineKeyboardButton(f"Открыть {cname} (1 шт.)", callback_data=f"inv_open_{i}_1"),
                    types.InlineKeyboardButton(f"💥 Все ×{cnt}", callback_data=f"inv_open_{i}_all")
                )
            else:
                kb.add(types.InlineKeyboardButton(f"Открыть {cname} (×1)", callback_data=f"inv_open_{i}_1"))
    bot.answer_callback_query(c.id)
    bot.edit_message_text("📦 **Выберите кейс из инвентаря для открытия:**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text and any(m.text.startswith(v["name"]) for v in get_active_cases().values()))
def choose_case_action(m):
    active_c = get_active_cases()
    key = next(k for k, v in active_c.items() if m.text.startswith(v["name"]))
    u = get_user(m.from_user)
    case = active_c[key]
    if u["balance"] < case["price"]:
        return bot.send_message(m.chat.id, f"❌ Не хватает токенов! Нужно **{fmt_num(case['price'])}**.", parse_mode="Markdown", reply_markup=cases_kb())
    idx = list(active_c.keys()).index(key)
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("🎉 ×1", callback_data=f"cact_now_{idx}_1"),
        types.InlineKeyboardButton("🎉 ×5", callback_data=f"cact_now_{idx}_5"),
        types.InlineKeyboardButton("🎉 ×10", callback_data=f"cact_now_{idx}_10"),
        types.InlineKeyboardButton("🎉 ×100", callback_data=f"cact_now_{idx}_100")
    )
    kb.row(types.InlineKeyboardButton("✍️ Открыть своё число", callback_data=f"cact_custom_now_{idx}"))
    kb.row(
        types.InlineKeyboardButton("🎒 В инв. ×1", callback_data=f"cact_inv_{idx}_1"),
        types.InlineKeyboardButton("🎒 ×5", callback_data=f"cact_inv_{idx}_5"),
        types.InlineKeyboardButton("🎒 ×10", callback_data=f"cact_inv_{idx}_10"),
        types.InlineKeyboardButton("🎒 ×100", callback_data=f"cact_inv_{idx}_100")
    )
    kb.row(types.InlineKeyboardButton("✍️ В инвентарь своё число", callback_data=f"cact_custom_inv_{idx}"))
    bot.send_message(m.chat.id, f"**{case['name']}** (цена за 1 шт: **{fmt_num(case['price'])}** 💰)\nВыберите количество и действие:", parse_mode="Markdown", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("cact_"))
def handle_case_buy_action(c):
    parts = c.data.split("_")
    active_c = get_active_cases()
    keys = list(active_c.keys())
    if parts[1] == "custom":
        sub_mode, idx = parts[2], int(parts[3])
        if not (0 <= idx < len(keys)):
            return bot.answer_callback_query(c.id)
        case = active_c[keys[idx]]
        active_games[c.from_user.id] = {"game": "case_custom", "step": "case_qty", "mode": sub_mode, "case_key": keys[idx]}
        bot.answer_callback_query(c.id)
        action_name = "открыть сразу" if sub_mode == "now" else "положить в инвентарь"
        return bot.send_message(c.message.chat.id, f"✍️ Сколько **{case['name']}** вы хотите **{action_name}**? (Введите число от **1 до 10 000**):", parse_mode="Markdown")

    mode, idx = parts[1], int(parts[2])
    qty = int(parts[3]) if len(parts) > 3 else 1
    if not (0 <= idx < len(keys)):
        return bot.answer_callback_query(c.id)
    case = active_c[keys[idx]]
    u = get_user(c.from_user)
    total_price = case["price"] * qty
    if u["balance"] < total_price:
        return bot.answer_callback_query(c.id, f"❌ Не хватает токенов! Нужно {fmt_num(total_price)}", show_alert=True)
    u["balance"] -= total_price
    if mode == "inv":
        cname = case["name"]
        u["owned_cases"][cname] = u["owned_cases"].get(cname, 0) + qty
        update_user(c.from_user.id, u)
        bot.answer_callback_query(c.id, f"🎒 Добавлено ×{qty} в инвентарь!")
        return bot.edit_message_text(
            f"🎒 **{case['name']} (×{qty})** добавлен в инвентарь! (Теперь у вас: **×{u['owned_cases'][cname]}**)\n"
            f"Его можно передать через **🤝 Трейд** или открыть в профиле (**💵 Баланс**).",
            c.message.chat.id, c.message.message_id, parse_mode="Markdown"
        )
    bot.answer_callback_query(c.id, f"⏳ Открываем ×{qty}...")
    if qty == 1:
        bot.edit_message_text(f"⏳ Открываем **{case['name']}**...", c.message.chat.id, c.message.message_id, parse_mode="Markdown")
        time.sleep(0.8)
        won, extra = run_case_reward(u, case)
        add_stat(u, "cases", 1)
        update_user(c.from_user.id, u)
        return bot.edit_message_text(
            f"🎉 **{case['name']} открыт!**\n"
            f"🎁 Выпало: **{won['label']}**{extra}\n\n"
            f"🏅 Статус: **{u['status']}**\n"
            f"⛏️ Клик: **+{fmt_num(get_click_power(u))}**\n"
            f"💵 Баланс: **{fmt_num(u['balance'])}** токенов",
            c.message.chat.id, c.message.message_id, parse_mode="Markdown"
        )
    txt = open_cases_bulk(u, case, qty)
    update_user(c.from_user.id, u)
    bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="Markdown")

click_counts = {}

@bot.message_handler(func=lambda m: m.text == "⛏️ Фармилка")
def open_farm(m):
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"⛏️ **Фармилка**\n💵 Баланс: **{fmt_num(u['balance'])}** токенов\n⚡ Доход за клик: **+{fmt_num(get_click_power(u))}**", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "💰 Кликать")
def farm_click(m):
    uid = m.from_user.id
    u = get_user(uid)
    gain = get_click_power(u)
    u["balance"] += gain
    add_stat(u, "clicks", 1)
    user_cache[str(uid)] = u
    click_counts[uid] = click_counts.get(uid, 0) + 1
    if click_counts[uid] % 5 == 0:
        update_user(uid, u)
    bot.send_message(m.chat.id, f"💰 **+{fmt_num(gain)}** токенов! (Баланс: **{fmt_num(u['balance'])}**)", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "⬆️ Улучшить фармилку")
def farm_upgrade(m):
    u = get_user(m.from_user.id)
    if u["balance"] < u["cost"]:
        return bot.send_message(m.chat.id, f"❌ Не хватает токенов! Нужно **{fmt_num(u['cost'])}**, у тебя **{fmt_num(u['balance'])}**.", parse_mode="Markdown", reply_markup=farm_kb())
    u["balance"] -= u["cost"]
    gain = max(15, int(u["a"] * 0.35))
    u["a"] = 10 if u["a"] == 1 else u["a"] + gain
    u["cost"] = int(round((u["cost"] * 1.7) / 50.0) * 50)
    update_user(m.from_user.id, u)
    bot.send_message(m.chat.id, f"✅ Фармилка улучшена!\n⚡ Новый доход: **+{fmt_num(get_click_power(u))}** за клик\n⬆️ Следующее улучшение: **{fmt_num(u['cost'])}** токенов\n💵 Баланс: **{fmt_num(u['balance'])}**", parse_mode="Markdown", reply_markup=farm_kb())

@bot.message_handler(func=lambda m: m.text == "🎁 Бонус")
def daily_bonus(m):
    u = get_user(m.from_user.id)
    now = time.time()
    if now - u["last_bonus"] < 86400:
        rem = int(86400 - (now - u["last_bonus"]))
        return bot.send_message(m.chat.id, f"⏳ Следующий бонус через **{rem // 3600} ч. {(rem % 3600) // 60} мин.**", parse_mode="Markdown", reply_markup=main_menu_kb())

    p_mult = 1 + get_prestige(u)
    pool = [
        {"type": "coins", "weight": 550},
        {"type": "click", "weight": 200},
        {"type": "case", "name": "📦 Обычный кейс", "weight": 100},
        {"type": "case", "name": "💼 Бизнес-кейс", "weight": 50},
        {"type": "case", "name": "🔥 Мифический кейс", "weight": 20},
        {"type": "case", "name": "👑 Императорский кейс", "weight": 8},
        {"type": "case", "name": "🪐 Космический кейс", "weight": 2},
        {"type": "biz", "weight": 50},
        {"type": "status", "name": "🎁 Баловень Судьбы", "weight": 20},
    ]
    pick = random.choices(pool, weights=[x["weight"] for x in pool], k=1)[0]
    u["last_bonus"] = now

    if pick["type"] == "coins":
        rew = random.randint(5000, 50000) * p_mult
        u["balance"] += rew
        reward_txt = f"💰 **{fmt_num(rew)} токенов**"
    elif pick["type"] == "click":
        boost = random.randint(5, 25) * p_mult
        u["a"] += boost
        reward_txt = f"⛏️ **Буст базового клика +{fmt_num(boost)}** (теперь: +{fmt_num(get_click_power(u))})"
    elif pick["type"] == "case":
        cname = pick["name"]
        u["owned_cases"][cname] = u["owned_cases"].get(cname, 0) + 1
        reward_txt = f"📦 **Кейс в инвентарь: {cname} (×1)**"
    elif pick["type"] == "biz":
        pending, _ = get_biz_pending(u)
        if pending > 0:
            u["balance"] += pending
        lvls = get_biz_levels(u)
        lvls["cafe"] = lvls.get("cafe", 0) + 1
        u["owned_cases"]["__biz_ts__"] = int(time.time())
        reward_txt = f"🏢 **+1 уровень бизнеса «☕ Кофейня у Казино»** (теперь Ур.{lvls['cafe']})"
    elif pick["type"] == "status":
        st_name = pick["name"]
        if st_name in u["owned_statuses"]:
            comp = 500000 * p_mult
            u["balance"] += comp
            reward_txt = f"♻️ Дубликат статуса **{st_name}** — компенсация **+{fmt_num(comp)} 💰**"
        else:
            u["owned_statuses"].append(st_name)
            u["status"] = st_name
            reward_txt = f"👑 **Эксклюзивный статус: {st_name}**"

    update_user(m.from_user.id, u)
    bot.send_message(
        m.chat.id,
        f"🎁 **Ежедневный бонус открыт!**\n\n🎉 Ваша награда: {reward_txt}\n💵 Баланс: **{fmt_num(u['balance'])}** токенов",
        parse_mode="Markdown",
        reply_markup=main_menu_kb()
    )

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
        kb.add(types.InlineKeyboardButton(f"💰 Забрать {fmt_num(win)} (x{st['mult']})", callback_data="m_cashout"))
    return kb

@bot.callback_query_handler(func=lambda c: c.data.startswith("m_"))
def handle_mines_cb(c):
    with db_lock:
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
            add_stat(u, "casino_wins", 1)
            update_user(uid, u)
            active_games.pop(uid, None)
            bot.answer_callback_query(c.id, f"💰 Забрано +{fmt_num(win)}!")
            bot.edit_message_text(f"💰 **Вы забрали выигрыш: +{fmt_num(win)}** (x{st['mult']})!\n💵 Баланс: **{fmt_num(u['balance'])}**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st, reveal=True))
            return bot.send_message(c.message.chat.id, "Хотите сыграть ещё раз?", reply_markup=replay_kb("💣 Сапёр"))

        idx = int(c.data.split("_")[2])
        if idx in st["opened"]:
            return bot.answer_callback_query(c.id)

        if idx in st["bombs"]:
            active_games.pop(uid, None)
            bot.answer_callback_query(c.id, "💥 БАБАХ!")
            bot.edit_message_text(f"💥 **БАБАХ! Вы попали на мину!**\nСтавка **{fmt_num(st['bet'])}** сгорела.", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st, reveal=True))
            return bot.send_message(c.message.chat.id, "Хотите сыграть ещё раз?", reply_markup=replay_kb("💣 Сапёр"))

        st["opened"].add(idx)
        safe_left = 25 - st["bomb_count"] - (len(st["opened"]) - 1)
        total_left = 25 - (len(st["opened"]) - 1)
        st["mult"] = round(st["mult"] * (total_left / safe_left) * 0.97, 2)
        bot.answer_callback_query(c.id, f"💎 Чисто! x{st['mult']}")

        if len(st["opened"]) == 25 - st["bomb_count"]:
            win = int(st["bet"] * st["mult"])
            u["balance"] += win
            add_stat(u, "casino_wins", 1)
            update_user(uid, u)
            active_games.pop(uid, None)
            bot.edit_message_text(f"🏆 **ПОЛНАЯ ЗАЧИСТКА!** Выигрыш: **+{fmt_num(win)}** (x{st['mult']})!", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st, reveal=True))
            return bot.send_message(c.message.chat.id, "Хотите сыграть ещё раз?", reply_markup=replay_kb("💣 Сапёр"))

        bot.edit_message_text(
            f"💣 **Сапёр 5×5** | Бомб: **{st['bomb_count']}**\n"
            f"Ставка: **{fmt_num(st['bet'])}** | Множитель: **x{st['mult']}**",
            c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mines_kb(st)
        )

@bot.message_handler(func=lambda m: m.text in ("🎰 Казино", "🎰 Другая игра"))
def open_casino(m):
    active_games.pop(m.from_user.id, None)
    u = get_user(m.from_user.id)
    bot.send_message(m.chat.id, f"🎰 Казино | Баланс: **{fmt_num(u['balance'])}** токенов\nВыберите игру:", parse_mode="Markdown", reply_markup=casino_kb())

@bot.message_handler(func=lambda m: m.text in ("🎯 Границы x25", "💣 Сапёр", "🎲 Кости", "🎡 Рулетка") or (m.text and m.text.startswith("🔄 Сыграть снова: ")))
def select_game(m):
    game_name = m.text.replace("🔄 Сыграть снова: ", "", 1) if m.text.startswith("🔄 Сыграть снова: ") else m.text
    if game_name not in ("🎯 Границы x25", "💣 Сапёр", "🎲 Кости", "🎡 Рулетка"):
        return
    u = get_user(m.from_user.id)
    if u["balance"] <= 0:
        return bot.send_message(m.chat.id, "❌ У тебя 0 токенов! Иди в фармилку ⛏️", reply_markup=main_menu_kb())
    active_games[m.from_user.id] = {"game": game_name, "step": "bet"}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(str(u["balance"]))
    kb.row("🔙 В меню")
    bot.send_message(m.chat.id, f"🎮 **{game_name}** | Баланс: **{fmt_num(u['balance'])}**\nВведите ставку:", parse_mode="Markdown", reply_markup=kb)


@bot.message_handler(func=lambda m: True)
def handle_steps(m):
    with db_lock:
        uid = m.from_user.id
        u = get_user(uid)
        if uid not in active_games:
            return bot.send_message(m.chat.id, "🤔 Пользуйся кнопками меню:", reply_markup=main_menu_kb())
        st = active_games[uid]
        game = st["game"]

        if st["step"] == "bank_amount":
            active_games.pop(uid, None)
            if not m.text.isdigit() or int(m.text) < 1000 or int(m.text) > u["balance"]:
                return bot.send_message(m.chat.id, f"⚠️ Неверная сумма! Минимум **1 000**, доступно: **{fmt_num(u['balance'])}** 💰", parse_mode="Markdown", reply_markup=main_menu_kb())
            amt = int(m.text)
            u["balance"] -= amt
            u["owned_cases"]["__bank__"] = {
                "amount": amt,
                "rate": st["rate"],
                "end_ts": int(time.time() + st["hours"] * 3600)
            }
            update_user(uid, u)
            bot.send_message(m.chat.id, f"✅ Вклад на **{fmt_num(amt)}** 💰 открыт на **{st['hours']} ч.** (+{int(st['rate'] * 100)}%)!", parse_mode="Markdown", reply_markup=main_menu_kb())
            txt, kb = bank_menu_data(u)
            try:
                bot.edit_message_text(txt, m.chat.id, st["msg_id"], parse_mode="Markdown", reply_markup=kb)
            except Exception:
                pass
            return

        if st["step"] == "duel_target":
            target_id = find_target_id(m.text)
            if not target_id or target_id == str(uid):
                active_games.pop(uid, None)
                return bot.send_message(m.chat.id, "❌ Игрок не найден или указан свой @username!", reply_markup=main_menu_kb())
            st.update({"step": "duel_bet", "to_id": target_id})
            return bot.send_message(m.chat.id, f"⚔️ Вызов для {user_tag(target_id)}!\nВведите сумму ставки (Баланс: **{fmt_num(u['balance'])}** 💰):", parse_mode="Markdown")

        if st["step"] == "duel_bet":
            if not m.text.isdigit() or int(m.text) <= 0 or int(m.text) > u["balance"]:
                active_games.pop(uid, None)
                return bot.send_message(m.chat.id, f"❌ Неверная ставка! Баланс: **{fmt_num(u['balance'])}** 💰", parse_mode="Markdown", reply_markup=main_menu_kb())
            bet = int(m.text)
            st.update({"step": "duel_mode", "bet": bet})
            kb = types.InlineKeyboardMarkup()
            kb.row(
                types.InlineKeyboardButton("🎲 Кости", callback_data="dl_mode_dice"),
                types.InlineKeyboardButton("✊✌️✋ КНБ", callback_data="dl_mode_rps")
            )
            bot.send_message(m.chat.id, "👇 Выберите режим боя:", reply_markup=main_menu_kb())
            return bot.send_message(m.chat.id, f"⚔️ Дуэль с {user_tag(st['to_id'])} на **{fmt_num(bet)}** 💰\nВыберите игру:", parse_mode="Markdown", reply_markup=kb)

        if st["step"] == "case_qty":
            active_games.pop(uid, None)
            if not m.text.isdigit() or not (1 <= int(m.text) <= 10000):
                return bot.send_message(m.chat.id, "⚠️ Введите число от **1 до 10 000**!", parse_mode="Markdown", reply_markup=cases_kb())
            qty = int(m.text)
            all_c = dict(CASES)
            all_c.update(EVENT_CASES)
            case = all_c.get(st["case_key"])
            if not case:
                return bot.send_message(m.chat.id, "❌ Кейс не найден.", reply_markup=cases_kb())
            total_price = case["price"] * qty
            if u["balance"] < total_price:
                return bot.send_message(m.chat.id, f"❌ Недостаточно токенов! Нужно **{fmt_num(total_price)}**, у вас **{fmt_num(u['balance'])}**.", parse_mode="Markdown", reply_markup=cases_kb())
            u["balance"] -= total_price
            if st["mode"] == "inv":
                cname = case["name"]
                u["owned_cases"][cname] = u["owned_cases"].get(cname, 0) + qty
                update_user(uid, u)
                return bot.send_message(m.chat.id, f"🎒 **{cname} (×{qty})** добавлен в инвентарь! (Теперь у вас: **×{u['owned_cases'][cname]}**)", parse_mode="Markdown", reply_markup=cases_kb())
            if qty == 1:
                won, extra = run_case_reward(u, case)
                add_stat(u, "cases", 1)
                update_user(uid, u)
                return bot.send_message(m.chat.id, f"🎉 **{case['name']} открыт!**\n🎁 Выпало: **{won['label']}**{extra}\n\n🏅 Статус: **{u['status']}** | ⛏️ Клик: **+{fmt_num(get_click_power(u))}**\n💵 Баланс: **{fmt_num(u['balance'])}** токенов", parse_mode="Markdown", reply_markup=cases_kb())
            txt = open_cases_bulk(u, case, qty)
            update_user(uid, u)
            return bot.send_message(m.chat.id, txt, parse_mode="Markdown", reply_markup=cases_kb())

        if st["step"] == "enter_trade_id":
            active_games.pop(uid, None)
            sender_id = str(uid)
            target_id = find_target_id(m.text)
            if not target_id or target_id == sender_id:
                return bot.send_message(m.chat.id, "❌ Игрок не найден или указан свой ник/ID!", reply_markup=main_menu_kb())
            tid = f"{sender_id}_{int(time.time())}"
            tr = {"id": tid, "from_id": sender_id, "to_id": target_id, "lot1": empty_lot(), "lot2": empty_lot(), "state": "edit1", "editor": sender_id}
            active_trades[tid] = tr
            bot.send_message(m.chat.id, "👇 Настройте предложение:", reply_markup=main_menu_kb())
            return bot.send_message(m.chat.id, trade_summary_text(tr, sender_id), parse_mode="Markdown", reply_markup=trade_setup_kb(False))
        if st["step"] in ("trade_case_qty", "trade_coins", "trade_click"):
            active_games.pop(uid, None)
            _, tr = find_user_editing_trade(str(uid))
            if not tr:
                return bot.send_message(m.chat.id, "❌ Редактор трейда уже закрыт.", reply_markup=main_menu_kb())
            is_counter = (tr["state"] == "edit2")
            lot = tr["lot2"] if is_counter else tr["lot1"]

            if st["step"] == "trade_case_qty":
                cname = st["cname"]
                avail = u["owned_cases"].get(cname, 0)
                if not m.text.isdigit() or int(m.text) < 0 or int(m.text) > avail:
                    return bot.send_message(m.chat.id, f"⚠️ Неверное число! Доступно **{cname}**: **{avail}**.", parse_mode="Markdown")
                qty = int(m.text)
                if qty == 0:
                    lot["cases"].pop(cname, None)
                else:
                    lot["cases"][cname] = qty
                bot.send_message(m.chat.id, f"✅ В трейде: **{cname} ×{qty}**!")
            elif st["step"] == "trade_coins":
                if not m.text.isdigit() or int(m.text) < 0 or int(m.text) > u["balance"]:
                    return bot.send_message(m.chat.id, f"⚠️ Неверная сумма! Доступно: **{fmt_num(u['balance'])}**.", parse_mode="Markdown")
                lot["coins"] = int(m.text)
                bot.send_message(m.chat.id, f"✅ Сумма **{fmt_num(lot['coins'])}** 💰 установлена!")
            elif st["step"] == "trade_click":
                max_give = u["a"] - 1
                if not m.text.isdigit() or int(m.text) < 0 or int(m.text) > max_give:
                    return bot.send_message(m.chat.id, f"⚠️ Неверное число! Максимум: **{fmt_num(max_give)}**.", parse_mode="Markdown")
                lot["click"] = int(m.text)
                bot.send_message(m.chat.id, f"✅ Добавлено **+{fmt_num(lot['click'])}** ⛏️ к клику!")

            try:
                bot.edit_message_text(trade_summary_text(tr, str(uid)), m.chat.id, st["msg_id"], parse_mode="Markdown", reply_markup=trade_setup_kb(is_counter))
            except Exception:
                bot.send_message(m.chat.id, trade_summary_text(tr, str(uid)), parse_mode="Markdown", reply_markup=trade_setup_kb(is_counter))
            return

        if st["step"] == "enter_promo":
            active_games.pop(uid, None)
            code = m.text.strip().upper()
            if code.startswith("__"):
                return bot.send_message(m.chat.id, "❌ Промокод не найден!", reply_markup=main_menu_kb())
            used = u["owned_cases"].get("__used_promos__", [])
            if not isinstance(used, list):
                used = []
            if code in used:
                return bot.send_message(m.chat.id, "⚠️ Вы уже активировали этот промокод!", reply_markup=main_menu_kb())
            res = supabase.table("promos").select("*").eq("code", code).execute()
            if not res.data or res.data[0]["uses_left"] <= 0:
                return bot.send_message(m.chat.id, "❌ Промокод не найден или закончился!", reply_markup=main_menu_kb())
            promo = res.data[0]
            used.append(code)
            u["owned_cases"]["__used_promos__"] = used
            u["balance"] += promo["reward"]
            update_user(uid, u)
            supabase.table("promos").update({"uses_left": promo["uses_left"] - 1}).eq("code", code).execute()
            return bot.send_message(m.chat.id, f"🎉 Промокод **`{code}`** активирован! **+{fmt_num(promo['reward'])}** 💰", parse_mode="Markdown", reply_markup=main_menu_kb())
        if st["step"] == "bet":
            if not m.text.isdigit():
                return bot.send_message(m.chat.id, "⚠️ Введи ставку цифрами!")
            bet = int(m.text)
            if bet <= 0 or bet > u["balance"]:
                return bot.send_message(m.chat.id, f"❌ Неверная ставка! Баланс: {fmt_num(u['balance'])}")
            u["balance"] -= bet
            update_user(uid, u)
            st["bet"] = bet
            if game == "🎯 Границы x25":
                st.update({"step": "bounds_guess", "secret": random.randint(1, 100), "min": 1, "max": 100, "mult": 25.0})
                bot.send_message(m.chat.id, "🔢 Загадано от **1 до 100** (x25). Введи число:", parse_mode="Markdown", reply_markup=types.ReplyKeyboardRemove())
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
                f"Ставка: **{fmt_num(st['bet'])}** | Множитель: **x1.0**",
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
                add_stat(u, "casino_wins", 1)
                update_user(uid, u)
                active_games.pop(uid, None)
                return bot.send_message(m.chat.id, f"🔥 **ПОПАДАНИЕ!** Число: {sec}\n💰 Выигрыш: **+{fmt_num(win)}** (x{st['mult']})\n💵 Баланс: {fmt_num(u['balance'])}", parse_mode="Markdown", reply_markup=replay_kb("🎯 Границы x25"))
            if g < st["min"] or g > st["max"]:
                st["mult"] = round(st["mult"] * 0.25, 1)
                if st["mult"] < 1.0:
                    active_games.pop(uid, None)
                    bot.send_message(m.chat.id, f"🤦‍♂️ Мимо границ {st['min']}-{st['max']}! Проигрыш. Было: {sec}", reply_markup=replay_kb("🎯 Границы x25"))
                else:
                    bot.send_message(m.chat.id, f"🤦‍♂️ Мимо границ **{st['min']}-{st['max']}**! Штраф до **x{st['mult']}**. Введи число:", parse_mode="Markdown")
            else:
                if g < sec:
                    st["min"] = g + 1
                    d = "⬆️ БОЛЬШЕ"
                else:
                    st["max"] = g - 1
                    d = "⬇️ МЕНЬШЕ"
                st["mult"] = round(st["mult"] / 2.3, 1)
                if st["mult"] < 1.0:
                    active_games.pop(uid, None)
                    bot.send_message(m.chat.id, f"💀 Икс упал ниже x1! Было загадано: **{sec}**", parse_mode="Markdown", reply_markup=replay_kb("🎯 Границы x25"))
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
                add_stat(u, "casino_wins", 1)
                update_user(uid, u)
                bot.send_message(m.chat.id, f"🎲 Выпало **{dice}**! Выигрыш: **+{fmt_num(win)}**!", parse_mode="Markdown", reply_markup=replay_kb("🎲 Кости"))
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
                add_stat(u, "casino_wins", 1)
                update_user(uid, u)
                bot.send_message(m.chat.id, f"🎡 Выпал {res}! Выигрыш: **+{fmt_num(win)}**!", parse_mode="Markdown", reply_markup=replay_kb("🎡 Рулетка"))
            else:
                bot.send_message(m.chat.id, f"🎡 Выпал {res}. Проигрыш!", parse_mode="Markdown", reply_markup=replay_kb("🎡 Рулетка"))
            return

if __name__ == "__main__":
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=10)
        except Exception as e:
            print("Polling error:", e)
            time.sleep(3)
