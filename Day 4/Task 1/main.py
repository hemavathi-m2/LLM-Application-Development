import os
from functools import lru_cache

import aiosqlite
from dotenv import load_dotenv
from fastapi import FastAPI, Depends
from google import genai

load_dotenv()


class Settings:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = "gemini-3.5-flash-lite"
        self.database = "chat.db"


@lru_cache
def get_settings():
    return Settings()


@lru_cache
def get_llm_client():
    settings = get_settings()
    return genai.Client(api_key=settings.api_key)


async def get_db():
    settings = get_settings()

    async with aiosqlite.connect(settings.database) as db:
        yield db


app = FastAPI()


@app.post("/chat")
async def chat(
    message: str,
    client=Depends(get_llm_client),
    db=Depends(get_db),
    settings=Depends(get_settings)
):
    response = await client.aio.models.generate_content(
        model=settings.model,
        contents=message
    )

    return {"response": response.text}