from __future__ import annotations

from datetime import datetime, timedelta, timezone

import psycopg


def _login(client, username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_action(client, token: str) -> str:
    response = client.post(
        "/api/v1/action-requests",
        headers=_headers(token),
        json={
            "zone_id": "zone-east-north",
            "device_type": "fan",
            "action": "on",
            "target": 80,
            "duration_minutes": 20,
        },
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["id"]


def test_observer_cannot_approve_action(api_client) -> None:
    admin_token = _login(api_client, "admin", "admin123")
    observer_token = _login(api_client, "observer", "observer123")
    action_id = _create_action(api_client, admin_token)

    response = api_client.post(
        f"/api/v1/action-requests/{action_id}/approve",
        headers=_headers(observer_token),
        json={"decision": "approved"},
    )

    assert response.status_code == 403


def test_admin_approval_and_simulation_are_audited(api_client) -> None:
    admin_token = _login(api_client, "admin", "admin123")
    action_id = _create_action(api_client, admin_token)

    approve = api_client.post(
        f"/api/v1/action-requests/{action_id}/approve",
        headers=_headers(admin_token),
        json={"decision": "approved"},
    )
    assert approve.status_code == 200, approve.get_json()
    assert approve.get_json()["status"] == "approved"

    repeated = api_client.post(
        f"/api/v1/action-requests/{action_id}/approve",
        headers=_headers(admin_token),
        json={"decision": "approved"},
    )
    assert repeated.status_code == 200, repeated.get_json()
    assert repeated.get_json()["idempotent"] is True

    simulation = api_client.post(
        f"/api/v1/action-requests/{action_id}/simulate",
        headers=_headers(admin_token),
        json={},
    )
    assert simulation.status_code == 200, simulation.get_json()
    assert simulation.get_json()["mode"] == "simulation"
    assert simulation.get_json()["accepted"] is True


def test_sensor_series_distinguishes_missing_values(api_client) -> None:
    token = _login(api_client, "observer", "observer123")
    response = api_client.get(
        "/api/v1/zones/zone-east-south/sensor-series",
        headers=_headers(token),
        query_string={
            "metric": "soil_moisture",
            "start": "2026-10-22T02:00:00+08:00",
            "end": "2026-10-22T03:00:00+08:00",
        },
    )

    assert response.status_code == 200
    items = response.get_json()["items"]
    assert items
    assert any(item["quality_flag"] == "missing" and item["value"] is None for item in items)


def test_sensor_summary_excludes_quality_failures_from_valid_mean(api_client) -> None:
    token = _login(api_client, "observer", "observer123")
    response = api_client.get(
        "/api/v1/zones/zone-west-south/sensor-summary",
        headers=_headers(token),
        query_string={
            "start": "2026-10-29T12:00:00+08:00",
            "end": "2026-10-29T15:00:00+08:00",
        },
    )

    assert response.status_code == 200, response.get_json()
    temperature = next(
        item
        for item in response.get_json()["items"]
        if item["metric"] == "air_temperature"
    )
    assert temperature["outlier_count"] > 0
    assert temperature["valid_count"] < temperature["total_count"]
    assert temperature["mean"] < 44


def test_sensor_series_reports_truncation_without_hiding_it(api_client) -> None:
    token = _login(api_client, "observer", "observer123")
    response = api_client.get(
        "/api/v1/zones/zone-east-north/sensor-series",
        headers=_headers(token),
        query_string={
            "metric": "air_humidity",
            "start": "2026-10-30T00:00:00+08:00",
            "end": "2026-11-01T23:55:00+08:00",
            "limit": 500,
        },
    )

    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert len(body["items"]) == 500
    assert body["limit"] == 500
    assert body["total"] > 500
    assert body["truncated"] is True


def test_farm_event_correction_preserves_versions(api_client) -> None:
    token = _login(api_client, "admin", "admin123")
    original = api_client.post(
        "/api/v1/agronomic-events",
        headers=_headers(token),
        json={
            "zone_id": "zone-east-south",
            "raw_text": "记录为浇水",
            "event_type": "irrigation",
            "occurred_at": "2026-10-20T09:30:00+08:00",
        },
    )
    assert original.status_code == 201, original.get_json()
    original_id = original.get_json()["id"]

    response = api_client.post(
        "/api/v1/agronomic-events",
        headers=_headers(token),
        json={
            "zone_id": "zone-east-south",
            "raw_text": "不是浇水，是喷了叶面肥",
            "event_type": "foliar_fertilizer",
            "occurred_at": "2026-10-20T10:00:00+08:00",
            "corrects_event_id": original_id,
        },
    )

    assert response.status_code == 201, response.get_json()
    assert response.get_json()["version"] == 2
    assert response.get_json()["corrects_event_id"] == original_id


def test_normal_follow_up_keeps_prior_evidence_status(api_client, monkeypatch) -> None:
    from backend.resources import assistant as assistant_resource

    def fake_run_agent(question, zone_id, image_id=None, corrects_event_id=None, *, use_model=True):
        return {
            "answer": "当前温湿度证据可用。",
            "evidence": {
                "question": question,
                "zone_id": zone_id,
                "status": "sufficient",
                "confidence": 0.6,
                "recommendation": "继续巡检。",
                "sensor_facts": [],
                "vision_facts": [],
                "knowledge_citations": [],
                "farm_events": [],
                "risk_facts": [],
                "missing_evidence": [],
                "conflicting_evidence": [],
            },
            "tool_trace": [],
            "tool_results": [],
            "degraded_tools": [],
            "planner_source": "deterministic",
        }

    monkeypatch.setattr(assistant_resource, "run_agent", fake_run_agent)
    token = _login(api_client, "admin", "admin123")
    first = api_client.post(
        "/api/v1/assistant/ask",
        headers=_headers(token),
        json={
            "zone_id": "zone-east-north",
            "question": "东棚北区最近温湿度怎么样？",
            "use_model": False,
        },
    )
    assert first.status_code == 200, first.get_json()
    first_body = first.get_json()

    second = api_client.post(
        "/api/v1/assistant/ask",
        headers=_headers(token),
        json={
            "session_id": first_body["session_id"],
            "zone_id": "zone-east-north",
            "question": "继续看一下温度。",
            "use_model": False,
        },
    )
    assert second.status_code == 200, second.get_json()
    assert second.get_json()["evidence"]["audit_version"] == 2

    history = api_client.get(
        f"/api/v1/sessions/{first_body['session_id']}/evidence",
        headers=_headers(token),
    )
    assert history.status_code == 200, history.get_json()
    statuses = {
        item["audit_version"]: item["status"]
        for item in history.get_json()["items"]
    }
    assert statuses[1] == "sufficient"
    assert statuses[2] == "sufficient"
    assert all("evidence_links" in item for item in history.get_json()["items"])


def test_session_reuse_rejects_a_different_zone(api_client, monkeypatch) -> None:
    from backend.resources import assistant as assistant_resource

    def fake_run_agent(question, zone_id, image_id=None, corrects_event_id=None, *, use_model=True):
        return {
            "answer": "ok",
            "evidence": {
                "status": "sufficient",
                "recommendation": "继续巡检。",
                "sensor_facts": [],
                "vision_facts": [],
                "knowledge_citations": [],
                "farm_events": [],
                "risk_facts": [],
                "missing_evidence": [],
                "conflicting_evidence": [],
            },
            "tool_trace": [],
            "tool_results": [],
            "degraded_tools": [],
            "planner_source": "deterministic",
        }

    monkeypatch.setattr(assistant_resource, "run_agent", fake_run_agent)
    token = _login(api_client, "admin", "admin123")
    first = api_client.post(
        "/api/v1/assistant/ask",
        headers=_headers(token),
        json={"zone_id": "zone-east-north", "question": "查看环境", "use_model": False},
    )
    assert first.status_code == 200, first.get_json()

    second = api_client.post(
        "/api/v1/assistant/ask",
        headers=_headers(token),
        json={
            "session_id": first.get_json()["session_id"],
            "zone_id": "zone-west-north",
            "question": "跨区追问",
            "use_model": False,
        },
    )
    assert second.status_code == 409
    assert second.get_json()["code"] == "zone_mismatch"


def test_action_request_validates_and_persists_evidence_id(api_client, monkeypatch) -> None:
    from backend.resources import assistant as assistant_resource

    def fake_run_agent(question, zone_id, image_id=None, corrects_event_id=None, *, use_model=True):
        return {
            "answer": "有证据支持继续观察。",
            "evidence": {
                "status": "sufficient",
                "recommendation": "继续观察。",
                "sensor_facts": [],
                "vision_facts": [],
                "knowledge_citations": [],
                "farm_events": [],
                "risk_facts": [],
                "missing_evidence": [],
                "conflicting_evidence": [],
            },
            "tool_trace": [],
            "tool_results": [],
            "degraded_tools": [],
            "planner_source": "deterministic",
        }

    monkeypatch.setattr(assistant_resource, "run_agent", fake_run_agent)
    token = _login(api_client, "admin", "admin123")
    evidence_response = api_client.post(
        "/api/v1/assistant/ask",
        headers=_headers(token),
        json={"zone_id": "zone-east-north", "question": "查看环境", "use_model": False},
    )
    assert evidence_response.status_code == 200, evidence_response.get_json()
    evidence_id = evidence_response.get_json()["evidence"]["id"]

    action = api_client.post(
        "/api/v1/action-requests",
        headers=_headers(token),
        json={
            "zone_id": "zone-east-north",
            "evidence_id": evidence_id,
            "device_type": "fan",
            "action": "on",
            "target": 80,
            "duration_minutes": 20,
        },
    )
    assert action.status_code == 201, action.get_json()
    assert action.get_json()["evidence_id"] == evidence_id

    wrong_zone = api_client.post(
        "/api/v1/action-requests",
        headers=_headers(token),
        json={
            "zone_id": "zone-west-north",
            "evidence_id": evidence_id,
            "device_type": "fan",
            "action": "on",
            "target": 80,
            "duration_minutes": 20,
        },
    )
    assert wrong_zone.status_code == 422
    assert wrong_zone.get_json()["code"] == "zone_mismatch"


def test_sensor_evidence_links_to_persisted_tool_call(api_client, db_conn, monkeypatch) -> None:
    from backend.resources import assistant as assistant_resource

    def fake_run_agent(question, zone_id, image_id=None, corrects_event_id=None, *, use_model=True):
        return {
            "answer": "温湿度摘要已取得。",
            "evidence": {
                "status": "sufficient",
                "recommendation": "继续观察。",
                "sensor_facts": [{"metric": "air_humidity", "mean": 72.3}],
                "vision_facts": [],
                "knowledge_citations": [],
                "farm_events": [],
                "risk_facts": [],
                "missing_evidence": [],
                "conflicting_evidence": [],
            },
            "tool_trace": [
                {
                    "tool_name": "get_sensor_series",
                    "arguments": {"zone_id": zone_id},
                    "status": "succeeded",
                    "duration_ms": 3,
                }
            ],
            "tool_results": [
                {"tool_name": "get_sensor_series", "result": {"series": []}}
            ],
            "degraded_tools": [],
            "planner_source": "deterministic",
        }

    monkeypatch.setattr(assistant_resource, "run_agent", fake_run_agent)
    token = _login(api_client, "admin", "admin123")
    response = api_client.post(
        "/api/v1/assistant/ask",
        headers=_headers(token),
        json={"zone_id": "zone-east-north", "question": "查看湿度", "use_model": False},
    )
    assert response.status_code == 200, response.get_json()
    evidence_id = response.get_json()["evidence"]["id"]

    with db_conn.cursor() as cursor:
        cursor.execute(
            """
            SELECT el.reference_id, el.tool_call_id, tc.id
            FROM evidence_link AS el
            JOIN tool_call AS tc ON tc.id = el.tool_call_id
            WHERE el.evidence_id = %s AND el.evidence_type = 'sensor'
            """,
            (evidence_id,),
        )
        link = cursor.fetchone()
    assert link is not None
    assert link[0] == "air_humidity"
    assert str(link[1]) == str(link[2])


def test_agent_action_is_linked_to_evidence_created_for_its_turn(api_client, db_conn, monkeypatch) -> None:
    from backend.resources import assistant as assistant_resource

    service_token = _login(api_client, "ai-service", "service-dev-token")
    action = api_client.post(
        "/api/v1/action-requests",
        headers=_headers(service_token),
        json={
            "zone_id": "zone-east-north",
            "device_type": "fan",
            "action": "on",
            "target": 80,
            "duration_minutes": 20,
        },
    )
    assert action.status_code == 201, action.get_json()
    action_id = action.get_json()["id"]

    def fake_run_agent(question, zone_id, image_id=None, corrects_event_id=None, *, use_model=True):
        return {
            "answer": "已创建待审批模拟申请。",
            "evidence": {
                "status": "sufficient",
                "recommendation": "请管理员审核申请。",
                "sensor_facts": [],
                "vision_facts": [],
                "knowledge_citations": [],
                "farm_events": [],
                "risk_facts": [],
                "missing_evidence": [],
                "conflicting_evidence": [],
            },
            "tool_trace": [
                {
                    "tool_name": "simulate_environment_action",
                    "arguments": {"zone_id": zone_id},
                    "status": "succeeded",
                    "duration_ms": 3,
                }
            ],
            "tool_results": [
                {
                    "tool_name": "simulate_environment_action",
                    "result": {"id": action_id},
                }
            ],
            "degraded_tools": [],
            "planner_source": "deterministic",
        }

    monkeypatch.setattr(assistant_resource, "run_agent", fake_run_agent)
    token = _login(api_client, "admin", "admin123")
    response = api_client.post(
        "/api/v1/assistant/ask",
        headers=_headers(token),
        json={"zone_id": "zone-east-north", "question": "申请模拟开风机", "use_model": False},
    )
    assert response.status_code == 200, response.get_json()
    evidence_id = response.get_json()["evidence"]["id"]

    with db_conn.cursor() as cursor:
        cursor.execute("SELECT evidence_id FROM action_request WHERE id = %s", (action_id,))
        linked_evidence_id = cursor.fetchone()[0]
    assert str(linked_evidence_id) == evidence_id
