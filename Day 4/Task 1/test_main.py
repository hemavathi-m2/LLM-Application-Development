
import main
from fastapi.testclient import TestClient


class FakeModels:
    async def generate_content(self, model, contents):
        return type("Response", (), {"text": "This is a fake response"})()


class FakeAio:
    def __init__(self):
        self.models = FakeModels()


class FakeClient:
    def __init__(self):
        self.aio = FakeAio()


def test_chat_with_fake_client():
    fake_client = FakeClient()

    def override_get_llm_client():
        return fake_client

    main.app.dependency_overrides[main.get_llm_client] = override_get_llm_client

    with TestClient(main.app) as client:
        response = client.post(
            "/chat",
            params={"message": "Hello"}
        )

    assert response.status_code == 200
    assert response.json() == {
        "response": "This is a fake response"
    }

    main.app.dependency_overrides.clear()


def test_llm_client_is_shared(monkeypatch):
    fake_client = FakeClient()
    created = []

    def create_client(api_key):
        created.append(api_key)
        return fake_client

    monkeypatch.setattr(main.genai, "Client", create_client)

    main.get_llm_client.cache_clear()

    first = main.get_llm_client()
    second = main.get_llm_client()

    assert first is second
    assert len(created) == 1

    main.get_llm_client.cache_clear()