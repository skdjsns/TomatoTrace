from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import UUID

from flask import current_app, request
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.errors import ApiError
from backend.pagination import page_response, parse_pagination
from backend.security import current_claims, require_roles
from backend.serialization import jsonable
from backend.validation import (
    ALLOWED_ACTIONS,
    ALLOWED_DEVICES,
    json_body,
    optional_text,
    parse_int,
    require_text,
)


def _load_action(cursor, action_id: str):
    cursor.execute(
        """
        SELECT
            ar.*,
            ae.id AS execution_id,
            ae.mode,
            ae.accepted,
            ae.expected_effects,
            ae.risk_flags,
            ae.executed_at
        FROM action_request AS ar
        LEFT JOIN action_execution AS ae ON ae.request_id = ar.id
        WHERE ar.id = %s
        FOR UPDATE OF ar
        """,
        (action_id,),
    )
    action = cursor.fetchone()
    if action is None:
        raise ApiError(404, "not_found", "The action request does not exist")
    return action


class ActionRequestResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self):
        pagination = parse_pagination()
        conditions = ["1 = 1"]
        parameters: list[object] = []
        zone_id = request.args.get("zone_id", "").strip()
        status = request.args.get("status", "").strip()
        if zone_id:
            conditions.append("zone_id = %s")
            parameters.append(zone_id)
        if status:
            conditions.append("status = %s")
            parameters.append(status)
        where_clause = " AND ".join(conditions)

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT COUNT(*) AS total
                    FROM v_action_queue
                    WHERE {where_clause}
                    """,
                    parameters,
                )
                total = cursor.fetchone()["total"]
                cursor.execute(
                    f"""
                    SELECT *
                    FROM v_action_queue AS aq
                    WHERE {where_clause}
                    ORDER BY aq.created_at DESC, aq.id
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
        device_type = require_text(payload, "device_type", max_length=20)
        action_name = require_text(payload, "action", max_length=20)
        if device_type not in ALLOWED_DEVICES:
            raise ApiError(422, "validation_error", "device_type is invalid")
        if action_name not in ALLOWED_ACTIONS:
            raise ApiError(422, "validation_error", "action is invalid")
        duration = parse_int(payload, "duration_minutes", minimum=1, maximum=120)
        raw_evidence_id = optional_text(payload, "evidence_id")
        evidence_id = None
        if raw_evidence_id:
            try:
                evidence_id = UUID(raw_evidence_id)
            except ValueError as exc:
                raise ApiError(422, "validation_error", "evidence_id must be a UUID") from exc
        claims = current_claims()
        target = payload.get("target")
        if target is not None and not isinstance(target, (int, float)):
            raise ApiError(422, "validation_error", "target must be numeric or null")
        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                if evidence_id is not None:
                    cursor.execute(
                        "SELECT zone_id FROM evidence_record WHERE id = %s",
                        (evidence_id,),
                    )
                    evidence = cursor.fetchone()
                    if evidence is None:
                        raise ApiError(404, "not_found", "The evidence record does not exist")
                    if evidence["zone_id"] != zone_id:
                        raise ApiError(
                            422,
                            "zone_mismatch",
                            "The evidence record belongs to another zone",
                        )
                cursor.execute(
                    """
                    INSERT INTO action_request (
                        zone_id, evidence_id, requested_by, device_type, action,
                        target, duration_minutes, status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'proposed')
                    RETURNING *
                    """,
                    (
                        zone_id,
                        evidence_id,
                        claims["sub"],
                        device_type,
                        action_name,
                        target,
                        duration,
                    ),
                )
                created = cursor.fetchone()
        return jsonable(created), 201


class ActionApprovalResource(Resource):
    @require_roles("admin")
    def post(self, action_id: str):
        payload = json_body()
        decision = payload.get("decision")
        if decision not in {"approved", "rejected"}:
            raise ApiError(422, "validation_error", "decision must be approved or rejected")
        claims = current_claims()

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                action = _load_action(cursor, action_id)
                if action["status"] == "approved" and decision == "approved":
                    return {**jsonable(action), "idempotent": True}
                if action["status"] not in {"proposed", "validated"}:
                    raise ApiError(409, "invalid_state", "The action can no longer be decided")

                if decision == "rejected":
                    cursor.execute(
                        "UPDATE action_request SET status = 'rejected' WHERE id = %s",
                        (action_id,),
                    )
                else:
                    if action["status"] == "proposed":
                        cursor.execute(
                            "UPDATE action_request SET status = 'validated' WHERE id = %s",
                            (action_id,),
                        )
                    cursor.execute(
                        """
                        UPDATE action_request
                           SET status = 'approved',
                               approved_by = %s,
                               approved_at = NOW()
                         WHERE id = %s
                        """,
                        (claims["sub"], action_id),
                    )
                cursor.execute(
                    """
                    INSERT INTO audit_log (
                        user_id, action_type, entity_type, entity_id, details
                    )
                    VALUES (%s, %s, 'action_request', %s, %s::jsonb)
                    """,
                    (
                        claims["sub"],
                        f"action_{decision}",
                        action_id,
                        json.dumps({"decision": decision}),
                    ),
                )
                updated = _load_action(cursor, action_id)
        return jsonable(updated)


class ActionSimulationResource(Resource):
    @require_roles("admin")
    def post(self, action_id: str):
        claims = current_claims()
        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                action = _load_action(cursor, action_id)
                if action["execution_id"] is not None:
                    return {**jsonable(action), "idempotent": True}
                if action["status"] != "approved":
                    raise ApiError(409, "invalid_state", "The action is not approved")

                cursor.execute(
                    "UPDATE action_request SET status = 'simulated' WHERE id = %s",
                    (action_id,),
                )
                cursor.execute(
                    """
                    INSERT INTO action_execution (
                        request_id, mode, accepted, expected_effects, risk_flags
                    )
                    VALUES (
                        %s, 'simulation', TRUE,
                        %s::jsonb, %s::jsonb
                    )
                    RETURNING
                        id, request_id, mode, accepted,
                        expected_effects, risk_flags, executed_at
                    """,
                    (
                        action_id,
                        json.dumps(["降低湿度", "增加空气流动"], ensure_ascii=False),
                        json.dumps(["开花期避免温度骤降"], ensure_ascii=False),
                    ),
                )
                execution = cursor.fetchone()
                cursor.execute(
                    """
                    INSERT INTO audit_log (
                        user_id, action_type, entity_type, entity_id, details
                    )
                    VALUES (
                        %s, 'action_simulated', 'action_execution', %s, %s::jsonb
                    )
                    """,
                    (
                        claims["sub"],
                        str(execution["id"]),
                        json.dumps({"request_id": action_id}),
                    ),
                )
        return jsonable(execution)
