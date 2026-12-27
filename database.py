import json
import time
from pathlib import Path
import aiosqlite

from config import DATA_DIR
from texts import DEFAULT_TEXTS
from utils.rich_text import html_to_rich, serialize_rich, deserialize_rich

DB_PATH = Path(DATA_DIR) / "orderka.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

PAIRS = ("USDT/RUB", "GRAM/RUB", "BTC/RUB", "SOL/RUB")
ASSETS = ("RUB", "USDT", "GRAM", "BTC", "SOL")

DEFAULT_MARKETS = {
    "USDT/RUB": (81.94, 75.0, 95.0, "random_walk"),
    "GRAM/RUB": (59.82, 35.0, 120.0, "random_walk"),
    "BTC/RUB": (4107980.0, 3200000.0, 5500000.0, "random_walk"),
    "SOL/RUB": (4998.34, 3000.0, 9000.0, "random_walk"),
}


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                rub REAL DEFAULT 10000.0,
                rub_locked REAL DEFAULT 0.0,
                usdt REAL DEFAULT 50.0,
                usdt_locked REAL DEFAULT 0.0,
                gram REAL DEFAULT 20.0,
                gram_locked REAL DEFAULT 0.0,
                btc REAL DEFAULT 0.0,
                btc_locked REAL DEFAULT 0.0,
                sol REAL DEFAULT 0.0,
                sol_locked REAL DEFAULT 0.0,
                stars INTEGER DEFAULT 0,
                created_at REAL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS texts (
                key TEXT PRIMARY KEY,
                rich_json TEXT NOT NULL,
                updated_at REAL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS markets (
                pair TEXT PRIMARY KEY,
                price REAL NOT NULL,
                price_min REAL NOT NULL,
                price_max REAL NOT NULL,
                trend_mode TEXT DEFAULT 'random_walk',
                updated_at REAL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS p2p_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER,
                owner_name TEXT,
                is_bot INTEGER DEFAULT 0,
                pair TEXT NOT NULL,
                side TEXT NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL,
                status TEXT DEFAULT 'open',
                expires_at REAL,
                created_at REAL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS conditional_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                pair TEXT NOT NULL,
                side TEXT NOT NULL,
                amount REAL NOT NULL,
                target_price REAL NOT NULL,
                status TEXT DEFAULT 'open',
                created_at REAL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS donations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                method TEXT NOT NULL,
                pack_code TEXT NOT NULL,
                reward_text TEXT NOT NULL,
                created_at REAL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sandwich_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                stage INTEGER DEFAULT 1,
                total_stages INTEGER DEFAULT 3,
                secret_path TEXT NOT NULL,
                status TEXT DEFAULT 'active',
                created_at REAL
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                added_by INTEGER,
                added_at REAL
            )
        """)

        now = time.time()
        for key, default_html in DEFAULT_TEXTS.items():
            await db.execute(
                "INSERT OR IGNORE INTO texts (key, rich_json, updated_at) VALUES (?, ?, ?)",
                (key, serialize_rich(html_to_rich(default_html)), now)
            )
        for pair, (price, pmin, pmax, mode) in DEFAULT_MARKETS.items():
            await db.execute(
                "INSERT OR IGNORE INTO markets (pair, price, price_min, price_max, trend_mode, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (pair, price, pmin, pmax, mode, now)
            )
        await db.commit()


async def ensure_user(user_id: int, username: str = None, full_name: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT OR IGNORE INTO users (user_id, username, full_name, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, username, full_name, time.time())
        )
        if username or full_name:
            await db.execute(
                "UPDATE users SET username = COALESCE(?, username), full_name = COALESCE(?, full_name) WHERE user_id = ?",
                (username, full_name, user_id)
            )
        await db.commit()


async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def adjust_balance(user_id: int, asset: str, delta: float):
    asset = asset.lower()
    if asset not in ("rub", "usdt", "gram", "btc", "sol"):
        raise ValueError("Invalid asset")
    await ensure_user(user_id)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(f"SELECT {asset} FROM users WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
            current = float(row[asset]) if row else 0.0
        new_val = max(0.0, round(current + float(delta), 8))
        await db.execute(f"UPDATE users SET {asset} = ? WHERE user_id = ?", (new_val, user_id))
        await db.commit()
        return new_val


async def get_text_rich_db(key: str):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT rich_json FROM texts WHERE key = ?", (key,)) as cur:
            row = await cur.fetchone()
            if row and row[0]:
                return deserialize_rich(row[0], fallback_html=True)
    return html_to_rich(DEFAULT_TEXTS.get(key, ""))


async def set_text_rich_db(key: str, rich: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO texts (key, rich_json, updated_at) VALUES (?, ?, ?)",
            (key, serialize_rich(rich), time.time())
        )
        await db.commit()


async def reset_text_db(key: str):
    rich = html_to_rich(DEFAULT_TEXTS.get(key, ""))
    await set_text_rich_db(key, rich)
    return rich


async def get_markets():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM markets ORDER BY pair") as cur:
            rows = await cur.fetchall()
            return {r["pair"]: dict(r) for r in rows}


async def set_market_price(pair: str, price: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE markets SET price = ?, updated_at = ? WHERE pair = ?",
            (round(float(price), 4), time.time(), pair)
        )
        await db.commit()


async def create_order(owner_id: int, owner_name: str, is_bot: int, pair: str, side: str, price: float, amount: float, ttl_sec: int = 1800):
    now = time.time()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO p2p_orders (owner_id, owner_name, is_bot, pair, side, price, amount, status, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?, ?)
            """,
            (owner_id, owner_name, is_bot, pair, side, round(price, 4), round(amount, 6), now + ttl_sec, now)
        )
        await db.commit()
        return cur.lastrowid


async def list_open_orders(pair: str, side: str, limit: int = 8):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT * FROM p2p_orders
            WHERE pair = ? AND side = ? AND status = 'open'
            ORDER BY CASE WHEN ? = 'SELL' THEN price ELSE -price END ASC, id DESC
            LIMIT ?
            """,
            (pair, side, side, limit)
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]


async def get_order(order_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM p2p_orders WHERE id = ?", (order_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def delete_order(order_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM p2p_orders WHERE id = ?", (order_id,))
        await db.commit()


async def cleanup_expired_bot_orders():
    now = time.time()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM p2p_orders WHERE is_bot = 1 AND (expires_at IS NOT NULL AND expires_at < ?)",
            (now,)
        )
        await db.commit()


async def create_conditional_order(user_id: int, pair: str, side: str, amount: float, target_price: float):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO conditional_orders (user_id, pair, side, amount, target_price, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'open', ?)
            """,
            (user_id, pair, side, amount, target_price, time.time())
        )
        await db.commit()
        return cur.lastrowid


async def get_open_conditional_orders():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM conditional_orders WHERE status = 'open'") as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]


async def mark_conditional_filled(order_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE conditional_orders SET status = 'filled' WHERE id = ?", (order_id,))
        await db.commit()


async def record_donation(user_id: int, method: str, pack_code: str, reward_text: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO donations (user_id, method, pack_code, reward_text, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, method, pack_code, reward_text, time.time())
        )
        await db.commit()


async def create_sandwich_event(user_id: int, secret_path: list):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO sandwich_events (user_id, stage, total_stages, secret_path, status, created_at)
            VALUES (?, 1, ?, ?, 'active', ?)
            """,
            (user_id, len(secret_path), json.dumps(secret_path), time.time())
        )
        await db.commit()
        return cur.lastrowid


async def get_active_sandwich(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM sandwich_events WHERE user_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1",
            (user_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def update_sandwich(event_id: int, stage: int = None, status: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        if status:
            await db.execute("UPDATE sandwich_events SET status = ? WHERE id = ?", (status, event_id))
        if stage is not None:
            await db.execute("UPDATE sandwich_events SET stage = ? WHERE id = ?", (stage, event_id))
        await db.commit()


async def add_admin_db(user_id: int, added_by: int = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO admins (user_id, added_by, added_at) VALUES (?, ?, ?)",
            (user_id, added_by, time.time())
        )
        await db.commit()


async def is_admin_db(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
            return row is not None
