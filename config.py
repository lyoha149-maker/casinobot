import os

TOKEN = os.environ.get("TOKEN", "")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
PORT = int(os.environ.get("PORT", 8080))

ADMIN_ID = 6962796379
TESTER_ID = 1497490403
TESTER_IDS = {ADMIN_ID, TESTER_ID}
RONALDO_ID = 8610758825 

SOULBOUND_STATUSES = {
    "👶 Новичок", "👑 Директор Казино", "🛠 Тестировщик", "🐐 Роналду",
    "🏛 Основатель Эпохи", "👑 Миллиардер Старой Школы",
    "💎 Титан Прошлой Эры", "🌌 Легенда Славы"
}


RELEASE_V2_DEFAULT = False
MAX_SAFE_INT = 9_000_000_000_000_000_000


NO_FEE_STATUSES = {
    "🐉 Император Вегаса", "🌌 Призрак Казино", "♾️ Хранитель Фортуны",
    "🔥 Феникс", "🐉 Повелитель Азарта", "⚔️ Владыка Трона",
    "👑 Император Азарта", "☄️ Космический Скиталец", "🛸 Властелин Галактики",
    "💎 Бриллиантовый Барон", "👑 Повелитель Триллионов", "⚡ Зевс Азарта",
    "🔱 Бог Олимпа", "⚛️ Повелитель Квантов", "🕳️ Повелитель Сингулярности",
    "🌌 Архитектор Вселенной", "♾️ Абсолют Вечности", "👾 Сбой Системы",
    "📟 Архитектор Кода", "🌌 Ошибка Матрицы", "🃏 Легенда Вегаса",
    "🌋 Титан Фармилки", "🛸 Хранитель Сундуков", "🩸 Непобедимый Дуэлянт",
    "🏦 Олигарх Сервера", "🌟 Феникс Престижа", "👑 Коллекционер Титулов",
}

SHOP_STATUSES = [
    {"name": "🥉 Бронза", "price": 500},
    {"name": "🥈 Серебро", "price": 1_500},
    {"name": "🥇 Золото", "price": 5_000},
    {"name": "💎 Мажор", "price": 15_000},
    {"name": "👑 Король Казино", "price": 50_000},
    {"name": "💼 Олигарх", "price": 500_000},
    {"name": "🚀 Магнат Сити", "price": 5_000_000},
    {"name": "💠 Миллиардер", "price": 100_000_000},
    {"name": "🌌 Властелин Вселенной", "price": 1_000_000_000},
    {"name": "♾️ Абсолют Казино", "price": 25_000_000_000},
    {"name": "⚡ Повелитель Эфира", "price": 250_000_000_000},
    {"name": "🔮 Хранитель Галактик", "price": 2_500_000_000_000},
    {"name": "👑 Император Триллионов", "price": 25_000_000_000_000},
    {"name": "🌟 Сверхразум Казино", "price": 250_000_000_000_000},
]
CASES = {
    "basic": {
        "name": "📦 Обычный кейс", "short": "📦 Обычный", "price": 400,
        "rewards": [
            {"label": "150 токенов", "type": "coins", "value": 150, "weight": 58},
            {"label": "650 токенов", "type": "coins", "value": 650, "weight": 33},
            {"label": "⛏️ Буст клика (+1)", "type": "click", "value": 1, "weight": 5},
            {"label": "🎲 Игрок Удачи", "type": "status", "value": "🎲 Игрок Удачи", "weight": 2.5},
            {"label": "🍀 Везунчик", "type": "status", "value": "🍀 Везунчик", "weight": 1.5},
        ],
    },
    "business": {
        "name": "💼 Бизнес-кейс", "short": "💼 Бизнес", "price": 3_000,
        "rewards": [
            {"label": "1 200 токенов", "type": "coins", "value": 1_200, "weight": 57},
            {"label": "5 200 токенов", "type": "coins", "value": 5_200, "weight": 33},
            {"label": "⛏️ Буст клика (+3)", "type": "click", "value": 3, "weight": 5},
            {"label": "💼 Магнат", "type": "status", "value": "💼 Магнат", "weight": 3},
            {"label": "🎩 Акула бизнеса", "type": "status", "value": "🎩 Акула бизнеса", "weight": 2},
        ],
    },
    "mythic": {
        "name": "🔥 Мифический кейс", "short": "🔥 Миф", "price": 20_000,
        "rewards": [
            {"label": "8 000 токенов", "type": "coins", "value": 8_000, "weight": 59},
            {"label": "36 000 токенов", "type": "coins", "value": 36_000, "weight": 33},
            {"label": "⛏️ Буст клика (+10)", "type": "click", "value": 10, "weight": 5},
            {"label": "🔥 Феникс", "type": "status", "value": "🔥 Феникс", "weight": 2},
            {"label": "🐉 Повелитель Азарта", "type": "status", "value": "🐉 Повелитель Азарта", "weight": 1},
        ],
    },
    "imperial": {
        "name": "👑 Императорский кейс", "short": "👑 Император", "price": 75_000,
        "rewards": [
            {"label": "30 000 токенов", "type": "coins", "value": 30_000, "weight": 60},
            {"label": "135 000 токенов", "type": "coins", "value": 135_000, "weight": 33},
            {"label": "⛏️ Буст клика (+30)", "type": "click", "value": 30, "weight": 5},
            {"label": "⚔️ Владыка Трона", "type": "status", "value": "⚔️ Владыка Трона", "weight": 1.3},
            {"label": "👑 Император Азарта", "type": "status", "value": "👑 Император Азарта", "weight": 0.7},
        ],
    },
    "cosmic": {
        "name": "🪐 Космический кейс", "short": "🪐 Космос", "price": 250_000,
        "rewards": [
            {"label": "100 000 токенов", "type": "coins", "value": 100_000, "weight": 60.8},
            {"label": "450 000 токенов", "type": "coins", "value": 450_000, "weight": 33},
            {"label": "⛏️ Буст клика (+80)", "type": "click", "value": 80, "weight": 5},
            {"label": "☄️ Космический Скиталец", "type": "status", "value": "☄️ Космический Скиталец", "weight": 0.8},
            {"label": "🛸 Властелин Галактики", "type": "status", "value": "🛸 Властелин Галактики", "weight": 0.4},
        ],
    },
    "statuses": {
        "name": "👑 Кейс Статусов", "short": "👑 Статусы", "price": 2_500_000,
        "rewards": [
            {"label": "🎲 Шулер", "type": "status", "value": "🎲 Шулер", "weight": 22.5},
            {"label": "🃏 Картёжник", "type": "status", "value": "🃏 Картёжник", "weight": 22.5},
            {"label": "💎 Крупье Люкс", "type": "status", "value": "💎 Крупье Люкс", "weight": 15.0},
            {"label": "🎩 Барон Фишек", "type": "status", "value": "🎩 Барон Фишек", "weight": 15.0},
            {"label": "🔥 Повелитель Ставок", "type": "status", "value": "🔥 Повелитель Ставок", "weight": 9.0},
            {"label": "⚡ Мастер Блэкджека", "type": "status", "value": "⚡ Мастер Блэкджека", "weight": 9.0},
            {"label": "🐉 Император Вегаса", "type": "status", "value": "🐉 Император Вегаса", "weight": 5.5},
            {"label": "🌌 Призрак Казино", "type": "status", "value": "🌌 Призрак Казино", "weight": 1.0},
            {"label": "♾️ Хранитель Фортуны", "type": "status", "value": "♾️ Хранитель Фортуны", "weight": 0.5},
        ],
    },
    "diamond": {
        "name": "💎 Бриллиантовый кейс", "short": "💎 Алмаз", "price": 50_000_000,
        "rewards": [
            {"label": "20M токенов", "type": "coins", "value": 20_000_000, "weight": 60},
            {"label": "90M токенов", "type": "coins", "value": 90_000_000, "weight": 33},
            {"label": "⛏️ Буст клика (+1 500)", "type": "click", "value": 1_500, "weight": 5},
            {"label": "💎 Бриллиантовый Барон", "type": "status", "value": "💎 Бриллиантовый Барон", "weight": 1.4},
            {"label": "👑 Повелитель Триллионов", "type": "status", "value": "👑 Повелитель Триллионов", "weight": 0.6},
        ],
    },
    "olympic": {
        "name": "🔱 Олимпийский кейс", "short": "🔱 Олимп", "price": 1_000_000_000,
        "rewards": [
            {"label": "400M токенов", "type": "coins", "value": 400_000_000, "weight": 60.5},
            {"label": "1.8B токенов", "type": "coins", "value": 1_800_000_000, "weight": 33},
            {"label": "⛏️ Буст клика (+12 000)", "type": "click", "value": 12_000, "weight": 5},
            {"label": "⚡ Зевс Азарта", "type": "status", "value": "⚡ Зевс Азарта", "weight": 1.1},
            {"label": "🔱 Бог Олимпа", "type": "status", "value": "🔱 Бог Олимпа", "weight": 0.4},
        ],
    },
    "quantum": {
        "name": "⚛️ Квантовый кейс", "short": "⚛️ Квантовый", "price": 25_000_000_000,
        "rewards": [
            {"label": "10B токенов", "type": "coins", "value": 10_000_000_000, "weight": 61},
            {"label": "45B токенов", "type": "coins", "value": 45_000_000_000, "weight": 33},
            {"label": "⛏️ Буст клика (+80 000)", "type": "click", "value": 80_000, "weight": 4.5},
            {"label": "⚛️ Повелитель Квантов", "type": "status", "value": "⚛️ Повелитель Квантов", "weight": 1.0},
            {"label": "🕳️ Повелитель Сингулярности", "type": "status", "value": "🕳️ Повелитель Сингулярности", "weight": 0.5},
        ],
    },
    "universe": {
        "name": "🌌 Вселенский кейс", "short": "🌌 Мир", "price": 500_000_000_000,
        "rewards": [
            {"label": "200B токенов", "type": "coins", "value": 200_000_000_000, "weight": 61.5},
            {"label": "900B токенов", "type": "coins", "value": 900_000_000_000, "weight": 33},
            {"label": "⛏️ Буст клика (+500 000)", "type": "click", "value": 500_000, "weight": 4.2},
            {"label": "🌌 Архитектор Вселенной", "type": "status", "value": "🌌 Архитектор Вселенной", "weight": 0.9},
            {"label": "♾️ Абсолют Вечности", "type": "status", "value": "♾️ Абсолют Вечности", "weight": 0.4},
        ],
    },
}

EVENT_CASES = {
    "matrix": {
        "name": "🌌 Ивент-кейс Матрицы", "short": "🌌 Матрица", "price": 500,
        "rewards": [
            {"label": "250 токенов", "type": "coins", "value": 250, "weight": 5300},
            {"label": "850 токенов", "type": "coins", "value": 850, "weight": 4300},
            {"label": "⛏️ Буст клика (+1)", "type": "click", "value": 1, "weight": 200},
            {"label": "👾 Сбой Системы", "type": "status", "value": "👾 Сбой Системы", "weight": 179},
            {"label": "📟 Архитектор Кода", "type": "status", "value": "📟 Архитектор Кода", "weight": 20},
            {"label": "🌌 Ошибка Матрицы", "type": "status", "value": "🌌 Ошибка Матрицы", "weight": 1},
        ],
    },
}

BUSINESSES = [
    {"id": "cafe", "name": "☕ Кофейня у Казино", "short": "☕ Кофейня", "base_price": 10_000_000, "base_inc": 1_200_000},
    {"id": "cars", "name": "🏎️ Автосалон Люкс", "short": "🏎️ Автосалон", "base_price": 100_000_000, "base_inc": 14_000_000},
    {"id": "bank", "name": "🏦 Подпольный Банк", "short": "🏦 Банк", "base_price": 1_000_000_000, "base_inc": 160_000_000},
    {"id": "mars", "name": "🛰️ Космопорт Марс", "short": "🛰️ Марс", "base_price": 25_000_000_000, "base_inc": 4_500_000_000},
    {"id": "reactor", "name": "⚛️ Термоядерный Реактор", "short": "⚛️ Реактор", "base_price": 500_000_000_000, "base_inc": 100_000_000_000},
    {"id": "asteroid", "name": "🪐 Добыча Астероидов", "short": "🪐 Астероид", "base_price": 10_000_000_000_000, "base_inc": 2_200_000_000_000},
    {"id": "dyson", "name": "☀️ Сфера Дайсона", "short": "☀️ Сфера", "base_price": 250_000_000_000_000, "base_inc": 60_000_000_000_000},
    {"id": "galaxy", "name": "🌌 Галактический Синдикат", "short": "🌌 Галактика", "base_price": 5_000_000_000_000_000, "base_inc": 1_300_000_000_000_000},
]

FAME_TIERS = [
    {"lvl": 1, "name": "🌍 Земная Слава I", "icon": "🌍", "click_pct": 50, "biz_pct": 0, "bank_pct": 0, "cost": 50_000_000},
    {"lvl": 2, "name": "🌍 Земная Слава II", "icon": "🌍", "click_pct": 100, "biz_pct": 0, "bank_pct": 0, "cost": 150_000_000},
    {"lvl": 3, "name": "🌍 Земная Слава III", "icon": "🌍", "click_pct": 150, "biz_pct": 0, "bank_pct": 0, "cost": 400_000_000},
    {"lvl": 4, "name": "🌙 Лунная Слава I", "icon": "🌙", "click_pct": 200, "biz_pct": 5, "bank_pct": 0, "cost": 1_000_000_000},
    {"lvl": 5, "name": "🌙 Лунная Слава II", "icon": "🌙", "click_pct": 250, "biz_pct": 5, "bank_pct": 0, "cost": 2_500_000_000},
    {"lvl": 6, "name": "🌙 Лунная Слава III", "icon": "🌙", "click_pct": 300, "biz_pct": 5, "bank_pct": 0, "cost": 6_000_000_000},
    {"lvl": 7, "name": "🔴 Марсианская Слава I", "icon": "🔴", "click_pct": 350, "biz_pct": 10, "bank_pct": 0, "cost": 15_000_000_000},
    {"lvl": 8, "name": "🔴 Марсианская Слава II", "icon": "🔴", "click_pct": 400, "biz_pct": 10, "bank_pct": 0, "cost": 35_000_000_000},
    {"lvl": 9, "name": "🔴 Марсианская Слава III", "icon": "🔴", "click_pct": 450, "biz_pct": 10, "bank_pct": 0, "cost": 80_000_000_000},
    {"lvl": 10, "name": "🪐 Сатурнианская Слава I", "icon": "🪐", "click_pct": 500, "biz_pct": 10, "bank_pct": 5, "cost": 200_000_000_000},
    {"lvl": 11, "name": "🪐 Сатурнианская Слава II", "icon": "🪐", "click_pct": 550, "biz_pct": 10, "bank_pct": 5, "cost": 500_000_000_000},
    {"lvl": 12, "name": "🪐 Сатурнианская Слава III", "icon": "🪐", "click_pct": 600, "biz_pct": 10, "bank_pct": 5, "cost": 1_200_000_000_000},
    {"lvl": 13, "name": "☀️ Солнечная Слава I", "icon": "☀️", "click_pct": 700, "biz_pct": 15, "bank_pct": 5, "cost": 3_000_000_000_000},
    {"lvl": 14, "name": "☀️ Солнечная Слава II", "icon": "☀️", "click_pct": 800, "biz_pct": 15, "bank_pct": 5, "cost": 7_500_000_000_000},
    {"lvl": 15, "name": "☀️ Солнечная Слава III", "icon": "☀️", "click_pct": 900, "biz_pct": 15, "bank_pct": 5, "cost": 18_000_000_000_000},
    {"lvl": 16, "name": "☄️ Метеоритная Слава I", "icon": "☄️", "click_pct": 1000, "biz_pct": 15, "bank_pct": 10, "cost": 45_000_000_000_000},
    {"lvl": 17, "name": "☄️ Метеоритная Слава II", "icon": "☄️", "click_pct": 1150, "biz_pct": 15, "bank_pct": 10, "cost": 110_000_000_000_000},
    {"lvl": 18, "name": "☄️ Метеоритная Слава III", "icon": "☄️", "click_pct": 1300, "biz_pct": 15, "bank_pct": 10, "cost": 250_000_000_000_000},
    {"lvl": 19, "name": "👽 Инопланетная Слава I", "icon": "👽", "click_pct": 1500, "biz_pct": 25, "bank_pct": 10, "cost": 600_000_000_000_000},
    {"lvl": 20, "name": "👽 Инопланетная Слава II", "icon": "👽", "click_pct": 1750, "biz_pct": 25, "bank_pct": 10, "cost": 1_500_000_000_000_000},
    {"lvl": 21, "name": "👽 Инопланетная Слава III", "icon": "👽", "click_pct": 2000, "biz_pct": 25, "bank_pct": 10, "cost": 4_000_000_000_000_000},
    {"lvl": 22, "name": "🌌 Абсолютная Слава I", "icon": "🌌", "click_pct": 2500, "biz_pct": 30, "bank_pct": 15, "cost": 10_000_000_000_000_000},
    {"lvl": 23, "name": "🌌 Абсолютная Слава II", "icon": "🌌", "click_pct": 3000, "biz_pct": 35, "bank_pct": 15, "cost": 25_000_000_000_000_000},
    {"lvl": 24, "name": "🌌 Абсолютная Слава III", "icon": "🌌", "click_pct": 3500, "biz_pct": 40, "bank_pct": 20, "cost": 75_000_000_000_000_000},
]

ACHIEVEMENTS = [
    {"id": "clk_50", "name": "👆 Разминка пальцев", "desc": "Сделать 50 кликов", "stat": "clicks", "goal": 50, "rtype": "coins", "rval": 2_500, "rlabel": "2.5K 💰"},
    {"id": "clk_250", "name": "⛏️ Уверенный шахтёр", "desc": "Сделать 250 кликов", "stat": "clicks", "goal": 250, "rtype": "click", "rval": 10, "rlabel": "+10 к клику"},
    {"id": "clk_1000", "name": "⚒️ Стахановец", "desc": "Сделать 1 000 кликов", "stat": "clicks", "goal": 1_000, "rtype": "click", "rval": 35, "rlabel": "+35 к клику"},
    {"id": "clk_5000", "name": "🦾 Киборг-кликер", "desc": "Сделать 5 000 кликов", "stat": "clicks", "goal": 5_000, "rtype": "status", "rval": "🦾 Киборг-кликер", "rlabel": "Титул 🦾 Киборг-кликер"},
    {"id": "clk_15000", "name": "⚡ Громовержец кликов", "desc": "Сделать 15 000 кликов", "stat": "clicks", "goal": 15_000, "rtype": "click", "rval": 500, "rlabel": "+500 к клику"},
    {"id": "clk_50000", "name": "🌋 Титан Фармилки", "desc": "Сделать 50 000 кликов", "stat": "clicks", "goal": 50_000, "rtype": "status", "rval": "🌋 Титан Фармилки", "rlabel": "Титул 🌋 Титан Фармилки"},
    {"id": "cs_5", "name": "📦 Любопытный новичок", "desc": "Открыть 5 кейсов", "stat": "cases", "goal": 5, "rtype": "case", "rval": "📦 Обычный кейс", "rlabel": "📦 Обычный кейс"},
    {"id": "cs_25", "name": "🎁 Открыватель коробок", "desc": "Открыть 25 кейсов", "stat": "cases", "goal": 25, "rtype": "case", "rval": "💼 Бизнес-кейс", "rlabel": "💼 Бизнес-кейс"},
    {"id": "cs_100", "name": "🔥 Охотник за лутом", "desc": "Открыть 100 кейсов", "stat": "cases", "goal": 100, "rtype": "case", "rval": "🔥 Мифический кейс", "rlabel": "🔥 Мифический кейс"},
    {"id": "cs_500", "name": "👑 Кейс-магнат", "desc": "Открыть 500 кейсов", "stat": "cases", "goal": 500, "rtype": "case", "rval": "👑 Императорский кейс", "rlabel": "👑 Императорский кейс"},
    {"id": "cs_2500", "name": "🪐 Покоритель сундуков", "desc": "Открыть 2 500 кейсов", "stat": "cases", "goal": 2_500, "rtype": "case", "rval": "👑 Кейс Статусов", "rlabel": "👑 Кейс Статусов"},
    {"id": "cs_10000", "name": "🛸 Хранитель Сундуков", "desc": "Открыть 10 000 кейсов", "stat": "cases", "goal": 10_000, "rtype": "status", "rval": "🛸 Хранитель Сундуков", "rlabel": "Титул 🛸 Хранитель Сундуков"},
    {"id": "cas_5", "name": "🎲 Новичок за столом", "desc": "Выиграть 5 раз в казино", "stat": "casino_wins", "goal": 5, "rtype": "coins", "rval": 10_000, "rlabel": "10K 💰"},
    {"id": "cas_25", "name": "🎰 Завсегдатай казино", "desc": "Выиграть 25 раз в казино", "stat": "casino_wins", "goal": 25, "rtype": "coins", "rval": 75_000, "rlabel": "75K 💰"},
    {"id": "cas_100", "name": "🍀 Сын Фортуны", "desc": "Выиграть 100 раз в казино", "stat": "casino_wins", "goal": 100, "rtype": "case", "rval": "🪐 Космический кейс", "rlabel": "🪐 Космический кейс"},
    {"id": "cas_300", "name": "🃏 Легенда Вегаса", "desc": "Выиграть 300 раз в казино", "stat": "casino_wins", "goal": 300, "rtype": "status", "rval": "🃏 Легенда Вегаса", "rlabel": "Титул 🃏 Легенда Вегаса"},
    {"id": "duel_1", "name": "⚔️ Первая кровь", "desc": "Победить в 1 PvP-дуэли", "stat": "duel_wins", "goal": 1, "rtype": "coins", "rval": 15_000, "rlabel": "15K 💰"},
    {"id": "duel_10", "name": "🗡️ Гладиатор арены", "desc": "Победить в 10 PvP-дуэлях", "stat": "duel_wins", "goal": 10, "rtype": "case", "rval": "👑 Императорский кейс", "rlabel": "👑 Императорский кейс"},
    {"id": "duel_30", "name": "🛡️ Мастер клинка", "desc": "Победить в 30 PvP-дуэлях", "stat": "duel_wins", "goal": 30, "rtype": "case", "rval": "👑 Кейс Статусов", "rlabel": "👑 Кейс Статусов"},
    {"id": "duel_100", "name": "🩸 Непобедимый дуэлянт", "desc": "Победить в 100 PvP-дуэлях", "stat": "duel_wins", "goal": 100, "rtype": "status", "rval": "🩸 Непобедимый Дуэлянт", "rlabel": "Титул 🩸 Непобедимый Дуэлянт"},
    {"id": "bal_100k", "name": "💰 Первые сбережения", "desc": "Накопить 100K 💰", "stat": "max_bal", "goal": 100_000, "rtype": "click", "rval": 15, "rlabel": "+15 к клику"},
    {"id": "bal_1m", "name": "💵 Первый миллион", "desc": "Накопить 1M 💰", "stat": "max_bal", "goal": 1_000_000, "rtype": "click", "rval": 60, "rlabel": "+60 к клику"},
    {"id": "bal_100m", "name": "💎 Мультимиллионер", "desc": "Накопить 100M 💰", "stat": "max_bal", "goal": 100_000_000, "rtype": "case", "rval": "💎 Бриллиантовый кейс", "rlabel": "💎 Бриллиантовый кейс"},
    {"id": "bal_10b", "name": "🏦 Олигарх сервера", "desc": "Накопить 10B 💰", "stat": "max_bal", "goal": 10_000_000_000, "rtype": "status", "rval": "🏦 Олигарх Сервера", "rlabel": "Титул 🏦 Олигарх Сервера"},
    {"id": "biz_1", "name": "☕ Стартапер", "desc": "Купить первый бизнес", "stat": "biz_total", "goal": 1, "rtype": "coins", "rval": 5_000_000, "rlabel": "5M 💰"},
    {"id": "biz_10", "name": "🏢 Монополист", "desc": "Достичь 10 уровней бизнесов", "stat": "biz_total", "goal": 10, "rtype": "case", "rval": "💎 Бриллиантовый кейс", "rlabel": "💎 Бриллиантовый кейс"},
    {"id": "biz_25", "name": "🏙️ Император корпораций", "desc": "Достичь 25 уровней бизнесов", "stat": "biz_total", "goal": 25, "rtype": "case", "rval": "🔱 Олимпийский кейс", "rlabel": "🔱 Олимпийский кейс"},
    {"id": "pr_1", "name": "🌍 Земной первопроходец", "desc": "Получить 1-ю Лигу Славы", "stat": "prestige", "goal": 1, "rtype": "case", "rval": "💎 Бриллиантовый кейс", "rlabel": "💎 Бриллиантовый кейс"},
    {"id": "pr_6", "name": "🌙 Покоритель Луны", "desc": "Достичь Лунной Славы III (6 ур.)", "stat": "prestige", "goal": 6, "rtype": "status", "rval": "🌟 Феникс Престижа", "rlabel": "Титул 🌟 Феникс Престижа"},
    {"id": "bank_1", "name": "🏛️ Рантье", "desc": "Забрать прибыль с вклада", "stat": "bank_claims", "goal": 1, "rtype": "coins", "rval": 100_000, "rlabel": "100K 💰"},
    {"id": "tr_1", "name": "🤝 Торговец", "desc": "Завершить 1 трейд или продажу", "stat": "trades", "goal": 1, "rtype": "coins", "rval": 25_000, "rlabel": "25K 💰"},
    {"id": "st_8", "name": "👑 Коллекционер титулов", "desc": "Открыть 8 разных статусов", "stat": "statuses", "goal": 8, "rtype": "status", "rval": "👑 Коллекционер Титулов", "rlabel": "Титул 👑 Коллекционер Титулов"},
    {"id": "ref_3", "name": "📣 Зазывала", "desc": "Пригласить 3 активных друзей", "stat": "refs", "goal": 3, "rtype": "case", "rval": "👑 Кейс Статусов", "rlabel": "👑 Кейс Статусов"},
    {"id": "ref_10", "name": "🤝 Лидер Сообщества", "desc": "Пригласить 10 активных друзей", "stat": "refs", "goal": 10, "rtype": "case", "rval": "💎 Бриллиантовый кейс", "rlabel": "💎 Бриллиантовый кейс"},
    {"id": "ref_25", "name": "🌐 Амбассадор Казино", "desc": "Пригласить 25 активных друзей", "stat": "refs", "goal": 25, "rtype": "status", "rval": "🌐 Амбассадор Казино", "rlabel": "Титул 🌐 Амбассадор Казино"},
]
