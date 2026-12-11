
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    message: str
    reply: str


@app.get("/sessions/{session_id}")
def get_session(session_id: str):
    return {
        "session_id": session_id,
        "status": "Session found"
    }



@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    validated_request = ChatRequest.model_validate(
        request.model_dump()
    )

    response = ChatResponse(
        message=validated_request.message,
        reply="Message received successfully"
    )
    return response