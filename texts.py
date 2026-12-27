# Все тексты бота по умолчанию (с эмодзи и переменными).
# Поддерживаются HTML-теги (включая <tg-emoji emoji-id="..."> при наличии прав у бота)
# и сохранение любых MessageEntity при редактировании через админку.

DEFAULT_TEXTS = {
    "welcome": (
        "✨ <b>Добро пожаловать в «Ордерку»!</b>\n\n"
        "📊 Игровой симулятор криптобиржи и P2P-маркетплейса.\n"
        "💱 Стаканы: <code>USDT/RUB</code>, <code>GRAM/RUB</code>, <code>BTC/RUB</code>, <code>SOL/RUB</code>.\n"
        "🤖 Авто-ордера ботов обновляются каждые 15–30 минут.\n\n"
        "<i>Все балансы и сделки в игре — виртуальные.</i>"
    ),
    "menu_main": (
        "🧭 <b>Главное меню «Ордерки»</b>\n\n"
        "👤 Игрок: {user}\n"
        "💵 Баланс RUB: <b>{rub} ₽</b>\n"
        "🪙 USDT: <b>{usdt}</b> | GRAM: <b>{gram}</b>\n"
        "₿ BTC: <b>{btc}</b> | ◎ SOL: <b>{sol}</b>"
    ),
    "wallet_view": (
        "💼 <b>Кошелёк игрока</b>\n\n"
        "• <b>RUB:</b> {rub} ₽ <i>(залок: {rub_locked})</i>\n"
        "• <b>USDT:</b> {usdt} <i>(залок: {usdt_locked})</i>\n"
        "• <b>GRAM:</b> {gram} <i>(залок: {gram_locked})</i>\n"
        "• <b>BTC:</b> {btc} <i>(залок: {btc_locked})</i>\n"
        "• <b>SOL:</b> {sol} <i>(залок: {sol_locked})</i>\n\n"
        "⭐ Звёздный баланс (игровой): <b>{stars}</b>"
    ),
    "markets_view": (
        "📈 <b>Рынки и курсы (скрипт-движок)</b>\n\n"
        "• <b>USDT/RUB:</b> <code>{usdt_rub}</code> ₽ <i>[{usdt_min}–{usdt_max}]</i>\n"
        "• <b>GRAM/RUB:</b> <code>{gram_rub}</code> ₽ <i>[{gram_min}–{gram_max}]</i>\n"
        "• <b>BTC/RUB:</b> <code>{btc_rub}</code> ₽ <i>[{btc_min}–{btc_max}]</i>\n"
        "• <b>SOL/RUB:</b> <code>{sol_rub}</code> ₽ <i>[{sol_min}–{sol_max}]</i>\n\n"
        "🔄 Режим: <b>{trend_mode}</b>"
    ),
    "p2p_book_header": (
        "🔀 <b>P2P-стакан: {pair}</b> ({side_label})\n"
        "💹 Ориентир рынка: <code>{price}</code> ₽\n"
        "📦 Активных ордеров: <b>{count}</b>"
    ),
    "p2p_order_created": (
        "✅ <b>P2P-ордер создан!</b>\n\n"
        "🆔 ID: <code>#{order_id}</code>\n"
        "📌 Пара: <b>{pair}</b> ({side_label})\n"
        "💰 Цена: <code>{price}</code> ₽\n"
        "📊 Объём: <b>{amount}</b>"
    ),
    "p2p_trade_done": (
        "🤝 <b>Сделка #{order_id} завершена!</b>\n\n"
        "📌 Пара: <b>{pair}</b> ({side_label})\n"
        "💰 Цена: <code>{price}</code> ₽\n"
        "📊 Объём: <b>{amount}</b>\n"
        "💳 Сумма: <b>{total_rub} ₽</b>"
    ),
    "conditional_created": (
        "🎯 <b>Целевой ордер активирован!</b>\n\n"
        "🆔 ID: <code>#{order_id}</code>\n"
        "📌 Пара: <b>{pair}</b> ({side_label})\n"
        "🎯 Цель: <code>{target_price}</code> ₽\n"
        "📊 Объём: <b>{amount}</b>"
    ),
    "conditional_triggered": (
        "⚡ <b>Сработал целевой ордер #{order_id}!</b>\n\n"
        "📌 Пара: <b>{pair}</b> ({side_label})\n"
        "💰 Цена исполнения: <code>{price}</code> ₽\n"
        "📊 Объём: <b>{amount}</b>"
    ),
    "donate_menu": (
        "💎 <b>Донат-центр и бусты</b>\n\n"
        "Выберите пакет пополнения игровой валюты или активации ордера:\n"
        "• ⭐ Telegram Stars\n"
        "• 🪙 Криптовалюта (USDT / TON / GRAM)\n"
        "• 🇷🇺 Рубли (по заявке/шлюзу)"
    ),
    "donate_success": (
        "🎉 <b>Пополнение зачислено!</b>\n\n"
        "📦 Пакет: <b>{pack_name}</b>\n"
        "💳 Способ: <b>{method}</b>\n"
        "➕ Начислено: <b>{reward}</b>"
    ),
    "sandwich_alert": (
        "🥪 <b>ВНИМАНИЕ: Событие «Бутерброд»!</b>\n\n"
        "Сделка/позиция <code>#{event_id}</code> зажата между ордерами маркет-мейкеров.\n"
        "⏳ Этап: <b>{stage}/{total_stages}</b>\n"
        "💡 Подсказка: <i>{hint}</i>\n\n"
        "Выберите верное действие для выхода без штрафа!"
    ),
    "sandwich_escaped": (
        "🥳 <b>Вы успешно вышли из «Бутерброда»!</b>\n\n"
        "Событие <code>#{event_id}</code> закрыто без потери депозита. Бонус: <b>+{bonus} RUB</b>."
    ),
    "sandwich_failed": (
        "💥 <b>Неверный шаг в «Бутерброде»!</b>\n\n"
        "Событие <code>#{event_id}</code>: наложен штраф <b>-{penalty} RUB</b>. Попробуйте снова или зафиксируйте выход."
    ),
    "admin_panel": (
        "🕵️ <b>Скрытая панель администратора</b>\n\n"
        "Выберите раздел управления рынком, ордерами, балансами или текстами."
    ),
    "admin_balance_updated": (
        "✅ <b>Баланс обновлён!</b>\n\n"
        "👤 User ID: <code>{target_id}</code>\n"
        "💱 Валюта: <b>{asset}</b>\n"
        "📊 Изменение: <b>{delta}</b>\n"
        "💼 Новый баланс: <b>{balance}</b>"
    ),
    "admin_price_updated": (
        "✅ <b>Цена рынка обновлена!</b>\n\n"
        "📌 Пара: <b>{pair}</b>\n"
        "💹 Новая цена: <code>{price}</code> ₽"
    ),
    "admin_texts_menu": (
        "✏️ <b>Редактор всех текстов бота</b>\n\n"
        "Отправьте новое сообщение с нужным текстом и <b>премиум-эмодзи</b> — бот сохранит все entities."
    ),
    "admin_text_saved": (
        "✅ <b>Текст «{key}» сохранён!</b>\n\n"
        "Все эмодзи и форматирование зафиксированы в базе."
    ),
}


def get_default_text(key: str) -> str:
    return DEFAULT_TEXTS.get(key, "")
