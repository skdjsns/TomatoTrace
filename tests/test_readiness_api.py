from __future__ import annotations


def _login(client, username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["access_token"]


def test_readiness_reports_database_and_models(api_client, monkeypatch) -> None:
    class Response:
        @staticmethod
        def raise_for_status() -> None:
            return None

        @staticmethod
        def json() -> dict:
            return {
                "models": [
                    {"name": "qwen3:4b"},
                    {"name": "qwen2.5vl:3b"},
                ]
            }

    monkeypatch.setattr(
        "backend.resources.system.requests.get",
        lambda *args, **kwargs: Response(),
    )
    token = _login(api_client, "observer", "observer123")

    response = api_client.get(
        "/api/v1/system/readiness",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ready"
    assert body["database"] is True
    assert body["ollama"] is True
    assert body["text_model"] is True
    assert body["vision_model"] is True
