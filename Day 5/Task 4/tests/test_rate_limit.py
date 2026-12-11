
import hashlib

from app.models import Session as ChatSession, APIRequestLog


def test_rate_limit(client, db_session, api_headers):
    session = ChatSession()

    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    api_key_hash = hashlib.sha256(
        "test-api-key".encode()
    ).hexdigest()

    for _ in range(20):
        log = APIRequestLog(
            api_key_hash=api_key_hash
        )
        db_session.add(log)

    db_session.commit()

    response = client.post(
        f"/sessions/{session.id}/chat",
        params={"message": "Hello"},
        headers=api_headers
    )

    assert response.status_code == 429
    assert response.json()["detail"] == "Rate limit exceeded"
    assert response.headers["retry-after"] == "3600"