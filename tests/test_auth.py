from datetime import timedelta
from uuid import uuid4

import pytest

from tests.conftest import PASSWORD, forged_token, login


@pytest.mark.parametrize("role", ["viewer", "analyst", "admin"])
def test_demo_accounts_can_log_in_and_know_their_role(client, role):
    response = login(client, f"{role}@demo.com")
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer" and body["expires_in"] == 3600
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["role"] == role
    assert "password" not in str(me.json()).lower()


def test_wrong_password_and_unknown_email_look_the_same(client):
    for email, password in (("viewer@demo.com", "nope-nope-nope"), ("nobody@demo.com", PASSWORD)):
        response = login(client, email, password)
        assert response.status_code == 401
        assert response.json() == {"detail": "Incorrect email or password"}


def test_signup_creates_a_viewer_who_is_logged_in(client):
    response = client.post(
        "/auth/signup", json={"name": "grace hopper", "email": "Grace@Example.com", "password": "correct-horse-battery"}
    )
    assert response.status_code == 201
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    me = client.get("/auth/me", headers=headers).json()
    assert me["role"] == "viewer"
    assert me["name"] == "Grace Hopper"
    assert me["email"] == "grace@example.com"
    # ...and the same credentials work for login (email is case-insensitive).
    assert login(client, "GRACE@example.com", "correct-horse-battery").status_code == 200


def test_signup_duplicate_email_and_bad_input(client):
    body = {"name": "Dup User", "email": "dup@example.com", "password": "long-enough-pw"}
    assert client.post("/auth/signup", json=body).status_code == 201
    again = client.post("/auth/signup", json={**body, "email": "DUP@example.com"})
    assert again.status_code == 400
    assert again.json() == {"detail": "An account with this email already exists"}
    for bad in ({"password": "short"}, {"email": "not-an-email"}, {"name": "R2D2"}):
        assert client.post("/auth/signup", json={**body, "email": "x@example.com", **bad}).status_code == 422


def test_protected_routes_need_a_valid_token(client):
    for path in ("/auth/me", "/dashboard/income-statement", "/users"):
        response = client.get(path)
        assert response.status_code == 401
        assert response.json() == {"detail": "Not authenticated"}
        assert response.headers["www-authenticate"] == "Bearer"


def test_bad_tampered_expired_and_orphan_tokens_are_rejected(client):
    some_user = str(uuid4())
    cases = {
        "garbage": ("garbage", "Invalid token"),
        "wrong key": (forged_token(some_user, secret="other-key-other-key-other-key-1234"), "Invalid token"),
        "not a uuid": (forged_token("u001"), "Invalid token"),
        "expired": (forged_token(some_user, timedelta(minutes=-1)), "Token has expired"),
        "user does not exist": (forged_token(some_user), "Account no longer exists or is disabled"),
    }
    for name, (token, detail) in cases.items():
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401, name
        assert response.json() == {"detail": detail}, name
