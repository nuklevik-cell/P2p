import random
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import SUPERADMIN_IDS, SANDWICH_CHANCE
from database import (
    ensure_user, get_user, get_markets, list_open_orders, get_order,
    delete_order, create_order, adjust_balance, create_conditional_order,
    record_donation, create_sandwich_event, get_active_sandwich, update_sandwich, is_admin_db
)
from keyboards import main_menu_kb, pairs_kb, p2p_side_kb, donate_kb, sandwich_kb
from services.engine import render_db_text
from utils.rich_text import format_user_mention, send_rich, edit_rich

router = Router()


class UserStates(StatesGroup):
    creating_order_price = State()
    creating_order_amount = State()
    cond_target = State()
    cond_amount = State()


async def is_super(uid: int) -> bool:
    if uid in SUPERADMIN_IDS:
        return True
    return await is_admin_db(uid)


@router.message(F.text == "/start")
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    u = message.from_user
    await ensure_user(u.id, u.username, u.full_name)
    txt, ents = await render_db_text("welcome")
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=main_menu_kb(await is_super(u.id)))
    user = await get_user(u.id)
    mtxt, ments = await render_db_text(
        "menu_main",
        user=format_user_mention(user=u),
        rub=round(user["rub"], 2),
        usdt=round(user["usdt"], 4),
        gram=round(user["gram"], 4),
        btc=round(user["btc"], 6),
        sol=round(user["sol"], 4),
    )
    await send_rich(message.bot, message.chat.id, mtxt, entities=ments, reply_markup=main_menu_kb(await is_super(u.id)))


@router.callback_query(F.data == "back_main")
async def cb_back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    u = callback.from_user
    user = await get_user(u.id) or {}
    txt, ents = await render_db_text(
        "menu_main",
        user=format_user_mention(user=u),
        rub=round(user.get("rub", 0), 2),
        usdt=round(user.get("usdt", 0), 4),
        gram=round(user.get("gram", 0), 4),
        btc=round(user.get("btc", 0), 6),
        sol=round(user.get("sol", 0), 4),
    )
    await edit_rich(callback.message, txt, entities=ents, reply_markup=main_menu_kb(await is_super(u.id)))
    await callback.answer()


@router.callback_query(F.data == "wallet")
async def cb_wallet(callback: CallbackQuery):
    user = await get_user(callback.from_user.id)
    txt, ents = await render_db_text(
        "wallet_view",
        rub=round(user["rub"], 2), rub_locked=round(user["rub_locked"], 2),
        usdt=round(user["usdt"], 4), usdt_locked=round(user["usdt_locked"], 4),
        gram=round(user["gram"], 4), gram_locked=round(user["gram_locked"], 4),
        btc=round(user["btc"], 6), btc_locked=round(user["btc_locked"], 6),
        sol=round(user["sol"], 4), sol_locked=round(user["sol_locked"], 4),
        stars=user["stars"],
    )
    await edit_rich(callback.message, txt, entities=ents, reply_markup=main_menu_kb(await is_super(callback.from_user.id)))
    await callback.answer()


@router.callback_query(F.data == "markets")
async def cb_markets(callback: CallbackQuery):
    mk = await get_markets()
    txt, ents = await render_db_text(
        "markets_view",
        usdt_rub=mk["USDT/RUB"]["price"], usdt_min=mk["USDT/RUB"]["price_min"], usdt_max=mk["USDT/RUB"]["price_max"],
        gram_rub=mk["GRAM/RUB"]["price"], gram_min=mk["GRAM/RUB"]["price_min"], gram_max=mk["GRAM/RUB"]["price_max"],
        btc_rub=mk["BTC/RUB"]["price"], btc_min=mk["BTC/RUB"]["price_min"], btc_max=mk["BTC/RUB"]["price_max"],
        sol_rub=mk["SOL/RUB"]["price"], sol_min=mk["SOL/RUB"]["price_min"], sol_max=mk["SOL/RUB"]["price_max"],
        trend_mode=mk["USDT/RUB"]["trend_mode"],
    )
    await edit_rich(callback.message, txt, entities=ents, reply_markup=main_menu_kb(await is_super(callback.from_user.id)))
    await callback.answer()


@router.callback_query(F.data == "p2p_menu")
async def cb_p2p_menu(callback: CallbackQuery):
    await callback.message.edit_text("🔀 Выберите стакан P2P:", reply_markup=pairs_kb("p2p_pair"))
    await callback.answer()


@router.callback_query(F.data.startswith("p2p_pair:"))
async def cb_p2p_pair(callback: CallbackQuery):
    pair = callback.data.split(":", 1)[1]
    await callback.message.edit_text(f"Стакан <b>{pair}</b>:", parse_mode="HTML", reply_markup=p2p_side_kb(pair))
    await callback.answer()


@router.callback_query(F.data.startswith("p2p_list:"))
async def cb_p2p_list(callback: CallbackQuery):
    _, pair, side = callback.data.split(":")
    orders = await list_open_orders(pair, side, limit=6)
    mk = await get_markets()
    header, ents = await render_db_text(
        "p2p_book_header",
        pair=pair,
        side_label="Продажа" if side == "SELL" else "Покупка",
        price=mk[pair]["price"],
        count=len(orders),
    )
    lines = [header]
    for o in orders:
        tag = "🤖" if o["is_bot"] else "👤"
        lines.append(f"{tag} #{o['id']} | <code>{o['price']}</code> ₽ | {o['amount']} | /take_{o['id']}")
    await callback.message.edit_text("\n".join(lines), parse_mode="HTML", reply_markup=p2p_side_kb(pair))
    await callback.answer()


@router.message(F.text.startswith("/take_"))
async def cmd_take_order(message: Message):
    try:
        oid = int(message.text.split("_", 1)[1])
    except Exception:
        return
    o = await get_order(oid)
    if not o or o["status"] != "open":
        await message.answer("Ордер недоступен.")
        return
    asset = o["pair"].split("/")[0].lower()
    total_rub = round(o["price"] * o["amount"], 2)
    u = message.from_user
    await ensure_user(u.id, u.username, u.full_name)
    user = await get_user(u.id)
    if o["side"] == "SELL":
        if user["rub"] < total_rub:
            await message.answer("Недостаточно RUB.")
            return
        await adjust_balance(u.id, "rub", -total_rub)
        await adjust_balance(u.id, asset, o["amount"])
    else:
        if user[asset] < o["amount"]:
            await message.answer(f"Недостаточно {asset.upper()}.")
            return
        await adjust_balance(u.id, asset, -o["amount"])
        await adjust_balance(u.id, "rub", total_rub)
    await delete_order(oid)
    txt, ents = await render_db_text(
        "p2p_trade_done",
        order_id=oid, pair=o["pair"], side_label=o["side"],
        price=o["price"], amount=o["amount"], total_rub=total_rub
    )
    await send_rich(message.bot, message.chat.id, txt, entities=ents)

    if random.random() < SANDWICH_CHANCE:
        ev_id = await create_sandwich_event(u.id, ["tail", "spread", "exit"])
        stxt, sents = await render_db_text(
            "sandwich_alert",
            event_id=ev_id, stage=1, total_stages=3,
            hint="Снимите хвост, сдвиньте спред и зафиксируйте выход."
        )
        await send_rich(message.bot, message.chat.id, stxt, entities=sents, reply_markup=sandwich_kb())


@router.callback_query(F.data.startswith("p2p_create:"))
async def cb_p2p_create(callback: CallbackQuery, state: FSMContext):
    pair = callback.data.split(":", 1)[1]
    await state.update_data(pair=pair, side="SELL")
    await state.set_state(UserStates.creating_order_price)
    await callback.message.edit_text(f"Введите цену за единицу для <b>{pair}</b> (в RUB):", parse_mode="HTML")
    await callback.answer()


@router.message(UserStates.creating_order_price)
async def st_order_price(message: Message, state: FSMContext):
    try:
        px = float(message.text.replace(",", "."))
    except Exception:
        await message.answer("Введите число.")
        return
    await state.update_data(price=px)
    await state.set_state(UserStates.creating_order_amount)
    await message.answer("Введите объём:")


@router.message(UserStates.creating_order_amount)
async def st_order_amount(message: Message, state: FSMContext):
    try:
        amt = float(message.text.replace(",", "."))
    except Exception:
        await message.answer("Введите число.")
        return
    data = await state.get_data()
    oid = await create_order(message.from_user.id, message.from_user.full_name, 0, data["pair"], data["side"], data["price"], amt)
    await state.clear()
    txt, ents = await render_db_text(
        "p2p_order_created",
        order_id=oid, pair=data["pair"], side_label="Продажа", price=data["price"], amount=amt
    )
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=main_menu_kb(await is_super(message.from_user.id)))


@router.callback_query(F.data == "cond_start")
async def cb_cond_start(callback: CallbackQuery):
    await callback.message.edit_text("🎯 Выберите пару для целевого ордера:", reply_markup=pairs_kb("cond_pair"))
    await callback.answer()


@router.callback_query(F.data.startswith("cond_pair:"))
async def cb_cond_pair(callback: CallbackQuery, state: FSMContext):
    pair = callback.data.split(":", 1)[1]
    await state.update_data(cond_pair=pair)
    await state.set_state(UserStates.cond_target)
    await callback.message.edit_text(f"Введите целевую цену (например, 83) для <b>{pair}</b>:", parse_mode="HTML")
    await callback.answer()


@router.message(UserStates.cond_target)
async def st_cond_target(message: Message, state: FSMContext):
    try:
        target = float(message.text.replace(",", "."))
    except Exception:
        await message.answer("Введите число.")
        return
    await state.update_data(cond_target=target)
    await state.set_state(UserStates.cond_amount)
    await message.answer("Введите объём для продажи по достижении цели:")


@router.message(UserStates.cond_amount)
async def st_cond_amount(message: Message, state: FSMContext):
    try:
        amt = float(message.text.replace(",", "."))
    except Exception:
        await message.answer("Введите число.")
        return
    data = await state.get_data()
    oid = await create_conditional_order(message.from_user.id, data["cond_pair"], "SELL", amt, data["cond_target"])
    await state.clear()
    txt, ents = await render_db_text(
        "conditional_created",
        order_id=oid, pair=data["cond_pair"], side_label="Продажа", target_price=data["cond_target"], amount=amt
    )
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=main_menu_kb(await is_super(message.from_user.id)))


@router.callback_query(F.data == "donate_menu")
async def cb_donate_menu(callback: CallbackQuery):
    txt, ents = await render_db_text("donate_menu")
    await edit_rich(callback.message, txt, entities=ents, reply_markup=donate_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("buy_pack:"))
async def cb_buy_pack(callback: CallbackQuery):
    _, method, pack = callback.data.split(":")
    uid = callback.from_user.id
    if pack == "pack_rub_5k":
        await adjust_balance(uid, "rub", 5000)
        reward = "+5 000 RUB"
    elif pack == "pack_usdt_100":
        await adjust_balance(uid, "usdt", 100)
        reward = "+100 USDT"
    else:
        await adjust_balance(uid, "gram", 50)
        reward = "+50 GRAM"
    await record_donation(uid, method, pack, reward)
    txt, ents = await render_db_text("donate_success", pack_name=pack, method=method, reward=reward)
    await edit_rich(callback.message, txt, entities=ents, reply_markup=main_menu_kb(await is_super(uid)))
    await callback.answer("Зачислено!")


@router.callback_query(F.data == "sandwich_menu")
async def cb_sandwich_menu(callback: CallbackQuery):
    ev = await get_active_sandwich(callback.from_user.id)
    if not ev:
        ev_id = await create_sandwich_event(callback.from_user.id, ["tail", "spread", "exit"])
        ev = await get_active_sandwich(callback.from_user.id)
    txt, ents = await render_db_text(
        "sandwich_alert",
        event_id=ev["id"], stage=ev["stage"], total_stages=ev["total_stages"],
        hint="Последовательность: Снять хвост → Сдвинуть спред → Зафиксировать выход."
    )
    await edit_rich(callback.message, txt, entities=ents, reply_markup=sandwich_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("sw_step:"))
async def cb_sw_step(callback: CallbackQuery):
    step = callback.data.split(":", 1)[1]
    ev = await get_active_sandwich(callback.from_user.id)
    if not ev:
        await callback.answer("Нет активного события", show_alert=True)
        return
    path = ["tail", "spread", "exit"]
    expected = path[ev["stage"] - 1]
    if step != expected:
        await adjust_balance(callback.from_user.id, "rub", -500)
        await update_sandwich(ev["id"], stage=1)
        txt, ents = await render_db_text("sandwich_failed", event_id=ev["id"], penalty=500)
        await edit_rich(callback.message, txt, entities=ents, reply_markup=sandwich_kb())
        await callback.answer("Ошибка шага!", show_alert=True)
        return
    if ev["stage"] >= ev["total_stages"]:
        await update_sandwich(ev["id"], status="escaped")
        await adjust_balance(callback.from_user.id, "rub", 1500)
        txt, ents = await render_db_text("sandwich_escaped", event_id=ev["id"], bonus=1500)
        await edit_rich(callback.message, txt, entities=ents, reply_markup=main_menu_kb(await is_super(callback.from_user.id)))
    else:
        await update_sandwich(ev["id"], stage=ev["stage"] + 1)
        await callback.answer(f"Этап {ev['stage']} пройден!")
