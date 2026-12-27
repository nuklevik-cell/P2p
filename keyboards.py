from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

PAIRS = ("USDT/RUB", "GRAM/RUB", "BTC/RUB", "SOL/RUB")


def main_menu_kb(is_super: bool = False) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="💼 Кошелёк", callback_data="wallet")
    b.button(text="📈 Рынки", callback_data="markets")
    b.button(text="🔀 P2P-стаканы", callback_data="p2p_menu")
    b.button(text="🎯 Целевой ордер", callback_data="cond_start")
    b.button(text="💎 Донаты", callback_data="donate_menu")
    b.button(text="🥪 Бутерброд", callback_data="sandwich_menu")
    if is_super:
        b.button(text="🕵️ Скрытая админка", callback_data="admin_panel")
    b.adjust(2, 2, 2, 1)
    return b.as_markup()


def pairs_kb(prefix: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in PAIRS:
        b.button(text=p, callback_data=f"{prefix}:{p}")
    b.button(text="◀️ Назад", callback_data="back_main")
    b.adjust(2, 2, 1)
    return b.as_markup()


def p2p_side_kb(pair: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🟢 Купить", callback_data=f"p2p_list:{pair}:SELL")
    b.button(text="🔴 Продать", callback_data=f"p2p_list:{pair}:BUY")
    b.button(text="➕ Создать ордер", callback_data=f"p2p_create:{pair}")
    b.button(text="◀️ Назад", callback_data="p2p_menu")
    b.adjust(2, 1, 1)
    return b.as_markup()


def donate_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="⭐ 100 Stars → 5 000 RUB", callback_data="buy_pack:stars:pack_rub_5k")
    b.button(text="🪙 Крипто → 100 USDT", callback_data="buy_pack:crypto:pack_usdt_100")
    b.button(text="🇷🇺 1 000 ₽ → 50 GRAM", callback_data="buy_pack:rub:pack_gram_50")
    b.button(text="◀️ Назад", callback_data="back_main")
    b.adjust(1)
    return b.as_markup()


def sandwich_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="1️⃣ Снять хвост", callback_data="sw_step:tail")
    b.button(text="2️⃣ Сдвинуть спред", callback_data="sw_step:spread")
    b.button(text="3️⃣ Зафиксировать выход", callback_data="sw_step:exit")
    b.button(text="◀️ Назад", callback_data="back_main")
    b.adjust(1)
    return b.as_markup()


def admin_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="💹 Изменить цену рынка", callback_data="adm_price")
    b.button(text="➕ Добавить ордер", callback_data="adm_add_order")
    b.button(text="🗑 Удалить ордер", callback_data="adm_del_order")
    b.button(text="💰 Выдать / забрать баланс", callback_data="adm_bal")
    b.button(text="✏️ Редактор ВСЕХ текстов", callback_data="adm_texts")
    b.button(text="🤖 Обновить бот-ордера", callback_data="adm_gen_orders")
    b.button(text="🥪 Запустить «Бутерброд»", callback_data="adm_sandwich")
    b.button(text="◀️ В меню", callback_data="back_main")
    b.adjust(2, 2, 2, 2)
    return b.as_markup()


def text_keys_kb(keys) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for k in keys:
        b.button(text=k, callback_data=f"adm_edit_text:{k}")
    b.button(text="◀️ Назад", callback_data="admin_panel")
    b.adjust(2)
    return b.as_markup()
