from __future__ import annotations

import os

from backend.app import create_app


DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://tomato_dev@127.0.0.1:55438/tomato_trace_test",
)


def test_invalid_login_returns_structured_401_in_production_mode(fixture_loaded, monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "production-test-secret")
    app = create_app(database_url=DATABASE_URL, testing=False)
    with app.test_client() as client:
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "wrong"},
        )

    assert response.status_code == 401
    assert response.get_json()["code"] == "invalid_credentials"


def test_missing_image_returns_structured_404_in_production_mode(fixture_loaded, monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "production-test-secret")
    app = create_app(database_url=DATABASE_URL, testing=False)
    with app.test_client() as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        token = login.get_json()["access_token"]
        response = client.post(
            "/api/v1/vision/analyze",
            headers={"Authorization": f"Bearer {token}"},
            json={"image_id": "missing-image", "zone_id": "zone-east-north"},
        )

    assert response.status_code == 404
    assert response.get_json()["code"] == "not_found"
