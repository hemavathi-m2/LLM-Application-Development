
import os
import time
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL = "gemini-3.5-flash-lite"
PROMPT = "Explain artificial intelligence and its applications in simple terms."


# Non-streaming response
start = time.time()

response = client.models.generate_content(
    model=MODEL,
    contents=PROMPT
)

non_streaming_time = time.time() - start
non_streaming_text = response.text

print("Non-streaming response:")
print(non_streaming_text)
print(f"Total time: {non_streaming_time:.2f} seconds")


# Streaming response
start = time.time()
first_token_time = None
streaming_text = ""

print("\nStreaming response:")

try:
    stream = client.models.generate_content_stream(
        model=MODEL,
        contents=PROMPT
    )

    for chunk in stream:
        if chunk.text:
            if first_token_time is None:
                first_token_time = time.time() - start

            streaming_text += chunk.text
            print(chunk.text, end="", flush=True)

except Exception as e:
    print("\nStreaming interrupted:", e)

streaming_total_time = time.time() - start

print("\n\nStreaming first token time:",
      f"{first_token_time:.2f} seconds" if first_token_time is not None else "No token received")

print("Streaming total time:",
      f"{streaming_total_time:.2f} seconds")

print("\nStreaming text collection:",
      "Successful" if streaming_text.strip() else "Failed")

print("Streaming text length:", len(streaming_text))