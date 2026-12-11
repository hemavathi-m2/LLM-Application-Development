
from app.models import Session as ChatSession, Message


def test_session_isolation(client, db_session, api_headers):
    session_one = ChatSession()
    session_two = ChatSession()

    db_session.add_all([session_one, session_two])
    db_session.commit()

    db_session.refresh(session_one)
    db_session.refresh(session_two)

    message = Message(
        session_id=session_one.id,
        role="user",
        content="I am learning Python."
    )

    db_session.add(message)
    db_session.commit()

    response_one = client.get(
        f"/sessions/{session_one.id}/messages",
        headers=api_headers
    )

    response_two = client.get(
        f"/sessions/{session_two.id}/messages",
        headers=api_headers
    )

    assert response_one.status_code == 200
    assert response_two.status_code == 200

    assert len(response_one.json()) == 1
    assert response_one.json()[0]["content"] == "I am learning Python."

    assert response_two.json() == []