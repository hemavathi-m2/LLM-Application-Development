
import os
import hashlib
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from tenacity import retry, stop_after_attempt, wait_exponential
from google import genai

from app.database import engine, get_db
from app.models import Base, Session as ChatSession, Message, APIRequestLog
from app.auth import verify_api_key


load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

Base.metadata.create_all(bind=engine)

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODEL = os.getenv("MODEL", "gemini-3.5-flash-lite")

MAX_MESSAGES_PER_HOUR = 20

INPUT_COST_PER_MILLION = 0.30
OUTPUT_COST_PER_MILLION = 2.50


def check_rate_limit(db: Session, api_key: str):
    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)

    request_count = db.query(APIRequestLog).filter(
        APIRequestLog.api_key_hash == api_key_hash,
        APIRequestLog.created_at >= one_hour_ago
    ).count()

    if request_count >= MAX_MESSAGES_PER_HOUR:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": "3600"}
        )

    log = APIRequestLog(api_key_hash=api_key_hash)
    db.add(log)
    db.commit()


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=4)
)
def generate_response(history):
    return client.models.generate_content_stream(
        model=MODEL,
        contents=history
    )


@app.post("/sessions")
def create_session(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    new_session = ChatSession()

    db.add(new_session)
    db.commit()
    db.refresh(new_session)

    return {"session_id": new_session.id}


@app.get("/sessions")
def get_sessions(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    sessions = db.query(ChatSession).order_by(
        ChatSession.id
    ).all()

    return [
        {"id": session.id}
        for session in sessions
    ]


@app.get("/usage")
def get_usage(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    sessions = db.query(ChatSession).all()

    total_tokens = sum(
        session.total_tokens or 0
        for session in sessions
    )

    total_cost = sum(
        float(session.total_cost or 0)
        for session in sessions
    )

    return {
        "total_sessions": len(sessions),
        "total_tokens": total_tokens,
        "total_cost": round(total_cost, 8)
    }


@app.get("/sessions/{session_id}/messages")
def get_messages(
    session_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.id).all()

    return [
        {
            "role": item.role,
            "content": item.content
        }
        for item in messages
    ]


@app.post("/sessions/{session_id}/chat")
def chat(
    session_id: int,
    message: str,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    check_rate_limit(db, api_key)

    user_tokens = client.models.count_tokens(
        model=MODEL,
        contents=message
    ).total_tokens

    user_message = Message(
        session_id=session_id,
        role="user",
        content=message,
        tokens=user_tokens
    )

    db.add(user_message)
    db.commit()

    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.id).all()

    history = []

    for item in messages:
        role = "model" if item.role == "assistant" else "user"

        history.append({
            "role": role,
            "parts": [{"text": item.content}]
        })

    def stream_response():
        answer = ""

        try:
            for chunk in generate_response(history):
                if chunk.text:
                    answer += chunk.text
                    yield chunk.text

            input_tokens = client.models.count_tokens(
                model=MODEL,
                contents=history
            ).total_tokens

            output_tokens = client.models.count_tokens(
                model=MODEL,
                contents=answer
            ).total_tokens

            request_cost = (
                input_tokens * INPUT_COST_PER_MILLION
                + output_tokens * OUTPUT_COST_PER_MILLION
            ) / 1_000_000

            session.total_tokens = (
                (session.total_tokens or 0)
                + input_tokens
                + output_tokens
            )

            session.total_cost = (
                float(session.total_cost or 0) + request_cost
            )

            assistant_message = Message(
                session_id=session_id,
                role="assistant",
                content=answer,
                tokens=output_tokens
            )

            db.add(assistant_message)
            db.commit()

        except Exception as e:
            print("Gemini Error:", e)
            db.rollback()
            yield "\nSorry, something went wrong. Please try again."

        finally:
            db.close()

    return StreamingResponse(
        stream_response(),
        media_type="text/plain"
    )