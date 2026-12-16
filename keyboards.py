from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from config import TESTER_IDS
from database import short_num, get_fame_level, get_next_fame_info

def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⛏️ Фармилка"), KeyboardButton(text="🎰 Игры")],
            [KeyboardButton(text="🏙️ Империя"), KeyboardButton(text="👤 Профиль")],
        ],
        resize_keyboard=True
    )

def farm_kb(upgrade_cost: int) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💰 Кликать")],
            [
                KeyboardButton(text=f"⬆️ Апгрейд ({short_num(upgrade_cost)})"),
                KeyboardButton(text="🔙 В меню")
            ],
        ],
        resize_keyboard=True
    )

def games_hub_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🎯 Границы x50", callback_data="gm_bounds"),
                InlineKeyboardButton(text="💣 Сапёр", callback_data="gm_mines"),
            ],
            [
                InlineKeyboardButton(text="🚀 Краш", callback_data="gm_crash"),
                InlineKeyboardButton(text="🃏 Блэкджек", callback_data="gm_bj"),
            ],
            [
                InlineKeyboardButton(text="🪜 Башня", callback_data="gm_tower"),
                InlineKeyboardButton(text="🎰 Слоты 777", callback_data="gm_slots"),
            ],
            [
                InlineKeyboardButton(text="🧠 Штурм", callback_data="gm_math"),
                InlineKeyboardButton(text="🔐 Сейф", callback_data="gm_safe"),
            ],
            [
                InlineKeyboardButton(text="🎲 Кости", callback_data="gm_dice"),
                InlineKeyboardButton(text="🎡 Рулетка", callback_data="gm_roul"),
            ],
            [
                InlineKeyboardButton(text="⚔️ PvP-Дуэли (3 режима)", callback_data="duel_menu"),
            ],
        ]
    )
def empire_hub_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🏢 Бизнесы", callback_data="emp_biz"),
                InlineKeyboardButton(text="🏦 Банк", callback_data="emp_bank"),
            ],
            [
                InlineKeyboardButton(text="👑 Статусы", callback_data="emp_shop_0"),
                InlineKeyboardButton(text="📦 Кейсы", callback_data="emp_cases_0"),
            ],
            [
                InlineKeyboardButton(text="🤝 Трейд", callback_data="emp_trade"),
                InlineKeyboardButton(text="🛒 Рынок 24/7", callback_data="emp_mkt_0"),
            ],
        ]
    )

def profile_hub_kb(uid: int) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text="🎁 Бонус", callback_data="pr_bonus"),
            InlineKeyboardButton(text="📋 Квесты", callback_data="pr_quests"),
        ],
        [
            InlineKeyboardButton(text="🏅 Ачивки", callback_data="pr_ach_0"),
            InlineKeyboardButton(text="🌌 Слава", callback_data="pr_fame"),
        ],
        [
            InlineKeyboardButton(text="🏆 Топ-10", callback_data="pr_top_bal"),
            InlineKeyboardButton(text="🎟️ Промо", callback_data="pr_promo"),
        ],
        [
            InlineKeyboardButton(text="👑 Мои титулы", callback_data="pr_titles_0"),
            InlineKeyboardButton(text="📦 Инвентарь", callback_data="pr_inv_0"),
        ],
        [
            InlineKeyboardButton(text="📣 Рефералы", callback_data="pr_ref"),
        ],
    ]
    if int(uid) in TESTER_IDS:
        rows.append([InlineKeyboardButton(text="🛠 Тест-панель", callback_data="tst_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def top_hub_kb(active_cat: str) -> InlineKeyboardMarkup:
    b_txt = "• 💰 Богачи •" if active_cat == "bal" else "💰 Богачи"
    f_txt = "• 🌌 Слава •" if active_cat == "fame" else "🌌 Слава"
    d_txt = "• ⚔️ Дуэли •" if active_cat == "duel" else "⚔️ Дуэли"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=b_txt, callback_data="pr_top_bal"),
                InlineKeyboardButton(text=f_txt, callback_data="pr_top_fame"),
                InlineKeyboardButton(text=d_txt, callback_data="pr_top_duel"),
            ],
            [InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")],
        ]
    )

def fame_hub_kb(u: dict) -> InlineKeyboardMarkup:
    lvl = get_fame_level(u)
    nxt = get_next_fame_info(lvl)
    rows = []
    if nxt:
        rows.append([
            InlineKeyboardButton(
                text=f"🌌 Повысить ({short_num(nxt['cost'])} 💰)",
                callback_data="pr_fame_up"
            )
        ])
    rows.append([InlineKeyboardButton(text="🔙 В профиль", callback_data="pr_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

