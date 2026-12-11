from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models import Session, Message
from app.auth import verify_api_key
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("MODEL")
MAX_HISTORY_TOKENS = 2000


class ChatRequest(BaseModel):
    session_id: int
    message: str

def count_tokens(content):
    result = client.models.count_tokens(
        model=MODEL,
        contents=content
    )
    return result.total_tokens


app = FastAPI()


@app.post("/sessions")
def create_session(
    db: DBSession = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    session = Session()

    db.add(session)
    db.commit()
    db.refresh(session)

    return {
        "id": session.id,
        "created_at": session.created_at
    }
@app.get("/sessions/{session_id}/messages")
def get_messages(
    session_id: int,
    db: DBSession = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    session = db.query(Session).filter(Session.id == session_id).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at).all()

    return [
        {
            "id": message.id,
            "role": message.role,
            "content": message.content,
            "tokens": message.tokens,
            "created_at": message.created_at
        }
        for message in messages
    ]
@app.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    db: DBSession = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    session = db.query(Session).filter(Session.id == session_id).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    db.delete(session)
    db.commit()

    return {"message": "Session deleted successfully"}

@app.post("/chat")
def chat(
    request: ChatRequest,
    db: DBSession = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    session = db.query(Session).filter(
        Session.id == request.session_id
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = db.query(Message).filter(
        Message.session_id == request.session_id
    ).order_by(Message.created_at).all()

    history = []
    token_counts = []

    for message in messages:
        tokens = message.tokens

        if tokens is None:
            tokens = count_tokens(message.content)
            message.tokens = tokens

        history.append({
            "role": message.role,
            "parts": [{"text": message.content}]
        })

        token_counts.append(tokens)

    user_tokens = count_tokens(request.message)

    history.append({
        "role": "user",
        "parts": [{"text": request.message}]
    })

    token_counts.append(user_tokens)

    total_tokens = sum(token_counts)

    while total_tokens > MAX_HISTORY_TOKENS and len(history) > 1:
        history.pop(0)
        total_tokens -= token_counts.pop(0)

    response = client.models.generate_content(
        model=MODEL,
        contents=history
    )

    answer = response.text
    assistant_tokens = count_tokens(answer)

    user_message = Message(
        session_id=request.session_id,
        role="user",
        content=request.message,
        tokens=user_tokens
    )

    assistant_message = Message(
        session_id=request.session_id,
        role="assistant",
        content=answer,
        tokens=assistant_tokens
    )

    db.add(user_message)
    db.add(assistant_message)
    db.commit()

    return {
        "response": answer,
        "total_tokens": total_tokens + assistant_tokens
    }