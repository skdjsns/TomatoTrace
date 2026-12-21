from __future__ import annotations

from datetime import datetime, timezone

import psycopg
import pytest


def _insert_action(
    connection: psycopg.Connection,
    *,
    request_id: str,
    status: str,
) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO action_request (
                id, zone_id, requested_by, device_type, action,
                target, duration_minutes, status
            )
            VALUES (%s, 'zone-east-north', %s, 'fan', 'on', 80, 20, %s)
            """,
            (
                request_id,
                _user_id(connection, "admin"),
                status,
            ),
        )


def _user_id(connection: psycopg.Connection, username: str) -> str:
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM app_user WHERE username = %s", (username,))
        return str(cursor.fetchone()[0])


def test_duplicate_sensor_timestamp_is_rejected(db_conn: psycopg.Connection) -> None:
    row = (
        "zone-east-north-air-temp",
        datetime(2026, 11, 2, 12, 0, tzinfo=timezone.utc),
        25.5,
        "valid",
        "mock",
    )
    statement = """
        INSERT INTO sensor_reading
            (device_id, observed_at, value, quality_flag, source_type)
        VALUES (%s, %s, %s, %s, %s)
    """
    with db_conn.cursor() as cursor:
        cursor.execute(statement, row)
    with pytest.raises(psycopg.errors.UniqueViolation):
        with db_conn.cursor() as cursor:
            cursor.execute(statement, row)


def test_zero_and_missing_have_distinct_semantics(db_conn: psycopg.Connection) -> None:
    with db_conn.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO sensor_reading
                (device_id, observed_at, value, quality_flag, source_type)
            VALUES
                ('zone-east-north-light', '2026-11-02T00:00:00+08:00', 0, 'valid', 'mock')
            """
        )
    with pytest.raises(psycopg.errors.CheckViolation):
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO sensor_reading
                    (device_id, observed_at, value, quality_flag, source_type)
                VALUES
                    ('zone-east-north-light', '2026-11-02T00:01:00+08:00', NULL, 'valid', 'mock')
                """
            )


def test_correction_supersedes_original_without_deleting_it(db_conn: psycopg.Connection) -> None:
    with db_conn.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, status
            FROM agronomic_event
            WHERE id = 'event-001'
            """
        )
        original_before = cursor.fetchone()
        cursor.execute(
            """
            SELECT id, version, corrects_event_id
            FROM agronomic_event
            WHERE corrects_event_id = 'event-001'
            """
        )
        correction = cursor.fetchone()
        cursor.execute("SELECT status FROM agronomic_event WHERE id = 'event-001'")
        original_after = cursor.fetchone()

    assert original_before is not None
    assert correction is not None
    assert correction[1] == 2
    assert original_after[0] == "superseded"


def test_second_correction_of_same_event_is_rejected(db_conn: psycopg.Connection) -> None:
    with db_conn.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO agronomic_event (
                id, zone_id, event_type, occurred_at, raw_text,
                details, version, corrects_event_id, source_type
            )
            VALUES (
                'test-source-correction-001',
                'zone-east-south',
                'irrigation',
                '2026-10-20T09:00:00+08:00',
                'original event',
                '{}'::jsonb,
                1,
                NULL,
                'derived'
            )
            """
        )
        cursor.execute(
            """
            INSERT INTO agronomic_event (
                id, zone_id, event_type, occurred_at, raw_text,
                details, version, corrects_event_id, source_type
            )
            VALUES (
                'test-correction-event-002',
                'zone-east-south',
                'foliar_fertilizer',
                '2026-10-20T10:00:00+08:00',
                'first correction',
                '{}'::jsonb,
                2,
                'test-source-correction-001',
                'derived'
            )
            """
        )

    with pytest.raises(psycopg.errors.UniqueViolation):
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO agronomic_event (
                    id, zone_id, event_type, occurred_at, raw_text,
                    details, version, corrects_event_id, source_type
                )
                VALUES (
                    'test-correction-event-002-second',
                    'zone-east-south',
                    'foliar_fertilizer',
                    '2026-10-20T10:05:00+08:00',
                    'duplicate correction',
                    '{}'::jsonb,
                    2,
                    'test-source-correction-001',
                    'derived'
                )
                """
            )


def test_unapproved_action_cannot_execute(db_conn: psycopg.Connection) -> None:
    _insert_action(db_conn, request_id="00000000-0000-0000-0000-000000000901", status="proposed")

    with pytest.raises(psycopg.errors.CheckViolation):
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO action_execution
                    (id, request_id, mode, accepted, expected_effects, risk_flags)
                VALUES
                    (
                        '00000000-0000-0000-0000-000000000902',
                        '00000000-0000-0000-0000-000000000901',
                        'simulation', true, '[]'::jsonb, '[]'::jsonb
                    )
                """
            )


def test_failed_two_step_action_transaction_rolls_back_first_write(
    db_conn: psycopg.Connection,
) -> None:
    request_id = "00000000-0000-0000-0000-000000000911"
    _insert_action(db_conn, request_id=request_id, status="proposed")

    with pytest.raises(psycopg.errors.CheckViolation):
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO action_execution (
                    request_id, mode, accepted, expected_effects, risk_flags
                )
                VALUES (%s, 'simulation', TRUE, '[]'::jsonb, '[]'::jsonb)
                """,
                (request_id,),
            )

    db_conn.rollback()
    with db_conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM action_request WHERE id = %s", (request_id,))
        remaining = cursor.fetchone()[0]
    assert remaining == 0
