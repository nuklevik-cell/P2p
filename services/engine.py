import asyncio
import random
import logging
from aiogram import Bot

from config import BOT_ORDER_INTERVAL_MIN, BOT_ORDER_INTERVAL_MAX, PRICE_TICK_SECONDS
from database import (
    get_markets, set_market_price, cleanup_expired_bot_orders,
    create_order, get_open_conditional_orders, mark_conditional_filled, adjust_balance
)
from utils.rich_text import substitute_rich, send_rich
from database import get_text_rich_db

logger = logging.getLogger(__name__)

BOT_MAKERS = (
    "MakerAlpha", "GridBot_7", "DeskPro", "QuantX", "OrderDesk", "LiquidityBot"
)


async def render_db_text(key: str, **kwargs):
    tpl = await get_text_rich_db(key)
    return substitute_rich(tpl, kwargs)


async def tick_prices_once():
    markets = await get_markets()
    for pair, m in markets.items():
        price = float(m["price"])
        pmin = float(m["price_min"])
        pmax = float(m["price_max"])
        mode = m.get("trend_mode") or "random_walk"
        if mode == "pump":
            factor = random.uniform(1.002, 1.018)
        elif mode == "dump":
            factor = random.uniform(0.982, 0.998)
        else:
            factor = random.uniform(0.988, 1.012)
        new_price = max(pmin, min(pmax, price * factor))
        await set_market_price(pair, new_price)


async def generate_bot_orders_once():
    await cleanup_expired_bot_orders()
    markets = await get_markets()
    for pair, m in markets.items():
        mid = float(m["price"])
        for _ in range(3):
            maker = random.choice(BOT_MAKERS)
            buy_px = mid * random.uniform(0.975, 0.996)
            sell_px = mid * random.uniform(1.004, 1.025)
            amt = round(random.uniform(5.0, 250.0), 2) if pair != "BTC/RUB" else round(random.uniform(0.005, 0.05), 4)
            await create_order(0, maker, 1, pair, "BUY", buy_px, amt, ttl_sec=1800)
            await create_order(0, maker, 1, pair, "SELL", sell_px, amt, ttl_sec=1800)


async def check_conditional_orders(bot: Bot):
    markets = await get_markets()
    orders = await get_open_conditional_orders()
    for o in orders:
        pair = o["pair"]
        m = markets.get(pair)
        if not m:
            continue
        price = float(m["price"])
        target = float(o["target_price"])
        side = o["side"]
        amt = float(o["amount"])
        triggered = (side == "SELL" and price >= target) or (side == "BUY" and price <= target)
        if not triggered:
            continue
        asset = pair.split("/")[0].lower()
        if side == "SELL":
            await adjust_balance(o["user_id"], asset, -amt)
            await adjust_balance(o["user_id"], "rub", amt * price)
        else:
            await adjust_balance(o["user_id"], "rub", -(amt * price))
            await adjust_balance(o["user_id"], asset, amt)
        await mark_conditional_filled(o["id"])
        txt, ents = await render_db_text(
            "conditional_triggered",
            order_id=o["id"],
            pair=pair,
            side_label="Продажа" if side == "SELL" else "Покупка",
            price=round(price, 4),
            amount=amt,
        )
        try:
            await send_rich(bot, o["user_id"], txt, entities=ents)
        except Exception:
            pass


async def run_price_loop(bot: Bot):
    while True:
        try:
            await tick_prices_once()
            await check_conditional_orders(bot)
        except Exception as e:
            logger.exception("price loop error: %s", e)
        await asyncio.sleep(PRICE_TICK_SECONDS)


async def run_bot_orders_loop():
    await generate_bot_orders_once()
    while True:
        delay = random.randint(BOT_ORDER_INTERVAL_MIN, BOT_ORDER_INTERVAL_MAX)
        await asyncio.sleep(delay)
        try:
            await generate_bot_orders_once()
        except Exception as e:
            logger.exception("bot orders loop error: %s", e)
