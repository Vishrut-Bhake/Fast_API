"""Roles: viewer < analyst < admin. Higher roles can do everything lower ones can."""
import pytest

VIEWER_PAGES = ["/dashboard/income-statement", "/dashboard/financial-details", "/dashboard/revenue-insights"]
ANALYST_PAGES = ["/dashboard/balance-sheet", "/dashboard/cash-flow", "/dashboard/trial-balance"]


@pytest.mark.parametrize("path", VIEWER_PAGES)
def test_every_role_sees_the_viewer_pages(client, viewer, analyst, admin, path):
    for headers in (viewer, analyst, admin):
        assert client.get(path, headers=headers).status_code == 200


@pytest.mark.parametrize("path", ANALYST_PAGES)
def test_viewers_are_blocked_from_analyst_pages(client, viewer, analyst, admin, path):
    blocked = client.get(path, headers=viewer)
    assert blocked.status_code == 403
    assert blocked.json() == {"detail": "This needs the 'analyst' role or higher"}
    assert client.get(path, headers=analyst).status_code == 200
    assert client.get(path, headers=admin).status_code == 200


def test_only_admins_manage_users(client, viewer, analyst, admin):
    assert client.get("/users", headers=admin).status_code == 200
    for headers in (viewer, analyst):
        blocked = client.get("/users", headers=headers)
        assert blocked.status_code == 403
        assert blocked.json() == {"detail": "This needs the 'admin' role or higher"}


def test_admin_can_promote_a_user_and_it_takes_effect_at_once(client, admin):
    signup = client.post("/auth/signup", json={"name": "Promo Tee", "email": "promo@example.com", "password": "long-enough-pw"})
    headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}
    assert client.get("/dashboard/balance-sheet", headers=headers).status_code == 403

    user_id = client.get("/auth/me", headers=headers).json()["id"]
    changed = client.patch(f"/users/{user_id}/role", json={"role": "analyst"}, headers=admin)
    assert changed.status_code == 200 and changed.json()["role"] == "analyst"
    assert client.get("/dashboard/balance-sheet", headers=headers).status_code == 200  # same token


def test_role_change_rules(client, admin, viewer):
    me = client.get("/auth/me", headers=admin).json()["id"]
    own = client.patch(f"/users/{me}/role", json={"role": "viewer"}, headers=admin)
    assert own.status_code == 403
    assert own.json() == {"detail": "You cannot change your own role"}
    assert client.patch("/users/00000000-0000-4000-8000-000000000000/role", json={"role": "viewer"}, headers=admin).status_code == 404
    assert client.patch(f"/users/{me}/role", json={"role": "boss"}, headers=admin).status_code == 422
    assert client.patch(f"/users/{me}/role", json={"role": "admin"}, headers=viewer).status_code == 403


def test_user_list_never_exposes_password_hashes(client, admin):
    users = client.get("/users", headers=admin).json()
    assert {u["email"] for u in users} >= {"admin@demo.com", "analyst@demo.com", "viewer@demo.com"}
    assert "password" not in str(users).lower()
