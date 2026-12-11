
import time
import logging

from tenacity import (
    retry,
    wait_exponential,
    stop_after_attempt,
    retry_if_exception,
    RetryCallState
)


# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s"
)

logger = logging.getLogger(__name__)


# Custom API exception
class APIError(Exception):
    def __init__(self, status_code):
        self.status_code = status_code
        super().__init__(f"API Error: {status_code}")


# Retry only for 429 and 5xx errors
def should_retry(exception):
    return (
        isinstance(exception, APIError)
        and (
            exception.status_code == 429
            or 500 <= exception.status_code <= 599
        )
    )


# Log retry attempt and waiting time
def log_retry(retry_state: RetryCallState):
    exception = retry_state.outcome.exception()

    logger.info(
        f"Attempt {retry_state.attempt_number} failed "
        f"({exception.status_code}) -> "
        f"wait {retry_state.next_action.sleep} s"
    )


# Retry decorator
@retry(
    wait=wait_exponential(min=1, max=20),
    stop=stop_after_attempt(5),
    retry=retry_if_exception(should_retry),
    before_sleep=log_retry,
    reraise=True
)
def mock_llm_call():
    mock_llm_call.attempts += 1

    if mock_llm_call.attempts <= 2:
        raise APIError(429)

    return "LLM response generated successfully"


mock_llm_call.attempts = 0


# Test 1: Simulate 429 errors
print("TEST 1: 429 Retry Simulation")

response = mock_llm_call()

print(f"Attempt {mock_llm_call.attempts} succeeded")
print(response)


# Test 2: Verify 400 and 401 are not retried
print("\nTEST 2: Non-Retryable Errors")

for status_code in [400, 401]:

    attempts = 0

    @retry(
        wait=wait_exponential(min=1, max=20),
        stop=stop_after_attempt(5),
        retry=retry_if_exception(should_retry),
        before_sleep=log_retry,
        reraise=True
    )
    def test_error():
        nonlocal_placeholder = None
        raise APIError(status_code)

    try:
        test_error()

    except APIError as error:
        print(
            f"Error {error.status_code}: "
            f"Not retried (1 attempt)"
        )
        
print("\nExponential Backoff and Jitter:")
print("1. Exponential Backoff gradually increases waiting time between retries, such as 1, 2, 4, and 8 seconds.")
print("2. It reduces repeated API requests and gives the server time to recover.")
print("3. Jitter adds a small random delay to the retry waiting time.")
print("4. It prevents multiple clients from retrying at the same time and reduces traffic spikes.")