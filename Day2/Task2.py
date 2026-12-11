
import os
import asyncio
import time

from pathlib import Path
from openai import AsyncOpenAI
from dotenv import load_dotenv


# Load API key from .env
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

print(".env exists:", env_path.exists())
print("API Key Loaded:", bool(api_key))


# Initialize AsyncOpenAI with Gemini endpoint
client = AsyncOpenAI(
    api_key=api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

MODEL = "gemini-3.5-flash-lite"


# Limit concurrency to 3
semaphore = asyncio.Semaphore(2)


# Store execution times
timings = {}


# 10 sample questions
questions = [
    "What is Python?",
    "What is machine learning?",
    "Explain artificial intelligence.",
    "What is an API?",
    "Explain deep learning.",
    "What is an LLM?",
    "What is tokenization?",
    "What is RAG?",
    "What is a vector database?",
    "What is prompt engineering?"
]


# Async LLM call
async def ask(q):

    start_time = time.perf_counter()

    try:
        async with semaphore:

            # Simulate one failing call
            if q == "Explain deep learning.":
                raise RuntimeError("Simulated API failure")

            response = await client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "user", "content": q}
                ]
            )

            return response.choices[0].message.content

    finally:
        timings[q] = time.perf_counter() - start_time


# Sequential execution
async def run_sequential():

    global timings
    timings = {}

    print("\n========== SEQUENTIAL EXECUTION ==========")

    start = time.perf_counter()

    results = []

    for q in questions:

        try:
            result = await ask(q)
            results.append(result)

        except Exception as error:
            results.append(error)

    total_time = time.perf_counter() - start

    sequential_times = timings.copy()

    print(f"\nSequential Total Time: {total_time:.2f} seconds")

    return total_time, results, sequential_times


# Parallel execution
async def run_parallel():

    global timings
    timings = {}

    print("\n========== PARALLEL EXECUTION ==========")

    start = time.perf_counter()

    results = await asyncio.gather(
        *(ask(q) for q in questions),
        return_exceptions=True
    )

    total_time = time.perf_counter() - start

    parallel_times = timings.copy()

    print(f"\nParallel Total Time: {total_time:.2f} seconds")

    return total_time, results, parallel_times


# Print result table
def print_table(questions, results, timings):

    print("\nQuestion | Status | Time")
    print("-" * 75)

    for q, result in zip(questions, results):

        elapsed = timings.get(q, 0)

        if isinstance(result, Exception):

            status = "Failed"

            print(f"{q:<32} | {status:<7} | {elapsed:.2f} s")
            print(f"  Error: {type(result).__name__}: {result}")

        else:

            status = "Success"

            print(f"{q:<32} | {status:<7} | {elapsed:.2f} s")


# Main execution
async def main():

    try:
        # Sequential execution
        seq_time, seq_results, seq_times = await run_sequential()

        print_table(questions, seq_results, seq_times)

        # Parallel execution
        par_time, par_results, par_times = await run_parallel()

        print_table(questions, par_results, par_times)

        # Time comparison
        print("\n========== TIME COMPARISON ==========")

        print(f"Sequential: {seq_time:.2f} seconds")
        print(f"Parallel (limit 3): {par_time:.2f} seconds")
        print(f"Time Saved: {seq_time - par_time:.2f} seconds")

    finally:
        await client.close()


# Run program
if __name__ == "__main__":
    asyncio.run(main())
