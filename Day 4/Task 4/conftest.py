
import hashlib
import pytest

from fastapi.testclient import TestClient
from app import app, get_db, get_llm


@pytest.fixture
def test_db():
    return {
        "users": [
            {
                "username": "Rahim",
                "api_key_hash": hashlib.sha256(
                    "rahim_key_12345".encode()
                ).hexdigest(),
                "request_count": 0
            },
            {
                "username": "Arun",
                "api_key_hash": hashlib.sha256(
                    "arun_key_67890".encode()
                ).hexdigest(),
                "request_count": 0
            }
        ],
        "sessions": {}
    }


@pytest.fixture
def mock_llm():
    class MockLLM:
        async def generate(self, message):
            return "Mock response: " + message

    return MockLLM()


@pytest.fixture
def client(test_db, mock_llm):
    async def override_db():
        return test_db

    async def override_llm():
        return mock_llm

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_llm] = override_llm

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()