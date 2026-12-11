import os
import json
import asyncio
from dotenv import load_dotenv
from openai import OpenAI

# 1. Load API key
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("Gemini API key not found!")

# 2. Gemini client
client = OpenAI(
    api_key=API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

# Use the same model as your working test_api.py
MODEL = "gemini-3.5-flash"


# 3. Sample database
orders = {
    1001: {"status": "Shipped", "amount": 1500},
    1002: {"status": "Delivered", "amount": 2500}
}

customers = {
    5: {"name": "Arun", "city": "Hyderabad"}
}


# 4. Tool functions
def get_order_status(order_id):
    if order_id not in orders:
        raise ValueError(f"Order {order_id} not found")

    return orders[order_id]


def get_customer_info(customer_id):
    if customer_id not in customers:
        raise ValueError(f"Customer {customer_id} not found")

    return customers[customer_id]


# 5. Tool descriptions
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Get order status using order ID",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer"}
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_customer_info",
            "description": "Get customer information using customer ID",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "integer"}
                },
                "required": ["customer_id"]
            }
        }
    }
]


# 6. Execute tool and handle errors
async def execute_tool_call(tool_call):

    tool_id = tool_call.id
    tool_name = tool_call.function.name

    try:
        arguments = json.loads(tool_call.function.arguments)

        if not isinstance(arguments, dict):
            raise ValueError("Arguments must be a JSON object")

        if tool_name == "get_order_status":

            if set(arguments) != {"order_id"}:
                raise ValueError("Invalid or missing order_id")

            order_id = arguments["order_id"]

            if type(order_id) is not int:
                raise ValueError("order_id must be an integer")

            result = await asyncio.to_thread(
                get_order_status, order_id
            )

        elif tool_name == "get_customer_info":

            if set(arguments) != {"customer_id"}:
                raise ValueError("Invalid or missing customer_id")

            customer_id = arguments["customer_id"]

            if type(customer_id) is not int:
                raise ValueError("customer_id must be an integer")

            result = await asyncio.to_thread(
                get_customer_info, customer_id
            )

        else:
            raise ValueError(f"Unknown tool: {tool_name}")

        content = json.dumps(result)

    except Exception as error:
        content = json.dumps({"error": str(error)})

    return {
        "role": "tool",
        "tool_call_id": tool_id,
        "content": content
    }


# 7. Main parallel tool calling
async def ask_model(question):

    messages = [
        {
            "role": "system",
            "content": (
                "You are a customer support assistant. "
                "Use all relevant tools. "
                "When multiple independent tools are needed, "
                "request them together in one response. "
                "If a tool returns an error, explain it politely."
            )
        },
        {"role": "user", "content": question}
    ]

    for _ in range(5):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message

        if not assistant_message.tool_calls:
            print("\nFinal Assistant Message:")
            print(assistant_message.content)
            return

        calls = assistant_message.tool_calls

        print("\nTool calls in one round:", len(calls))

        for call in calls:
            print("Tool:", call.function.name)
            print("Tool Call ID:", call.id)

        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        # Run independent tools concurrently
        results = await asyncio.gather(
            *[execute_tool_call(call) for call in calls]
        )

        for result in results:
            print("Tool Result:", result["content"])

        messages.extend(results)

    print("Maximum tool rounds reached.")


# 8. Test four error cases
async def test_error_cases():

    from types import SimpleNamespace

    test_cases = [
        ("Unknown order", "get_order_status",
         {"order_id": 9999}),

        ("Missing argument", "get_order_status",
         {}),

        ("Invalid argument", "get_order_status",
         {"order_id": "abc"}),

        ("Unknown tool", "delete_order",
         {"order_id": 1001})
    ]

    for number, (title, name, arguments) in enumerate(
        test_cases, start=1
    ):

        print(f"\n========== ERROR TEST {number} ==========")
        print(title)

        fake_call = SimpleNamespace(
            id=f"test_{number}",
            function=SimpleNamespace(
                name=name,
                arguments=json.dumps(arguments)
            )
        )

        result = await execute_tool_call(fake_call)

        print("Tool Result:", result["content"])

        # Send the error result to Gemini
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful customer support assistant. "
                        "Explain errors politely and suggest corrections."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"The tool {name} received "
                        f"{json.dumps(arguments)}. "
                        f"Tool result: {result['content']}. "
                        "Explain this error and suggest the next step."
                    )
                }
            ]
        )

        print("\nFinal Assistant Message:")
        print(response.choices[0].message.content)

# 9. Main program
async def main():

    print("WEEK 5 - DAY 3 - TASK 1")

    print("\n1. PARALLEL TOOL CALLING")

    await ask_model(
        "Check the status of orders 1001 and 1002 "
        "and get customer 5 information. "
        "Call all three independent tools together."
    )

    print("\n2. ERROR HANDLING TESTS")

    await test_error_cases()


if __name__ == "__main__":
    asyncio.run(main())