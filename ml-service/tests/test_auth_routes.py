"""POST /auth/register and /auth/login (needs Postgres; throwaway users only)."""


def test_register_returns_user_and_token(user):
    assert user["username"].startswith("pytest-")
    assert isinstance(user["id"], int)
    # deliberately simple token: part of the lab, not a bug
    assert user["token"] == f"user_{user['id']}_token"


def test_register_never_echoes_the_password(client, make_user):
    created = make_user()
    resp = client.post("/auth/login", json={"username": created["username"], "password": created["password"]})
    assert set(resp.json()["user"]) == {"id", "username"}


def test_duplicate_username_is_rejected(client, user):
    resp = client.post("/auth/register", json={"username": user["username"], "password": "whatever"})
    assert resp.status_code == 400
    assert "already taken" in resp.json()["detail"]


def test_login_with_correct_password(client, user):
    resp = client.post("/auth/login", json={"username": user["username"], "password": user["password"]})
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["user"] == {"id": user["id"], "username": user["username"]}
    assert body["token"] == user["token"]


def test_login_with_wrong_password_is_401(client, user):
    resp = client.post("/auth/login", json={"username": user["username"], "password": "not-it"})
    assert resp.status_code == 401


def test_login_with_unknown_user_is_401(client):
    resp = client.post("/auth/login", json={"username": "pytest-nobody-here", "password": "x"})
    assert resp.status_code == 401
