from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg


@dataclass(frozen=True)
class ImportReport:
    batch_id: str
    duplicate: bool
    input_rows: int
    inserted: int
    duplicates: int
    rejected: int


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_json(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _fetch_id(connection: psycopg.Connection, query: str, params: tuple[Any, ...]) -> str:
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        row = cursor.fetchone()
    if row is None:
        raise RuntimeError(f"Required seed row not found: {params}")
    return str(row[0])


def import_fixture(connection: psycopg.Connection, fixture_root: Path) -> ImportReport:
    fixture_root = Path(fixture_root)
    manifest_path = fixture_root / "fixture_manifest.json"
    files = json.loads(manifest_path.read_text(encoding='utf-8-sig'))['files']
    # Verify the six frozen inputs even if this manifest was imported before.
    for name in ('greenhouses.json','zones.json','devices.json','cameras.json','sensor_readings.csv','farm_events.csv'):
        item = files.get(name, {})
        data_file = fixture_root / name
        if not data_file.is_file() or item.get('bytes') != data_file.stat().st_size or item.get('sha256') != _sha256(data_file):
            raise ValueError(f'Fixture checksum mismatch: {name}')
    manifest_sha = _sha256(manifest_path)
    file_name = f"{fixture_root.name}/fixture_manifest.json"

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id
            FROM import_batch
            WHERE file_name = %s AND file_sha256 = %s
            """,
            (file_name, manifest_sha),
        )
        existing = cursor.fetchone()
    if existing is not None:
        return ImportReport(
            batch_id=str(existing[0]),
            duplicate=True,
            input_rows=0,
            inserted=0,
            duplicates=0,
            rejected=0,
        )

    imported_by = _fetch_id(connection, "SELECT id FROM app_user WHERE username = %s", ("fixture",))

    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO import_batch (
                    file_name, file_sha256, source_type, status, imported_by
                )
                VALUES (%s, %s, 'mock', 'running', %s)
                RETURNING id
                """,
                (file_name, manifest_sha, imported_by),
            )
            batch_id = str(cursor.fetchone()[0])

        greenhouses = _read_json(fixture_root / "greenhouses.json")
        zones = _read_json(fixture_root / "zones.json")
        devices = _read_json(fixture_root / "devices.json")
        cameras = _read_json(fixture_root / "cameras.json")
        events = _read_csv(fixture_root / "farm_events.csv")

        with connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO greenhouse (
                    id, greenhouse_code, name, location_label, source_type
                )
                VALUES (
                    %(greenhouse_id)s, %(greenhouse_code)s, %(name)s,
                    %(location_label)s, %(source_type)s
                )
                ON CONFLICT (id) DO NOTHING
                """,
                greenhouses,
            )
            cursor.executemany(
                """
                INSERT INTO zone (
                    id, greenhouse_id, zone_code, name, crop_stage, source_type
                )
                VALUES (
                    %(zone_id)s, %(greenhouse_id)s, %(zone_code)s,
                    %(name)s, %(crop_stage)s, %(source_type)s
                )
                ON CONFLICT (id) DO NOTHING
                """,
                zones,
            )
            cursor.executemany(
                """
                INSERT INTO device (
                    id, zone_id, device_code, device_type, metric, unit, status, source_type
                )
                VALUES (
                    %(device_id)s, %(zone_id)s, %(device_code)s,
                    %(device_type)s, %(metric)s, %(unit)s, %(status)s, %(source_type)s
                )
                ON CONFLICT (id) DO NOTHING
                """,
                devices,
            )
            cursor.executemany(
                """
                INSERT INTO camera (
                    id, zone_id, camera_code, status, source_type
                )
                VALUES (
                    %(camera_id)s, %(zone_id)s, %(camera_code)s,
                    %(status)s, %(source_type)s
                )
                ON CONFLICT (id) DO NOTHING
                """,
                cameras,
            )

            cursor.execute(
                """
                CREATE TEMP TABLE staging_sensor_reading (
                    device_id TEXT,
                    observed_at TEXT,
                    value TEXT,
                    quality_flag TEXT,
                    source_type TEXT
                ) ON COMMIT DROP
                """
            )

        readings_path = fixture_root / "sensor_readings.csv"
        with readings_path.open("rb") as stream:
            with connection.cursor().copy(
                """
                COPY staging_sensor_reading
                    (device_id, observed_at, value, quality_flag, source_type)
                FROM STDIN WITH (FORMAT CSV, HEADER TRUE)
                """
            ) as copy:
                while block := stream.read(1024 * 1024):
                    copy.write(block)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                WITH inserted AS (
                    INSERT INTO sensor_reading (
                        device_id, observed_at, value, quality_flag, source_type
                    )
                    SELECT
                        device_id,
                        observed_at::timestamptz,
                        NULLIF(value, '')::numeric,
                        quality_flag,
                        source_type
                    FROM staging_sensor_reading
                    ON CONFLICT (device_id, observed_at) DO NOTHING
                    RETURNING 1
                )
                SELECT COUNT(*) FROM inserted
                """
            )
            inserted_readings = cursor.fetchone()[0]
            cursor.execute('SELECT COUNT(*) FROM staging_sensor_reading')
            input_readings = cursor.fetchone()[0]

        ordered_events = sorted(
            events,
            key=lambda item: (bool(item["corrects_event_id"]), item["event_id"]),
        )
        event_names = [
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
        ]
        event_payload = [
            {
                **{key: event[key] for key in event_names},
                "details": json.dumps(json.loads(event["details"]), ensure_ascii=False),
                "version": int(event["version"]),
                "corrects_event_id": event["corrects_event_id"] or None,
                "created_by": imported_by,
            }
            for event in ordered_events
        ]
        with connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO agronomic_event (
                    id, zone_id, event_type, occurred_at, raw_text, details,
                    version, corrects_event_id, status, source_type, created_by
                )
                VALUES (
                    %(event_id)s, %(zone_id)s, %(event_type)s, %(occurred_at)s,
                    %(raw_text)s, %(details)s::jsonb, %(version)s,
                    %(corrects_event_id)s, %(status)s, %(source_type)s, %(created_by)s
                )
                ON CONFLICT (id) DO NOTHING
                """,
                event_payload,
            )

        counts = {
            "greenhouses": len(greenhouses),
            "zones": len(zones),
            "sensor_devices": len(devices),
            "cameras": len(cameras),
            "sensor_readings": inserted_readings,
            "farm_events": len(events),
            "correction_events": sum(1 for event in events if event["corrects_event_id"]),
        }
        input_rows = sum(len(value) for value in (greenhouses, zones, devices, cameras, events)) + input_readings
        duplicate_rows = input_rows - (
            len(greenhouses)
            + len(zones)
            + len(devices)
            + len(cameras)
            + len(events)
            + inserted_readings
        )
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE import_batch
                   SET status = 'completed',
                       input_rows = %s,
                       inserted_rows = %s,
                       duplicate_rows = %s,
                       rejected_rows = 0,
                       counts = %s::jsonb,
                       completed_at = NOW()
                 WHERE id = %s
                """,
                (
                    input_rows,
                    inserted_readings,
                    duplicate_rows,
                    json.dumps(counts, ensure_ascii=False),
                    batch_id,
                ),
            )
            cursor.execute(
                """
                INSERT INTO audit_log (
                    user_id, action_type, entity_type, entity_id, details
                )
                VALUES (%s, 'fixture_imported', 'import_batch', %s, %s::jsonb)
                """,
                (imported_by, batch_id, json.dumps(counts, ensure_ascii=False)),
            )

    return ImportReport(
        batch_id=batch_id,
        duplicate=False,
        input_rows=input_rows,
        inserted=inserted_readings,
        duplicates=duplicate_rows,
        rejected=0,
    )
