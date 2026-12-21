from __future__ import annotations

from datetime import datetime
from typing import Any

from fastmcp import FastMCP

from mcp_server.client import ApiClient


TOOL_NAMES = {
    "get_sensor_series",
    "analyze_tomato_leaf",
    "search_local_knowledge",
    "record_farm_event",
    "simulate_environment_action",
}

api = ApiClient()
mcp = FastMCP("TomatoTrace restricted greenhouse tools")


@mcp.tool
def get_sensor_series(
    zone_id: str,
    metrics: list[str],
    start_time: str,
    end_time: str,
) -> dict[str, Any]:
    """Return complete window summaries for whitelisted numeric metrics."""
    allowed = {
        "air_temperature",
        "air_humidity",
        "soil_moisture",
        "soil_ph",
        "co2",
        "light",
    }
    requested = {metric for metric in metrics if metric in allowed}
    response = api.request(
        "GET",
        f"/zones/{zone_id}/sensor-summary",
        params={"start": start_time, "end": end_time},
    )
    items = [
        item
        for item in response.get("items", [])
        if item.get("metric") in requested
    ]
    return {
        "zone_id": zone_id,
        "window": {"start": start_time, "end": end_time},
        "series": items,
    }


@mcp.tool
def analyze_tomato_leaf(image_id: str, zone_id: str) -> dict[str, Any]:
    """Run the local vision model and return observations, confidence, and limitations."""
    return api.request(
        "POST",
        "/vision/analyze",
        json={"image_id": image_id, "zone_id": zone_id},
    )


@mcp.tool
def search_local_knowledge(
    query: str,
    crop_stage: str,
    tags: list[str],
) -> dict[str, Any]:
    """Retrieve traceable local knowledge chunks; never invent missing guidance."""
    return api.request(
        "POST",
        "/knowledge/search",
        json={"query": query, "crop_stage": crop_stage, "tags": tags, "limit": 4},
    )


@mcp.tool
def record_farm_event(
    zone_id: str,
    raw_text: str,
    event_type: str,
    occurred_at: str | None = None,
    corrects_event_id: str | None = None,
) -> dict[str, Any]:
    """Create a structured farm event or a versioned correction."""
    return api.request(
        "POST",
        "/agronomic-events",
        json={
            "zone_id": zone_id,
            "raw_text": raw_text,
            "event_type": event_type,
            "occurred_at": occurred_at or datetime.now().astimezone().isoformat(),
            "corrects_event_id": corrects_event_id,
        },
    )


@mcp.tool
def simulate_environment_action(
    zone_id: str,
    device: str,
    action: str,
    target: float | None,
    duration_minutes: int,
    evidence_id: str | None = None,
) -> dict[str, Any]:
    """Create a proposal for simulation; administrator approval remains mandatory."""
    created = api.request(
        "POST",
        "/action-requests",
        json={
            "zone_id": zone_id,
            "device_type": device,
            "action": action,
            "target": target,
            "duration_minutes": duration_minutes,
            "evidence_id": evidence_id,
        },
    )
    return {
        **created,
        "mode": "simulation_proposal",
        "expected_effects": ["降低湿度", "增加空气流动"]
        if device in {"fan", "vent", "dehumidifier"}
        else ["减少入射光照"],
        "risk_flags": ["需管理员确认", "不得直接控制真实设备"],
        "requires_user_confirmation": True,
    }


if __name__ == "__main__":
    mcp.run()
