from __future__ import annotations

import json
from datetime import datetime, timezone

from flask import current_app, request
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.errors import ApiError
from backend.pagination import page_response, parse_pagination
from backend.security import current_claims, require_roles
from backend.serialization import jsonable
from backend.validation import json_body, optional_text, parse_datetime, require_text


class AgronomicEventResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self):
        pagination = parse_pagination()
        filters = {
            "zone_id": "e.zone_id",
            "event_type": "e.event_type",
            "status": "e.status",
        }
        conditions = ["1 = 1"]
        parameters: list[object] = []
        for name, column in filters.items():
            value = request.args.get(name, "").strip()
            if value:
                conditions.append(f"{column} = %s")
                parameters.append(value)
        where_clause = " AND ".join(conditions)

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT COUNT(*) AS total
                    FROM agronomic_event AS e
                    WHERE {where_clause}
                    """,
                    parameters,
                )
                total = cursor.fetchone()["total"]
                cursor.execute(
                    f"""
                    SELECT
                        e.id,
                        e.zone_id,
                        e.event_type,
                        e.occurred_at,
                        e.raw_text,
                        e.details,
                        e.version,
                        e.corrects_event_id,
                        e.status,
                        e.source_type,
                        e.created_at
                    FROM agronomic_event AS e
                    WHERE {where_clause}
                    ORDER BY e.occurred_at DESC, e.id
                    LIMIT %s OFFSET %s
                    """,
                    [*parameters, pagination.page_size, pagination.offset],
                )
                items = cursor.fetchall()
        return page_response(jsonable(items), total, pagination)

    @require_roles("admin", "service")
    def post(self):
        payload = json_body()
        zone_id = require_text(payload, "zone_id", max_length=80)
        raw_text = require_text(payload, "raw_text", max_length=2000)
        event_type = require_text(payload, "event_type", max_length=80)
        corrects_event_id = optional_text(payload, "corrects_event_id")
        occurred_text = payload.get("occurred_at")
        occurred_at = (
            parse_datetime(occurred_text, "occurred_at")
            if isinstance(occurred_text, str)
            else datetime.now(timezone.utc)
        )
        claims = current_claims()

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                original = None
                if corrects_event_id:
                    cursor.execute(
                        """
                        SELECT id, zone_id, version
                        FROM agronomic_event
                        WHERE id = %s
                        FOR UPDATE
                        """,
                        (corrects_event_id,),
                    )
                    original = cursor.fetchone()
                    if original is None:
                        raise ApiError(404, "not_found", "The corrected event does not exist")
                    if original["zone_id"] != zone_id:
                        raise ApiError(422, "validation_error", "Correction zone does not match")

                version = int(original["version"]) + 1 if original else 1
                cursor.execute(
                    """
                    INSERT INTO agronomic_event (
                        zone_id, event_type, occurred_at, raw_text, details,
                        version, corrects_event_id, source_type, created_by
                    )
                    VALUES (
                        %s, %s, %s, %s, %s::jsonb,
                        %s, %s, 'derived', %s
                    )
                    RETURNING
                        id, zone_id, event_type, occurred_at, raw_text, details,
                        version, corrects_event_id, status, source_type, created_at
                    """,
                    (
                        zone_id,
                        event_type,
                        occurred_at,
                        raw_text,
                        json.dumps({"source": "user_correction"} if corrects_event_id else {}),
                        version,
                        corrects_event_id,
                        claims["sub"],
                    ),
                )
                created = cursor.fetchone()
                cursor.execute(
                    """
                    INSERT INTO audit_log (
                        user_id, action_type, entity_type, entity_id, details
                    )
                    VALUES (%s, %s, 'agronomic_event', %s, %s::jsonb)
                    """,
                    (
                        claims["sub"],
                        "event_corrected" if corrects_event_id else "event_created",
                        str(created["id"]),
                        json.dumps({"version": version}),
                    ),
                )
        return jsonable(created), 201
