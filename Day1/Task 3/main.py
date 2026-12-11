
import os
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from google import genai
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL = "gemini-3.5-flash-lite"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.post("/chat/stream")
async def chat_stream(request: Request):

    body = await request.json()
    prompt = body.get("message", "Explain artificial intelligence.")

    async def generate():
        try:
            stream = await client.aio.models.generate_content_stream(
                model=MODEL,
                contents=prompt
            )

            async for chunk in stream:

                if await request.is_disconnected():
                    print("Client disconnected")
                    return

                if chunk.text:
                    # SSE format: each line starts with data:
                    lines = chunk.text.splitlines()

                    for line in lines:
                        yield f"data: {line}\n"

                    yield "\n"

            # Final event
            if not await request.is_disconnected():
                yield "data: [DONE]\n\n"

        except asyncio.CancelledError:
            print("Streaming cancelled by client")
            raise

        except Exception as e:
            if not await request.is_disconnected():
                yield f"data: Error: {str(e)}\n\n"
                yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )