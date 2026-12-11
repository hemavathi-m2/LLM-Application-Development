
import os
import hashlib
import secrets
import aiosqlite

from dotenv import load_dotenv
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException, Depends

load_dotenv()

DATABASE = "auth.db"


async def create_database():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT,
                api_key_hash TEXT UNIQUE,
                request_count INTEGER DEFAULT 0
            )
        """)

        keys = [
            ("Rahim", os.getenv("USER1_API_KEY")),
            ("Arun", os.getenv("USER2_API_KEY"))
        ]

        for username, api_key in keys:
            if api_key:
                key_hash = hashlib.sha256(api_key.encode()).hexdigest()

                await db.execute(
                    "INSERT OR IGNORE INTO users (username, api_key_hash) VALUES (?, ?)",
                    (username, key_hash)
                )

        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_database()
    yield


app = FastAPI(lifespan=lifespan)


async def verify_api_key(x_api_key: str = Header(default=None)):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key missing")

    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()

    async with aiosqlite.connect(DATABASE) as db:
        cursor = await db.execute(
            "SELECT id, api_key_hash FROM users"
        )
        users = await cursor.fetchall()

        for user_id, stored_hash in users:
            if secrets.compare_digest(key_hash, stored_hash):
                await db.execute(
                    "UPDATE users SET request_count = request_count + 1 WHERE id = ?",
                    (user_id,)
                )
                await db.commit()
                return user_id

    raise HTTPException(status_code=403, detail="Invalid API key")


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/chat")
async def chat(user_id: int = Depends(verify_api_key)):
    return {
        "message": "Chat access successful",
        "user_id": user_id
    }


@app.get("/usage")
async def usage(user_id: int = Depends(verify_api_key)):
    async with aiosqlite.connect(DATABASE) as db:
        cursor = await db.execute(
            "SELECT request_count FROM users WHERE id = ?",
            (user_id,)
        )
        result = await cursor.fetchone()

    return {"request_count": result[0]}
