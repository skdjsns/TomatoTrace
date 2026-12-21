from __future__ import annotations


def _login(client, username: str = "observer", password: str = "observer123") -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_greenhouses_support_search_and_source_filter(api_client) -> None:
    token = _login(api_client)

    response = api_client.get(
        "/api/v1/greenhouses?page=1&page_size=5&q=%E4%B8%9C&source_type=mock",
        headers=_headers(token),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["page"] == 1
    assert body["page_size"] == 5
    assert body["total"] == 1
    assert body["items"][0]["name"] == "东棚"


def test_images_support_pagination_and_two_filters(api_client) -> None:
    token = _login(api_client)

    response = api_client.get(
        "/api/v1/images?page=2&page_size=5&label=leaf&source_type=public",
        headers=_headers(token),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["page"] == 2
    assert body["page_size"] == 5
    assert body["total"] > 5
    assert len(body["items"]) == 5
    assert all("leaf" in item["original_label"].lower() for item in body["items"])
    assert all(item["source_type"] == "public" for item in body["items"])


def test_events_support_zone_and_event_type_filters(api_client) -> None:
    token = _login(api_client)

    response = api_client.get(
        "/api/v1/agronomic-events"
        "?page=1&page_size=10&zone_id=zone-east-north&event_type=foliar_fertilizer",
        headers=_headers(token),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["items"]
    assert all(item["zone_id"] == "zone-east-north" for item in body["items"])
    assert all(item["event_type"] == "foliar_fertilizer" for item in body["items"])


def test_actions_support_zone_and_status_filters(api_client) -> None:
    token = _login(api_client)

    response = api_client.get(
        "/api/v1/action-requests"
        "?page=1&page_size=10&zone_id=zone-east-north&status=proposed",
        headers=_headers(token),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert all(item["zone_id"] == "zone-east-north" for item in body["items"])
    assert all(item["status"] == "proposed" for item in body["items"])


def test_list_rejects_unbounded_page_size(api_client) -> None:
    token = _login(api_client)

    response = api_client.get(
        "/api/v1/agronomic-events?page_size=100000",
        headers=_headers(token),
    )

    assert response.status_code == 422
    assert response.get_json()["code"] == "validation_error"
