
from fastapi.testclient import TestClient
from main import app, get_llm_client


class FakeModels:
    async def generate_content(self, model, contents):
        raise Exception("LLM failed")


class FakeAio:
    def __init__(self):
        self.models = FakeModels()


class FakeClient:
    def __init__(self):
        self.aio = FakeAio()


def override_client():
    return FakeClient()


def test_upstream_failure():
    app.dependency_overrides[get_llm_client] = override_client

    with TestClient(app) as client:
        client.post("/sessions/test123")

        response = client.post(
            "/chat",
            json={
                "session_id": "test123",
                "message": "Hello"
            }
        )

    app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json()["error"] == "upstream_error"
    assert response.json()["detail"] == "LLM service failed"