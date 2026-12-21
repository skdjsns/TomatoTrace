from __future__ import annotations

from datetime import datetime
from typing import Any

from flask import request

from backend.errors import ApiError


ALLOWED_METRICS = {
    "air_temperature",
    "air_humidity",
    "soil_moisture",
    "soil_ph",
    "co2",
    "light",
}
ALLOWED_DEVICES = {"fan", "vent", "shade", "dehumidifier"}
ALLOWED_ACTIONS = {"on", "off", "open", "close"}


def json_body() -> dict[str, Any]:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError(400, "invalid_json", "A JSON object is required")
    return payload


def require_text(payload: dict[str, Any], key: str, *, max_length: int = 1000) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(422, "validation_error", f"{key} must be a non-empty string")
    value = value.strip()
    if len(value) > max_length:
        raise ApiError(422, "validation_error", f"{key} exceeds {max_length} characters")
    return value


def optional_text(payload: dict[str, Any], key: str) -> str | None:
    value = payload.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ApiError(422, "validation_error", f"{key} must be a string or null")
    value = value.strip()
    return value or None


def parse_datetime(value: str, field_name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ApiError(422, "validation_error", f"{field_name} must be ISO 8601") from exc
    if parsed.tzinfo is None:
        raise ApiError(422, "validation_error", f"{field_name} must include a timezone")
    return parsed


def parse_int(
    payload: dict[str, Any],
    key: str,
    *,
    minimum: int,
    maximum: int,
    default: int | None = None,
) -> int:
    value = payload.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError(422, "validation_error", f"{key} must be an integer")
    if not minimum <= value <= maximum:
        raise ApiError(422, "validation_error", f"{key} must be between {minimum} and {maximum}")
    return value
