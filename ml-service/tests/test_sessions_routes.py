"""Chat session endpoints (needs Postgres; throwaway users only)."""


def _new_session(client, user_id, title="pytest chat"):
    resp = client.post("/session/new", json={"user_id": user_id, "title": title})
    assert resp.status_code == 200
    return resp.json()["session"]


def _session_ids(client, user_id):
    return [s["id"] for s in client.get(f"/sessions/user/{user_id}").json()["sessions"]]


def test_new_session_is_listed_and_empty(client, user):
    session = _new_session(client, user["id"], "first")
    assert session["title"] == "first"
    assert _session_ids(client, user["id"]) == [session["id"]]

    history = client.post("/session/history", json={"session_id": session["id"], "user_id": user["id"]})
    assert history.json()["messages"] == []


def test_sessions_are_listed_newest_first(client, user):
    older = _new_session(client, user["id"], "older")
    newer = _new_session(client, user["id"], "newer")
    assert _session_ids(client, user["id"]) == [newer["id"], older["id"]]


def test_delete_one_session(client, user):
    keep = _new_session(client, user["id"], "keep")
    drop = _new_session(client, user["id"], "drop")

    resp = client.delete(f"/session/{drop['id']}", params={"user_id": user["id"]})
    assert resp.status_code == 200
    assert _session_ids(client, user["id"]) == [keep["id"]]

    again = client.delete(f"/session/{drop['id']}", params={"user_id": user["id"]})
    assert again.status_code == 404


def test_delete_all_only_touches_that_user(client, make_user):
    alice_like, bob_like = make_user(), make_user()
    _new_session(client, alice_like["id"])
    _new_session(client, alice_like["id"])
    other = _new_session(client, bob_like["id"])

    resp = client.delete(f"/sessions/user/{alice_like['id']}")
    assert resp.status_code == 200
    assert resp.json()["deleted"] == 2
    assert _session_ids(client, alice_like["id"]) == []
    assert _session_ids(client, bob_like["id"]) == [other["id"]]


def test_deleting_a_session_removes_its_messages(client, user):
    chat = client.post("/chat", json={"message": "What is the capital of Italy?", "user_id": user["id"]}).json()
    client.delete(f"/session/{chat['session_id']}", params={"user_id": user["id"]})
    history = client.post("/session/history", json={"session_id": chat["session_id"], "user_id": user["id"]})
    assert history.json()["messages"] == []
