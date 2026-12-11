
import os
import uuid
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

load_dotenv()


class Settings:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = "gemini-3.5-flash-lite"


@lru_cache
def get_settings():
    return Settings()


@lru_cache
def get_llm_client():
    settings = get_settings()
    return genai.Client(api_key=settings.api_key)


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class ChatRequest(BaseModel):
    session_id: str
    message: str


sessions = {}


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex[:4])

    if exc.status_code == 404:
        error = "not_found"
    elif exc.status_code == 413:
        error = "too_large"
    elif exc.status_code == 502:
        error = "upstream_error"
    else:
        error = "http_error"

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": error,
            "detail": exc.detail,
            "request_id": request_id
        }
    )


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    return {"session_id": session_id}


@app.post("/sessions/{session_id}")
async def create_session(session_id: str):
    sessions[session_id] = True
    return {"session_id": session_id}


@app.post("/chat")
async def chat(
    data: ChatRequest,
    client=Depends(get_llm_client),
    settings=Depends(get_settings)
):
    if len(data.message) > 2000:
        raise HTTPException(
            status_code=413,
            detail="Message too long"
        )

    if data.session_id not in sessions:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    try:
        response = await client.aio.models.generate_content(
            model=settings.model,
            contents=data.message
        )

        return {"response": response.text}

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="LLM service failed"
        )