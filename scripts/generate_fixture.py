from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


SEED = 20261102
READING_START = datetime(2026, 10, 19, 0, 0, tzinfo=timezone(timedelta(hours=8)))
READING_END = datetime(2026, 11, 1, 23, 55, tzinfo=timezone(timedelta(hours=8)))
READING_INTERVAL = timedelta(minutes=5)
SCENARIO_TIMEZONE = timezone(timedelta(hours=8))

METRICS: tuple[dict[str, str], ...] = (
    {"code": "air-temp", "metric": "air_temperature", "unit": "°C"},
    {"code": "air-rh", "metric": "air_humidity", "unit": "%"},
    {"code": "soil-moisture", "metric": "soil_moisture", "unit": "%"},
    {"code": "soil-ph", "metric": "soil_ph", "unit": "pH"},
    {"code": "co2", "metric": "co2", "unit": "ppm"},
    {"code": "light", "metric": "light", "unit": "lux"},
)

GREENHOUSES: tuple[dict[str, str], ...] = (
    {
        "greenhouse_id": "gh-east",
        "greenhouse_code": "east",
        "name": "东棚",
        "location_label": "教学温室东区",
        "source_type": "mock",
    },
    {
        "greenhouse_id": "gh-west",
        "greenhouse_code": "west",
        "name": "西棚",
        "location_label": "教学温室西区",
        "source_type": "mock",
    },
)

ZONES: tuple[dict[str, str], ...] = (
    {
        "zone_id": "zone-east-north",
        "greenhouse_id": "gh-east",
        "zone_code": "east-north",
        "name": "东棚北区",
        "crop_stage": "flowering",
        "source_type": "mock",
    },
    {
        "zone_id": "zone-east-south",
        "greenhouse_id": "gh-east",
        "zone_code": "east-south",
        "name": "东棚南区",
        "crop_stage": "flowering",
        "source_type": "mock",
    },
    {
        "zone_id": "zone-west-north",
        "greenhouse_id": "gh-west",
        "zone_code": "west-north",
        "name": "西棚北区",
        "crop_stage": "fruiting",
        "source_type": "mock",
    },
    {
        "zone_id": "zone-west-south",
        "greenhouse_id": "gh-west",
        "zone_code": "west-south",
        "name": "西棚南区",
        "crop_stage": "fruiting",
        "source_type": "mock",
    },
)


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _timestamps() -> list[datetime]:
    values: list[datetime] = []
    current = READING_START
    while current <= READING_END:
        values.append(current)
        current += READING_INTERVAL
    return values


def _build_devices() -> list[dict[str, str]]:
    devices: list[dict[str, str]] = []
    for zone in ZONES:
        for metric in METRICS:
            devices.append(
                {
                    "device_id": f"{zone['zone_id']}-{metric['code']}",
                    "zone_id": zone["zone_id"],
                    "device_code": metric["code"],
                    "device_type": "sensor",
                    "metric": metric["metric"],
                    "unit": metric["unit"],
                    "status": "online",
                    "source_type": "mock",
                }
            )
    return devices


def _build_cameras() -> list[dict[str, str]]:
    return [
        {
            "camera_id": f"camera-{zone['zone_code']}",
            "zone_id": zone["zone_id"],
            "camera_code": f"CAM-{zone['zone_code'].upper()}",
            "status": "online",
            "source_type": "mock",
        }
        for zone in ZONES
    ]


def _base_value(metric: str, observed_at: datetime, rng: random.Random) -> float:
    hour = observed_at.hour + observed_at.minute / 60
    daylight = max(0.0, math.sin((hour - 6.0) / 12.0 * math.pi))
    if metric == "air_temperature":
        return 21.5 + 8.0 * daylight + rng.uniform(-0.55, 0.55)
    if metric == "air_humidity":
        return 79.0 - 18.0 * daylight + rng.uniform(-1.8, 1.8)
    if metric == "soil_moisture":
        return 39.0 + 2.0 * math.sin(observed_at.timetuple().tm_yday / 3) + rng.uniform(-0.7, 0.7)
    if metric == "soil_ph":
        return 6.35 + rng.uniform(-0.08, 0.08)
    if metric == "co2":
        return 760.0 - 220.0 * daylight + rng.uniform(-35.0, 35.0)
    if metric == "light":
        cloud = 0.52 if observed_at.day % 5 == 0 else 0.9
        return daylight * 65000.0 * cloud + rng.uniform(0.0, 180.0)
    raise ValueError(f"Unsupported metric: {metric}")


def _scenario_value_and_flag(
    device: dict[str, str],
    observed_at: datetime,
    rng: random.Random,
) -> tuple[str, str]:
    zone_id = device["zone_id"]
    metric = device["metric"]
    value = _base_value(metric, observed_at, rng)
    flag = "valid"

    day = observed_at.day
    hour = observed_at.hour

    if zone_id == "zone-east-north" and day in (27, 28) and 12 <= hour <= 18:
        if metric == "air_humidity":
            value = max(value, rng.uniform(88.0, 95.0))

    if zone_id == "zone-east-south" and day in (22, 23) and 2 <= hour < 5:
        if metric == "soil_moisture":
            return "", "missing"

    if zone_id == "zone-west-north" and day == 31 and 8 <= hour < 12:
        if metric == "light":
            return "", "device_offline"

    if zone_id == "zone-west-south" and day == 29 and 13 <= hour <= 14:
        if metric == "air_temperature":
            value = rng.uniform(44.0, 51.0)
            flag = "outlier"

    if zone_id == "zone-west-south" and day == 30 and 9 <= hour < 11:
        if metric in {"air_humidity", "soil_moisture"}:
            flag = "conflict"

    if metric == "light" and value < 0:
        value = 0.0
    if metric in {"air_humidity", "soil_moisture"}:
        value = min(100.0, max(0.0, value))

    decimals = 3 if metric == "soil_ph" else 2
    return f"{value:.{decimals}f}", flag


def _build_readings(devices: list[dict[str, str]], seed: int) -> list[dict[str, str]]:
    readings: list[dict[str, str]] = []
    for device_index, device in enumerate(devices):
        rng = random.Random(seed + device_index * 1009)
        for observed_at in _timestamps():
            value, quality_flag = _scenario_value_and_flag(device, observed_at, rng)
            readings.append(
                {
                    "device_id": device["device_id"],
                    "observed_at": observed_at.isoformat(),
                    "value": value,
                    "quality_flag": quality_flag,
                    "source_type": "mock",
                }
            )
    return readings


def _build_farm_events() -> list[dict[str, str]]:
    event_types = (
        ("irrigation", "完成滴灌"),
        ("foliar_fertilizer", "喷施叶面肥"),
        ("ventilation", "短时开启通风"),
        ("pruning", "完成侧枝整枝"),
        ("maintenance", "检查并清洁传感器"),
    )
    events: list[dict[str, str]] = []
    base_time = datetime(2026, 10, 19, 8, 0, tzinfo=SCENARIO_TIMEZONE)
    for index in range(32):
        zone = ZONES[index % len(ZONES)]
        event_type, description = event_types[index % len(event_types)]
        occurred_at = base_time + timedelta(hours=index * 9)
        events.append(
            {
                "event_id": f"event-{index + 1:03d}",
                "zone_id": zone["zone_id"],
                "event_type": event_type,
                "occurred_at": occurred_at.isoformat(),
                "raw_text": f"{zone['name']}：{description}",
                "details": json.dumps({"description": description}, ensure_ascii=False),
                "version": "1",
                "corrects_event_id": "",
                "status": "active",
                "source_type": "mock",
                "created_by": "fixture",
            }
        )

    for correction_index in range(8):
        source = events[correction_index * 4]
        occurred_at = datetime.fromisoformat(source["occurred_at"]) + timedelta(minutes=35)
        events.append(
            {
                "event_id": f"event-correction-{correction_index + 1:03d}",
                "zone_id": source["zone_id"],
                "event_type": "foliar_fertilizer",
                "occurred_at": occurred_at.isoformat(),
                "raw_text": f"修正记录：{source['raw_text']}，实际为喷施叶面肥",
                "details": json.dumps(
                    {"corrected_from": source["event_type"], "corrected_to": "foliar_fertilizer"},
                    ensure_ascii=False,
                ),
                "version": "2",
                "corrects_event_id": source["event_id"],
                "status": "active",
                "source_type": "mock",
                "created_by": "fixture",
            }
        )
    return events


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate_fixture(output_root: Path, seed: int = SEED) -> dict[str, Any]:
    output_root = Path(output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    devices = _build_devices()
    cameras = _build_cameras()
    readings = _build_readings(devices, seed)
    farm_events = _build_farm_events()

    _write_json(output_root / "greenhouses.json", list(GREENHOUSES))
    _write_json(output_root / "zones.json", list(ZONES))
    _write_json(output_root / "devices.json", devices)
    _write_json(output_root / "cameras.json", cameras)
    _write_csv(
        output_root / "sensor_readings.csv",
        readings,
        ["device_id", "observed_at", "value", "quality_flag", "source_type"],
    )
    _write_csv(
        output_root / "farm_events.csv",
        farm_events,
        [
            "event_id",
            "zone_id",
            "event_type",
            "occurred_at",
            "raw_text",
            "details",
            "version",
            "corrects_event_id",
            "status",
            "source_type",
            "created_by",
        ],
    )

    data_files = [
        "greenhouses.json",
        "zones.json",
        "devices.json",
        "cameras.json",
        "sensor_readings.csv",
        "farm_events.csv",
    ]
    manifest: dict[str, Any] = {
        "fixture_name": "tomato_trace_shared_demo_v1",
        "seed": seed,
        "generation_date": "2026-11-02",
        "timezone": "+08:00",
        "reading_window": {
            "start": READING_START.isoformat(),
            "end": READING_END.isoformat(),
            "interval_minutes": 5,
        },
        "counts": {
            "greenhouses": len(GREENHOUSES),
            "zones": len(ZONES),
            "sensor_devices": len(devices),
            "cameras": len(cameras),
            "sensor_readings": len(readings),
            "farm_events": len(farm_events),
            "correction_events": sum(1 for event in farm_events if event["corrects_event_id"]),
        },
        "scenarios": [
            "normal",
            "high_humidity",
            "missing_readings",
            "outlier",
            "device_offline",
            "conflicting_sensor_flags",
            "corrected_farm_events",
        ],
        "source_policy": "all generated operational data is explicitly mock",
        "files": {
            name: {"sha256": _sha256(output_root / name), "bytes": (output_root / name).stat().st_size}
            for name in data_files
        },
    }
    _write_json(output_root / "fixture_manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the frozen TomatoTrace fixture")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/mock/shared_v1"),
        help="Destination directory",
    )
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    manifest = generate_fixture(args.output, args.seed)
    print(json.dumps(manifest["counts"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
