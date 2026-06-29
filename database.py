import os
import aiosqlite

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "data", "crypto.db")


async def create_tables():
    async with aiosqlite.connect(DATABASE) as db:

        # Joueurs
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            cash REAL NOT NULL
        )
        """)

        # Portefeuille
        await db.execute("""
        CREATE TABLE IF NOT EXISTS portfolio (
            user_id INTEGER,
            coin TEXT,
            amount REAL,
            PRIMARY KEY (user_id, coin)
        )
        """)

        # Historique des prix
        await db.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            coin TEXT NOT NULL,
            price REAL NOT NULL,
            time TEXT NOT NULL
        )
        """)

        # Message du marché
        await db.execute("""
        CREATE TABLE IF NOT EXISTS market_message (
            id INTEGER PRIMARY KEY,
            channel_id INTEGER,
            message_id INTEGER
        )
        """)

        await db.commit()


# ---------------- USERS ---------------- #

async def create_user(user_id):
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users(id, cash) VALUES(?, ?)",
            (user_id, 10000)
        )
        await db.commit()


async def user_exists(user_id):
    async with aiosqlite.connect(DATABASE) as db:
        cursor = await db.execute(
            "SELECT id FROM users WHERE id = ?",
            (user_id,)
        )
        return await cursor.fetchone() is not None


async def get_cash(user_id):
    async with aiosqlite.connect(DATABASE) as db:
        cursor = await db.execute(
            "SELECT cash FROM users WHERE id = ?",
            (user_id,)
        )
        row = await cursor.fetchone()
        return row[0] if row else 0


async def set_cash(user_id, cash):
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute(
            "UPDATE users SET cash = ? WHERE id = ?",
            (cash, user_id)
        )
        await db.commit()


# ---------------- PORTFOLIO ---------------- #

async def get_coin_amount(user_id, coin):
    async with aiosqlite.connect(DATABASE) as db:
        cursor = await db.execute(
            "SELECT amount FROM portfolio WHERE user_id=? AND coin=?",
            (user_id, coin)
        )
        row = await cursor.fetchone()
        return row[0] if row else 0


async def set_coin_amount(user_id, coin, amount):
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""
        INSERT INTO portfolio(user_id, coin, amount)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, coin)
        DO UPDATE SET amount = excluded.amount
        """, (user_id, coin, amount))
        await db.commit()


async def get_portfolio(user_id):
    async with aiosqlite.connect(DATABASE) as db:
        cursor = await db.execute(
            "SELECT coin, amount FROM portfolio WHERE user_id=?",
            (user_id,)
        )
        return await cursor.fetchall()


# ---------------- HISTORY ---------------- #

async def add_history(coin, price, time):
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute(
            "INSERT INTO history(coin, price, time) VALUES(?, ?, ?)",
            (coin, price, time)
        )
        await db.commit()


async def get_history(coin, limit=100):
    async with aiosqlite.connect(DATABASE) as db:
        cursor = await db.execute("""
        SELECT price
        FROM history
        WHERE coin=?
        ORDER BY id DESC
        LIMIT ?
        """, (coin, limit))

        rows = await cursor.fetchall()
        rows.reverse()  # du plus ancien au plus récent
        return rows


# ---------------- MARKET MESSAGE ---------------- #

async def save_market_message(channel_id, message_id):
    async with aiosqlite.connect(DATABASE) as db:

        await db.execute("DELETE FROM market_message")

        await db.execute(
            "INSERT INTO market_message(channel_id, message_id) VALUES(?, ?)",
            (channel_id, message_id)
        )

        await db.commit()


async def get_market_message():
    async with aiosqlite.connect(DATABASE) as db:

        cursor = await db.execute(
            "SELECT channel_id, message_id FROM market_message LIMIT 1"
        )

        return await cursor.fetchone()