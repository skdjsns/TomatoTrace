from __future__ import annotations


def test_mcp_contract_contains_only_five_tools() -> None:
    from mcp_server.server import TOOL_NAMES

    assert TOOL_NAMES == {
        "get_sensor_series",
        "analyze_tomato_leaf",
        "search_local_knowledge",
        "record_farm_event",
        "simulate_environment_action",
    }


def test_action_tool_forwards_evidence_reference(monkeypatch) -> None:
    from mcp_server import server

    calls: list[dict] = []

    def fake_request(method, path, **kwargs):
        calls.append({"method": method, "path": path, **kwargs})
        return {"id": "action-001", "evidence_id": "evidence-001"}

    monkeypatch.setattr(server.api, "request", fake_request)
    result = server.simulate_environment_action.fn(
        "zone-east-north", "fan", "on", 80, 20, "evidence-001"
    )

    assert calls[0]["json"]["evidence_id"] == "evidence-001"
    assert result["evidence_id"] == "evidence-001"


def test_sensor_tool_uses_windowed_summary_statistics(monkeypatch) -> None:
    from mcp_server import server

    calls: list[dict] = []

    def fake_request(method, path, **kwargs):
        calls.append({"method": method, "path": path, **kwargs})
        return {
            "items": [
                {
                    "metric": "air_temperature",
                    "unit": "°C",
                    "total_count": 33,
                    "valid_count": 20,
                    "missing_count": 0,
                    "offline_count": 0,
                    "outlier_count": 13,
                    "conflict_count": 0,
                    "mean": 23.4,
                    "min": 20.0,
                    "max": 27.0,
                    "latest_observed_at": "2026-10-29T15:00:00+08:00",
                },
                {
                    "metric": "soil_ph",
                    "unit": "pH",
                    "total_count": 36,
                    "valid_count": 36,
                    "missing_count": 0,
                    "offline_count": 0,
                    "outlier_count": 0,
                    "conflict_count": 0,
                    "mean": 6.35,
                    "min": 6.27,
                    "max": 6.43,
                    "latest_observed_at": "2026-10-29T15:00:00+08:00",
                },
            ]
        }

    monkeypatch.setattr(server.api, "request", fake_request)
    result = server.get_sensor_series.fn(
        "zone-west-south",
        ["air_temperature", "soil_ph"],
        "2026-10-29T12:00:00+08:00",
        "2026-10-29T15:00:00+08:00",
    )

    assert calls == [
        {
            "method": "GET",
            "path": "/zones/zone-west-south/sensor-summary",
            "params": {
                "start": "2026-10-29T12:00:00+08:00",
                "end": "2026-10-29T15:00:00+08:00",
            },
        }
    ]
    assert result["series"][0]["outlier_count"] == 13
    assert result["series"][1]["metric"] == "soil_ph"
