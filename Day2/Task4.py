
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


# Initialize Gemini
client = OpenAI(
    api_key=api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

MODEL = "gemini-3.5-flash-lite"


# Sample order data
orders = {
    "ORD101": {
        "status": "Shipped",
        "estimated_delivery": "December 5, 2026"
    },
    "ORD102": {
        "status": "Processing",
        "estimated_delivery": "December 7, 2026"
    }
}


# Sample customer data
customers = {
    "CUST101": {
        "name": "Arun",
        "email": "arun@example.com",
        "membership": "Gold"
    },
    "CUST102": {
        "name": "Priya",
        "email": "priya@example.com",
        "membership": "Silver"
    }
}


# Tool 1: Get order status
def get_order_status(order_id):

    return orders.get(
        order_id,
        {"error": "Order not found"}
    )


# Tool 2: Get customer details
def get_customer(customer_id):

    return customers.get(
        customer_id,
        {"error": "Customer not found"}
    )


# Tool 3: Calculate discount
def calculate_discount(amount, percent):

    discount = amount * percent / 100
    final_amount = amount - discount

    return {
        "original_amount": amount,
        "discount_percent": percent,
        "discount_amount": round(discount, 2),
        "final_amount": round(final_amount, 2)
    }


# Tool schemas
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": (
                "Use this tool when the user asks about an order's "
                "status or estimated delivery date. "
                "It returns the order status and estimated delivery date."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The customer's order ID"
                    }
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_customer",
            "description": (
                "Use this tool when the user asks for customer details "
                "using a customer ID. "
                "It returns the customer's name, email and membership type."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "The customer's unique ID"
                    }
                },
                "required": ["customer_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_discount",
            "description": (
                "Use this tool when the user asks to calculate a discount "
                "for a given amount and percentage. "
                "It returns the discount amount and final amount after discount."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "Original price or amount"
                    },
                    "percent": {
                        "type": "number",
                        "description": "Discount percentage"
                    }
                },
                "required": ["amount", "percent"]
            }
        }
    }
]


# Map tool names to Python functions
available_functions = {
    "get_order_status": get_order_status,
    "get_customer": get_customer,
    "calculate_discount": calculate_discount
}


# Reusable tool loop
def run_tool_loop(question):

    print("\n" + "=" * 70)
    print("USER:", question)

    messages = [
        {
            "role": "user",
            "content": question
        }
    ]

    MAX_ROUNDS = 5

    for round_number in range(1, MAX_ROUNDS + 1):

        print(f"\n--- LLM Round {round_number} ---")

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message

        # If no tool calls, model returned final text
        if not assistant_message.tool_calls:

            messages.append(
                assistant_message.model_dump(exclude_none=True)
            )

            print("\nFINAL ANSWER:")
            print(assistant_message.content)

            break

        # Append assistant tool-call message
        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        # Execute requested tools
        for tool_call in assistant_message.tool_calls:

            function_name = tool_call.function.name

            arguments = json.loads(
                tool_call.function.arguments
            )

            print(
                f"\nTool requested: {function_name}({json.dumps(arguments)})"
            )

            if function_name in available_functions:

                function = available_functions[function_name]

                result = function(**arguments)

            else:

                result = {"error": "Unknown tool"}

            print("Tool result:", result)

            # Append tool result to message list
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })

    else:

        print("\nMaximum tool rounds reached.")

    # Print complete conversation
    print("\n========== FULL MESSAGE LIST ==========")

    print(
        json.dumps(
            messages,
            indent=2,
            ensure_ascii=False,
            default=str
        )
    )


# Five test questions
test_questions = [
    "What is the status of order ORD101?",
    "Get the details of customer CUST101.",
    "Calculate a 10% discount on an amount of 2000.",
    "What is the status of order ORD102 and what is the membership of customer CUST102?",
    "What is the difference between Python and Java?"
]


# Run all five questions
for question in test_questions:

    run_tool_loop(question)


# Close client
client.close()
