
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"

SYSTEM_BUDGET = 500
HISTORY_BUDGET = 3000
CONTEXT_BUDGET = 2000
OUTPUT_BUDGET = 1000

N = 5
system_prompt = "You are a helpful assistant."


def get_token_count(text):
    result = client.models.count_tokens(
        model=MODEL,
        contents=text
    )
    return result.total_tokens


def check_budget(system_prompt, history, context=""):
    system_tokens = get_token_count(system_prompt)
    history_tokens = get_token_count(history)
    context_tokens = get_token_count(context) if context else 0

    if system_tokens > SYSTEM_BUDGET:
        raise ValueError("System prompt exceeds token budget")

    if history_tokens > HISTORY_BUDGET:
        raise ValueError("History exceeds token budget")

    if context_tokens > CONTEXT_BUDGET:
        raise ValueError("Context exceeds token budget")


def sliding_window(system_prompt, history, n):
    summary = []

    if history and history[0].startswith("SUMMARY:"):
        summary = [history[0]]
        recent_messages = history[1:][-n:]
    else:
        recent_messages = history[-n:]

    return [system_prompt] + summary + recent_messages


def summarize_history(old_messages):
    summary_prompt = """
    Summarise the following conversation.
    Preserve customer names, order IDs and important facts.
    Do not remove important information.
    """

    messages_text = "\n".join(old_messages)

    check_budget(summary_prompt, messages_text)

    prompt = f"""
    {summary_prompt}

    Conversation:
    {messages_text}
    """

    prompt_tokens = get_token_count(prompt)

    if prompt_tokens + OUTPUT_BUDGET > 6500:
        raise ValueError("Total token budget exceeded")

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            max_output_tokens=OUTPUT_BUDGET
        )
    )

    return "SUMMARY: " + response.text


def should_summarize(history):
    history_text = "\n".join(history)
    token_count = get_token_count(history_text)

    return token_count > 2000


def trim_history(history):
    while should_summarize(history):
        old_messages = history[:-N]

        if not old_messages:
            break

        batch = []

        for message in old_messages:
            test_batch = batch + [message]

            if get_token_count("\n".join(test_batch)) > HISTORY_BUDGET:
                break

            batch = test_batch

        if not batch:
            raise ValueError("One message exceeds history budget")

        summary = summarize_history(batch)

        history = [summary] + history[len(batch):]

    return history


def chat(history, context=""):
    messages = sliding_window(system_prompt, history, N)

    history_text = "\n".join(messages[1:])

    check_budget(system_prompt, history_text, context)

    prompt = f"""
    {system_prompt}

    Context:
    {context}

    Conversation:
    {history_text}
    """

    prompt_tokens = get_token_count(prompt)

    if prompt_tokens + OUTPUT_BUDGET > 6500:
        raise ValueError("Total token budget exceeded")

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            max_output_tokens=OUTPUT_BUDGET
        )
    )

    return response.text


history = []

for turn in range(1, 21):
    if turn == 1:
        message = "My name is John. My order ID is ORD123. "
    else:
        message = f"Turn {turn}: "

    message += (
        "The customer discussed the delivery status "
        "and asked for an update. " * 25
    )

    history.append(message)


before_tokens = get_token_count("\n".join(history))
print("Turn 20: Before trimming:", before_tokens, "tokens")


history = trim_history(history)


after_tokens = get_token_count("\n".join(history))
print("After summarising:", after_tokens, "tokens")


final_history = sliding_window(system_prompt, history, N)

print("System prompt retained:", final_history[0] == system_prompt)
print("Recent turns retained:", N)


summary_text = "\n".join(history)

print("Name preserved:", "John" in summary_text)
print("Order ID preserved:", "ORD123" in summary_text)


context = "The customer wants to know the delivery status of the order."

reply = chat(history, context)

print("Assistant response:", reply)