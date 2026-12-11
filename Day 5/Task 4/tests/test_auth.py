
def test_valid_api_key(client, api_headers):
    response = client.get(
        "/sessions",
        headers=api_headers
    )

    assert response.status_code == 200


def test_invalid_api_key(client):
    response = client.get(
        "/sessions",
        headers={"x-api-key": "wrong-key"}
    )

    assert response.status_code == 401


def test_missing_api_key(client):
    response = client.get("/sessions")

    assert response.status_code == 401