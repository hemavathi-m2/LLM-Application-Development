from app.models import Session as ChatSession


def test_usage_report(client, db_session, api_headers):
    session_one = ChatSession(
        total_tokens=100,
        total_cost=0.001
    )

    session_two = ChatSession(
        total_tokens=200,
        total_cost=0.002
    )

    db_session.add_all([session_one, session_two])
    db_session.commit()

    response = client.get("/usage", headers=api_headers)

    assert response.status_code == 200

    data = response.json()

    assert data["total_sessions"] == 2
    assert data["total_tokens"] == 300
    assert data["total_cost"] == 0.003