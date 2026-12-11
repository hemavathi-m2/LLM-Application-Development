
import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"

system_prompt = "You are a helpful assistant. Use the conversation history to answer questions."


print("Stateless Test")

response1 = client.models.generate_content(
    model=MODEL,
    contents="My name is Arun."
)

print("First call:", response1.text)


response2 = client.models.generate_content(
    model=MODEL,
    contents="What is my name?"
)

print("Second call:", response2.text)


class Conversation:

    def __init__(self):
        self.messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

    def add_message(self, role, content):
        self.messages.append({
            "role": role,
            "content": content
        })

    def chat(self, message):

        self.add_message("user", message)

        history = []

        for item in self.messages[1:]:
            role = "model" if item["role"] == "assistant" else "user"

            history.append(
                types.Content(
                    role=role,
                    parts=[types.Part(text=item["content"])]
                )
            )

        response = client.models.generate_content(
            model=MODEL,
            contents=history,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt
            )
        )

        reply = response.text

        self.add_message("assistant", reply)

        history_text = "\n".join(
            item["role"] + ": " + item["content"]
            for item in self.messages
        )

        token_result = client.models.count_tokens(
            model=MODEL,
            contents=history_text
        )

        print("History tokens:", token_result.total_tokens)

        return reply

    def save(self, filename):
        with open(filename, "w") as file:
            json.dump(self.messages, file, indent=4)

    def load(self, filename):
        with open(filename, "r") as file:
            self.messages = json.load(file)


print("\nConversation Memory Test")

conversation = Conversation()

questions = [
    "My name is Arun.",
    "I am learning Python.",
    "What is my name?",
    "What am I learning?",
    "I am building a FastAPI project.",
    "Summarize what you know about me."
]

for question in questions:
    print("\nUser:", question)

    reply = conversation.chat(question)

    print("Assistant:", reply)


conversation.save("conversation.json")
print("\nConversation saved.")

new_conversation = Conversation()
new_conversation.load("conversation.json")

print("Conversation loaded.")
print("Total messages:", len(new_conversation.messages))