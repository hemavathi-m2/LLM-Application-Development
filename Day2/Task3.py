
import os
import json

from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv


# Load API key
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")


# Initialize Gemini using OpenAI SDK
client = OpenAI(
    api_key=api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

MODEL = "gemini-3.5-flash-lite"


# Weather dictionary
weather_data = {
    "Chennai": {
        "temperature": 31,
        "condition": "light rain"
    },
    "Bangalore": {
        "temperature": 25,
        "condition": "cloudy"
    },
    "Mumbai": {
        "temperature": 30,
        "condition": "sunny"
    }
}


# Python function
def get_weather(city):

    return weather_data.get(
        city,
        {"error": "Weather data not available"}
    )


# Define tool schema
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get weather information for a given city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "Name of the city"
                    }
                },
                "required": ["city"]
            }
        }
    }
]


# First LLM call
messages = [
    {
        "role": "user",
        "content": "Is it raining in Chennai?"
    }
]


response = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    tools=tools,
    tool_choice="auto"
)


# Detect tool calls
assistant_message = response.choices[0].message

if assistant_message.tool_calls:

    messages.append(assistant_message)

    for tool_call in assistant_message.tool_calls:

        function_name = tool_call.function.name
        arguments = json.loads(tool_call.function.arguments)

        print(
            f"Tool requested: {function_name}({json.dumps(arguments)})"
        )

        # Execute Python function
        if function_name == "get_weather":

            result = get_weather(**arguments)

            # Append tool result
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })

    # Second LLM call
    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages
    )

    print("\nFinal:", final_response.choices[0].message.content)

else:
    print("No tool call was requested.")
    print("Response:", assistant_message.content)


client.close()
