from __future__ import annotations


def _login(client, username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["access_token"]


def test_image_content_requires_authentication(api_client) -> None:
    response = api_client.get("/api/v1/images/plantdoc-033/content")

    assert response.status_code == 401


def test_image_content_returns_jpeg(api_client) -> None:
    token = _login(api_client, "observer", "observer123")

    response = api_client.get(
        "/api/v1/images/plantdoc-033/content",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.content_type == "image/jpeg"
    assert response.data[:2] == b"\xff\xd8"


def test_unknown_image_content_returns_structured_404(api_client) -> None:
    token = _login(api_client, "observer", "observer123")

    response = api_client.get(
        "/api/v1/images/does-not-exist/content",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "not_found"


def test_image_list_exposes_detail_metadata(api_client) -> None:
    token = _login(api_client, "observer", "observer123")

    response = api_client.get(
        "/api/v1/images?page_size=1&label=leaf&source_type=public",
        headers={"Authorization": f"Bearer {token}"},
    )

    item = response.get_json()["items"][0]
    assert {
        "external_id",
        "source_url",
        "source_version",
        "license",
        "sha256",
        "captured_at",
        "vision_observation",
        "vision_limitations",
    } <= set(item)
    assert item["content_url"] == f"/api/v1/images/{item['external_id']}/content"
