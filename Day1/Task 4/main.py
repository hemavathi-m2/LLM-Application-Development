
import os
import json
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import tiktoken
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google import genai

load_dotenv()

# Load configuration
with open("config.json", "r") as file:
    config = json.load(file)

MODEL = config["model"]
CONTEXT_LIMIT = config["context_limit"]
DB_PATH = "usage.db"

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

app = FastAPI()


# Create SQLite table
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                model TEXT,
                estimated_tokens INTEGER,
                input_tokens INTEGER,
                output_tokens INTEGER,
                total_tokens INTEGER,
                cost REAL
            )
        """)


init_db()


# Estimate tokens using tiktoken
def count_tokens(messages, model):
    encoding = tiktoken.get_encoding("cl100k_base")

    text = ""

    for message in messages:
        text += message["role"] + " "
        text += message["content"] + " "

    return len(encoding.encode(text))


# Calculate cost
def calculate_cost(input_tokens, output_tokens):
    input_cost = (
        input_tokens * config["input_price_per_million"] / 1_000_000
    )

    output_cost = (
        output_tokens * config["output_price_per_million"] / 1_000_000
    )

    return input_cost + output_cost


class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(request: ChatRequest):

    messages = [
        {
            "role": "user",
            "content": request.message
        }
    ]

    # Estimate before API call
    estimated_tokens = count_tokens(messages, MODEL)

    if estimated_tokens > CONTEXT_LIMIT:
        raise HTTPException(
            status_code=413,
            detail="Request exceeds context limit"
        )

    # Gemini API call
    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=request.message
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))

    # Actual token usage from Gemini
    usage = response.usage_metadata

    actual_input = usage.prompt_token_count
    actual_output = usage.candidates_token_count

    total_tokens = actual_input + actual_output

    cost = calculate_cost(actual_input, actual_output)

    # Save usage in SQLite
    timestamp = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).isoformat(timespec="seconds")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO usage_logs
            (timestamp, model, estimated_tokens,
             input_tokens, output_tokens, total_tokens, cost)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp,
            MODEL,
            estimated_tokens,
            actual_input,
            actual_output,
            total_tokens,
            cost
        ))

    return {
        "model": MODEL,
        "answer": response.text,
        "estimated_input_tokens": estimated_tokens,
        "actual_input_tokens": actual_input,
        "actual_output_tokens": actual_output,
        "total_tokens": total_tokens,
        "cost_usd": round(cost, 8)
    }


# Get today's usage
@app.get("/usage")
def get_usage():

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date().isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        result = conn.execute("""
            SELECT
                COALESCE(SUM(input_tokens), 0),
                COALESCE(SUM(output_tokens), 0),
                COALESCE(SUM(total_tokens), 0),
                COALESCE(SUM(cost), 0)
            FROM usage_logs
            WHERE substr(timestamp, 1, 10) = ?
        """, (today,)).fetchone()

    return {
        "date": today,
        "input_tokens": result[0],
        "output_tokens": result[1],
        "total_tokens": result[2],
        "total_cost_usd": round(result[3], 8)
    }