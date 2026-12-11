
from types import SimpleNamespace

import main

from app.models import Session as ChatSession, Message


def test_mocked_streaming_reply(
    client,
    db_session,
    api_headers,
    monkeypatch
):
    session = ChatSession()

    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    class FakeModels:
        def count_tokens(self, model, contents):
            return SimpleNamespace(total_tokens=5)

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr(main, "client", FakeClient())

    monkeypatch.setattr(
        main,
        "generate_response",
        lambda history: iter([
            SimpleNamespace(text="Hello "),
            SimpleNamespace(text="from "),
            SimpleNamespace(text="mock!")
        ])
    )

    response = client.post(
        f"/sessions/{session.id}/chat",
        params={"message": "Hello"},
        headers=api_headers
    )

    assert response.status_code == 200
    assert response.text == "Hello from mock!"

    assistant_message = db_session.query(Message).filter(
        Message.session_id == session.id,
        Message.role == "assistant"
    ).first()

    assert assistant_message is not None
    assert assistant_message.content == "Hello from mock!"