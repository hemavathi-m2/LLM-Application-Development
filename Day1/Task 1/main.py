import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL = "gemini-3.5-flash-lite"

def ask_gemini(prompt, system=None):
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config={
            "system_instruction": system,
            "temperature": 0,
            "max_output_tokens": 500
        }
    )

    return response


questions = [
    "What is machine learning?",
    "Explain Python in simple terms.",
    "What are the benefits of cloud computing?"
]

for question in questions:
    response = ask_gemini(question)

    print("\nQuestion:", question)
    print("Model:", MODEL)
    print("Answer:", response.text)
    print("Input tokens:", response.usage_metadata.prompt_token_count)
    print("Output tokens:", response.usage_metadata.candidates_token_count)