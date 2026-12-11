
def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_missing_api_key(client):
    response = client.post("/sessions/test1")

    assert response.status_code == 401
    assert response.json()["detail"] == "API key missing"


def test_invalid_api_key(client):
    response = client.post(
        "/sessions/test1",
        headers={"x-api-key": "wrong_key"}
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Invalid API key"


def test_valid_api_key(client):
    response = client.post(
        "/sessions/test1",
        headers={"x-api-key": "rahim_key_12345"}
    )

    assert response.status_code == 200


def test_validation(client):
    response = client.post(
        "/chat",
        headers={"x-api-key": "rahim_key_12345"},
        json={
            "session_id": "test1",
            "message": ""
        }
    )

    assert response.status_code == 422


def test_chat_success(client):
    client.post(
        "/sessions/test1",
        headers={"x-api-key": "rahim_key_12345"}
    )

    response = client.post(
        "/chat",
        headers={"x-api-key": "rahim_key_12345"},
        json={
            "session_id": "test1",
            "message": "Hello"
        }
    )

    assert response.status_code == 200
    assert response.json()["response"] == "Mock response: Hello"


def test_session_not_found(client):
    response = client.get(
        "/sessions/unknown",
        headers={"x-api-key": "rahim_key_12345"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Session not found"


def test_error_handler(client):
    response = client.post(
        "/sessions/test1",
        headers={"x-api-key": "wrong_key"}
    )

    assert response.status_code == 403
    assert response.json()["error"] == "request_error"