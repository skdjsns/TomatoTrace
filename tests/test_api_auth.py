from __future__ import annotations


def _login(client, username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["access_token"]


def test_login_returns_role_bound_token(api_client) -> None:
    token = _login(api_client, "observer", "observer123")

    response = api_client.get(
        "/api/v1/greenhouses",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert len(response.get_json()["items"]) == 2


def test_invalid_password_is_rejected(api_client) -> None:
    response = api_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong"},
    )

    assert response.status_code == 401
    assert response.get_json()["code"] == "invalid_credentials"
