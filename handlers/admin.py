from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import SUPERADMIN_IDS
from texts import DEFAULT_TEXTS
from database import (
    set_market_price, create_order, delete_order, adjust_balance,
    set_text_rich_db, reset_text_db, get_user, add_admin_db, is_admin_db
)
from keyboards import admin_kb, pairs_kb, text_keys_kb
from services.engine import render_db_text, generate_bot_orders_once
from utils.rich_text import message_to_rich, send_rich, edit_rich

router = Router()


class AdminStates(StatesGroup):
    waiting_price = State()
    waiting_order = State()
    waiting_del_order = State()
    waiting_balance = State()
    waiting_text = State()


async def is_admin(uid: int) -> bool:
    if uid in SUPERADMIN_IDS:
        return True
    return await is_admin_db(uid)


@router.message(F.text == "/admin31415kod")
async def cmd_claim_admin(message: Message, state: FSMContext):
    uid = message.from_user.id
    await add_admin_db(uid, added_by=uid)
    await state.clear()
    txt, ents = await render_db_text("admin_panel")
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=admin_kb())


@router.message(F.text == "/admin")
async def cmd_admin(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.clear()
    txt, ents = await render_db_text("admin_panel")
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=admin_kb())


@router.callback_query(F.data == "admin_panel")
async def cb_admin_panel(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    await state.clear()
    txt, ents = await render_db_text("admin_panel")
    await edit_rich(callback.message, txt, entities=ents, reply_markup=admin_kb())
    await callback.answer()


@router.callback_query(F.data == "adm_price")
async def cb_adm_price(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        return
    await callback.message.edit_text("Выберите пару для изменения цены:", reply_markup=pairs_kb("adm_p"))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_p:"))
async def cb_adm_p_pair(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    pair = callback.data.split(":", 1)[1]
    await state.update_data(pair=pair)
    await state.set_state(AdminStates.waiting_price)
    await callback.message.edit_text(f"Введите новую цену для <b>{pair}</b>:", parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.waiting_price)
async def st_adm_price(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    pair = (await state.get_data())["pair"]
    px = float(message.text.replace(",", "."))
    await set_market_price(pair, px)
    await state.clear()
    txt, ents = await render_db_text("admin_price_updated", pair=pair, price=px)
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=admin_kb())


@router.callback_query(F.data == "adm_add_order")
async def cb_adm_add_order(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_order)
    await callback.message.edit_text(
        "Формат: <code>ПАРА BUY|SELL ЦЕНА ОБЪЁМ</code>\nПример: <code>USDT/RUB SELL 83.5 500</code>",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminStates.waiting_order)
async def st_adm_add_order(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    parts = message.text.strip().split()
    pair, side, px, amt = parts[0], parts[1].upper(), float(parts[2]), float(parts[3])
    oid = await create_order(message.from_user.id, "AdminDesk", 1, pair, side, px, amt)
    await state.clear()
    await message.answer(f"✅ Ордер #{oid} добавлен в {pair} ({side}).", reply_markup=admin_kb())


@router.callback_query(F.data == "adm_del_order")
async def cb_adm_del_order(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_del_order)
    await callback.message.edit_text("Введите ID ордера для удаления:")
    await callback.answer()


@router.message(AdminStates.waiting_del_order)
async def st_adm_del_order(message: Message, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    oid = int(message.text.strip())
    await delete_order(oid)
    await state.clear()
    await message.answer(f"🗑 Ордер #{oid} удалён.", reply_markup=admin_kb())


@router.callback_query(F.data == "adm_bal")
async def cb_adm_bal(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.waiting_balance)
    await callback.message.edit_text(
        "Формат: <code>USER_ID ВАЛЮТА ДЕЛЬТА</code>\nПример: <code>7443888174 RUB +5000</code> или <code>12345 USDT -20</code>",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminStates.waiting_balance)
async def st_adm_bal(message: Message, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    parts = message.text.strip().split()
    uid, asset, delta = int(parts[0]), parts[1].upper(), float(parts[2])
    new_bal = await adjust_balance(uid, asset, delta)
    await state.clear()
    txt, ents = await render_db_text(
        "admin_balance_updated", target_id=uid, asset=asset, delta=delta, balance=new_bal
    )
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=admin_kb())


@router.callback_query(F.data == "adm_texts")
async def cb_adm_texts(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        return
    txt, ents = await render_db_text("admin_texts_menu")
    await edit_rich(callback.message, txt, entities=ents, reply_markup=text_keys_kb(list(DEFAULT_TEXTS.keys())))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_edit_text:"))
async def cb_adm_edit_text(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    key = callback.data.split(":", 1)[1]
    await state.update_data(text_key=key)
    await state.set_state(AdminStates.waiting_text)
    await callback.message.edit_text(
        f"Отправьте новый текст для <code>{key}</code> (с премиум-эмодзи/разметкой).\nДля сброса напишите <code>reset</code>.",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminStates.waiting_text)
async def st_adm_text(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    key = (await state.get_data())["text_key"]
    if (message.text or "").strip().lower() == "reset":
        await reset_text_db(key)
    else:
        rich = message_to_rich(message, strip_edges=False)
        await set_text_rich_db(key, rich)
    await state.clear()
    txt, ents = await render_db_text("admin_text_saved", key=key)
    await send_rich(message.bot, message.chat.id, txt, entities=ents, reply_markup=admin_kb())


@router.callback_query(F.data == "adm_gen_orders")
async def cb_adm_gen_orders(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        return
    await generate_bot_orders_once()
    await callback.answer("Бот-ордера обновлены!", show_alert=True)


@router.callback_query(F.data == "adm_sandwich")
async def cb_adm_sandwich(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        return
    from database import create_sandwich_event
    ev_id = await create_sandwich_event(callback.from_user.id, ["tail", "spread", "exit"])
    txt, ents = await render_db_text(
        "sandwich_alert",
        event_id=ev_id, stage=1, total_stages=3,
        hint="Снимите хвост → Сдвиньте спред → Зафиксируйте выход."
    )
    await send_rich(callback.bot, callback.message.chat.id, txt, entities=ents)
    await callback.answer("Событие запущено!")
