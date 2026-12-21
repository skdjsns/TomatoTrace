from __future__ import annotations

import os

import pytest
import requests


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_E2E") != "1",
    reason="live HTTP smoke test requires a running application",
)


def test_primary_assistant_workflow_returns_traceable_evidence() -> None:
    base_url = os.getenv("LIVE_API_URL", "http://127.0.0.1:8000/api/v1")
    login = requests.post(
        f"{base_url}/auth/login",
        json={"username": "admin", "password": "admin123"},
        timeout=20,
    )
    login.raise_for_status()
    token = login.json()["access_token"]

    response = requests.post(
        f"{base_url}/assistant/ask",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "zone_id": "zone-east-north",
            "question": "东棚湿度很高，昨天喷过叶面肥，要不要开风机？",
            "image_id": None,
            "use_model": False,
        },
        timeout=120,
    )
    response.raise_for_status()
    body = response.json()

    assert body["session_id"]
    assert body["evidence"]["sensor_facts"]
    assert body["evidence"]["knowledge_citations"]
    assert body["evidence"]["farm_events"] == []
    assert body["evidence"]["risk_facts"] == []
    assert not {
        "record_farm_event",
        "simulate_environment_action",
    }.intersection(item["tool_name"] for item in body["tool_trace"])
    assert {item["status"] for item in body["tool_trace"]} == {"succeeded"}

    recorded = requests.post(
        f"{base_url}/assistant/ask",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "session_id": body["session_id"],
            "zone_id": "zone-east-north",
            "question": "记录一下昨天喷过叶面肥。",
            "image_id": None,
            "use_model": False,
        },
        timeout=120,
    )
    recorded.raise_for_status()
    recorded_body = recorded.json()
    assert recorded_body["evidence"]["farm_events"]
    assert recorded_body["evidence"]["audit_version"] == 2
    event_id = recorded_body["evidence"]["farm_events"][0]["id"]

    correction = requests.post(
        f"{base_url}/assistant/ask",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "session_id": body["session_id"],
            "zone_id": "zone-east-north",
            "question": "不是浇水，是喷了叶面肥。",
            "image_id": None,
            "corrects_event_id": event_id,
            "use_model": False,
        },
        timeout=120,
    )
    correction.raise_for_status()
    corrected = correction.json()
    assert corrected["evidence"]["audit_version"] == 3
    assert corrected["evidence"]["farm_events"][0]["corrects_event_id"] == event_id

    history = requests.get(
        f"{base_url}/sessions/{body['session_id']}/evidence",
        headers={"Authorization": f"Bearer {token}"},
        timeout=20,
    )
    history.raise_for_status()
    versions = {item["audit_version"]: item["status"] for item in history.json()["items"]}
    assert versions[1] == "superseded"
    assert versions[2] == "superseded"
    assert versions[3] == "sufficient"
