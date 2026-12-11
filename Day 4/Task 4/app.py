
import os
import hashlib
import secrets

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

load_dotenv()

app = FastAPI()

database = {
    "users": [],
    "sessions": {}
}


def add_user(username, api_key):
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    database["users"].append({
        "username": username,
        "api_key_hash": key_hash,
        "request_count": 0
    })


add_user("Rahim", os.getenv("USER1_API_KEY", "rahim_key_12345"))
add_user("Arun", os.getenv("USER2_API_KEY", "arun_key_67890"))


async def get_db():
    return database


class FakeLLM:
    async def generate(self, message):
        return "Mock response: " + message


async def get_llm():
    return FakeLLM()


async def verify_api_key(
    x_api_key: str = Header(default=None),
    db=Depends(get_db)
):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key missing")

    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()

    for user in db["users"]:
        if secrets.compare_digest(key_hash, user["api_key_hash"]):
            user["request_count"] += 1
            return user["username"]

    raise HTTPException(status_code=403, detail="Invalid API key")


class ChatRequest(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=2000)


@app.exception_handler(HTTPException)
async def error_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "request_error",
            "detail": exc.detail
        }
    )


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/sessions/{session_id}")
async def create_session(
    session_id: str,
    username=Depends(verify_api_key),
    db=Depends(get_db)
):
    db["sessions"][session_id] = username
    return {"session_id": session_id}


@app.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    username=Depends(verify_api_key),
    db=Depends(get_db)
):
    if session_id not in db["sessions"]:
        raise HTTPException(status_code=404, detail="Session not found")

    return {"session_id": session_id}


@app.post("/chat")
async def chat(
    data: ChatRequest,
    username=Depends(verify_api_key),
    db=Depends(get_db),
    llm=Depends(get_llm)
):
    if data.session_id not in db["sessions"]:
        raise HTTPException(status_code=404, detail="Session not found")

    response = await llm.generate(data.message)

    return {"response": response}