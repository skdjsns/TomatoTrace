from __future__ import annotations

import json

from flask import current_app
from flask_restful import Resource
from psycopg.rows import dict_row

from agent.orchestrator import run_agent
from backend.db import get_connection
from backend.errors import ApiError
from backend.security import current_claims, require_roles
from backend.serialization import jsonable
from backend.validation import json_body, optional_text, require_text


class AssistantAskResource(Resource):
    @require_roles("observer", "admin", "service")
    def post(self):
        payload = json_body()
        question = require_text(payload, "question", max_length=2000)
        zone_id = require_text(payload, "zone_id", max_length=100)
        image_id = optional_text(payload, "image_id")
        corrects_event_id = optional_text(payload, "corrects_event_id")
        requested_session_id = optional_text(payload, "session_id")
        use_model = bool(payload.get("use_model", True))
        claims = current_claims()

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                if requested_session_id:
                    cursor.execute(
                        """
                        SELECT id, zone_id
                        FROM ai_session
                        WHERE id = %s
                        """,
                        (requested_session_id,),
                    )
                    existing_session = cursor.fetchone()
                    if existing_session is None:
                        raise ApiError(404, "not_found", "The requested AI session does not exist")
                    if existing_session["zone_id"] != zone_id:
                        raise ApiError(409, "zone_mismatch", "The requested AI session belongs to another zone")
                    session_id = str(existing_session["id"])
                    cursor.execute(
                        """
                        UPDATE ai_session
                           SET status = 'running', question = %s, completed_at = NULL
                         WHERE id = %s
                        """,
                        (question, session_id),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO ai_session (
                            zone_id, user_id, question, status, model_id
                        )
                        VALUES (%s, %s, %s, 'running', 'qwen3-4b')
                        RETURNING id
                        """,
                        (zone_id, claims["sub"], question),
                    )
                    session_id = str(cursor.fetchone()["id"])

        try:
            result = run_agent(
                question,
                zone_id,
                image_id=image_id,
                corrects_event_id=corrects_event_id,
                use_model=use_model,
            )
        except Exception as exc:
            with get_connection(current_app.config["DATABASE_URL"]) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE ai_session
                           SET status = 'failed', completed_at = NOW()
                         WHERE id = %s
                        """,
                        (session_id,),
                    )
            raise ApiError(503, "agent_failed", f"Agent execution failed: {exc}") from exc

        evidence = result["evidence"]
        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COALESCE(MAX(turn_index), -1) + 1 AS next_turn
                    FROM ai_turn
                    WHERE session_id = %s
                    """,
                    (session_id,),
                )
                user_turn_index = cursor.fetchone()["next_turn"]
                assistant_turn_index = user_turn_index + 1
                cursor.execute(
                    """
                    INSERT INTO ai_turn (session_id, turn_index, role, content)
                    VALUES (%s, %s, 'user', %s),
                           (%s, %s, 'assistant', %s)
                    RETURNING id, turn_index
                    """,
                    (
                        session_id,
                        user_turn_index,
                        question,
                        session_id,
                        assistant_turn_index,
                        result["answer"],
                    ),
                )
                turns = {row["turn_index"]: row["id"] for row in cursor.fetchall()}
                assistant_turn_id = turns[assistant_turn_index]

                cursor.execute(
                    """
                    SELECT COALESCE(MAX(audit_version), 0) + 1 AS next_version
                    FROM evidence_record
                    WHERE session_id = %s
                    """,
                    (session_id,),
                )
                audit_version = cursor.fetchone()["next_version"]
                if corrects_event_id:
                    cursor.execute(
                        """
                        UPDATE evidence_record
                           SET status = 'superseded'
                         WHERE session_id = %s AND status <> 'superseded'
                        """,
                        (session_id,),
                    )

                tool_call_ids: dict[str, list[str]] = {}
                for item in result["tool_trace"]:
                    raw_result = next(
                        (
                            tool["result"]
                            for tool in result["tool_results"]
                            if tool["tool_name"] == item["tool_name"]
                        ),
                        {},
                    )
                    cursor.execute(
                        """
                        INSERT INTO tool_call (
                            turn_id, tool_name, arguments, result, status, duration_ms
                        )
                        VALUES (%s, %s, %s::jsonb, %s::jsonb, %s, %s)
                        RETURNING id
                        """,
                        (
                            assistant_turn_id,
                            item["tool_name"],
                            json.dumps(item["arguments"], ensure_ascii=False),
                            json.dumps(raw_result, ensure_ascii=False),
                            item["status"],
                            item["duration_ms"],
                        ),
                    )
                    tool_call_ids.setdefault(item["tool_name"], []).append(
                        str(cursor.fetchone()["id"])
                    )

                cursor.execute(
                    """
                    INSERT INTO evidence_record (
                        session_id, zone_id, audit_version, status, confidence,
                        recommendation, sensor_facts, vision_facts, knowledge_citations,
                        farm_events, risk_facts, missing_evidence, conflicting_evidence
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s::jsonb, %s::jsonb, %s::jsonb,
                        %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb
                    )
                    RETURNING id, created_at
                    """,
                    (
                        session_id,
                        zone_id,
                        audit_version,
                        evidence["status"],
                        evidence.get("confidence", 0.45),
                        evidence["recommendation"],
                        json.dumps(evidence.get("sensor_facts", []), ensure_ascii=False),
                        json.dumps(evidence.get("vision_facts", []), ensure_ascii=False),
                        json.dumps(evidence.get("knowledge_citations", []), ensure_ascii=False),
                        json.dumps(evidence.get("farm_events", []), ensure_ascii=False),
                        json.dumps(evidence.get("risk_facts", []), ensure_ascii=False),
                        json.dumps(evidence.get("missing_evidence", []), ensure_ascii=False),
                        json.dumps(evidence.get("conflicting_evidence", []), ensure_ascii=False),
                    ),
                )
                evidence_row = cursor.fetchone()

                links: list[tuple[str, str, str | None]] = []
                sensor_tool_calls = tool_call_ids.get("get_sensor_series", [])
                links.extend(
                    (
                        "sensor",
                        str(item.get("metric")),
                        sensor_tool_calls[0] if sensor_tool_calls else None,
                    )
                    for item in evidence.get("sensor_facts", [])
                    if item.get("metric") is not None
                )
                links.extend(
                    ("image", str(item.get("vision_run_id")), None)
                    for item in evidence.get("vision_facts", [])
                    if item.get("vision_run_id") is not None
                )
                links.extend(
                    ("knowledge", str(item.get("chunk_id")), None)
                    for item in evidence.get("knowledge_citations", [])
                    if item.get("chunk_id") is not None
                )
                links.extend(
                    ("farm_event", str(item.get("id")), None)
                    for item in evidence.get("farm_events", [])
                    if item.get("id") is not None
                )
                for evidence_type, reference_id, tool_call_id in links:
                    if evidence_type == "sensor" and tool_call_id is None:
                        raise ApiError(
                            500,
                            "evidence_link_error",
                            "Sensor evidence has no persisted tool-call reference",
                        )
                    cursor.execute(
                        """
                        INSERT INTO evidence_link (
                            evidence_id, evidence_type, reference_id, tool_call_id
                        )
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT DO NOTHING
                        """,
                        (evidence_row["id"], evidence_type, reference_id, tool_call_id),
                    )
                for tool in result["tool_results"]:
                    if tool["tool_name"] != "simulate_environment_action":
                        continue
                    action_id = tool["result"].get("id")
                    if not action_id:
                        raise ApiError(
                            500,
                            "action_evidence_link_error",
                            "Action tool result has no persisted action request ID",
                        )
                    cursor.execute(
                        """
                        UPDATE action_request
                           SET evidence_id = %s
                         WHERE id = %s AND zone_id = %s AND evidence_id IS NULL
                        RETURNING id
                        """,
                        (evidence_row["id"], action_id, zone_id),
                    )
                    linked_action = cursor.fetchone()
                    if linked_action is None:
                        cursor.execute(
                            """
                            SELECT evidence_id
                            FROM action_request
                            WHERE id = %s AND zone_id = %s
                            """,
                            (action_id, zone_id),
                        )
                        existing_action = cursor.fetchone()
                        if existing_action is None or existing_action["evidence_id"] != evidence_row["id"]:
                            raise ApiError(
                                409,
                                "action_evidence_link_error",
                                "Action request could not be linked to this evidence record",
                            )
                cursor.execute(
                    """
                    UPDATE ai_session
                       SET status = 'completed', completed_at = NOW()
                     WHERE id = %s
                    """,
                    (session_id,),
                )

        evidence["id"] = str(evidence_row["id"])
        evidence["session_id"] = session_id
        evidence["audit_version"] = audit_version
        return {
            "session_id": session_id,
            "answer": result["answer"],
            "evidence": jsonable(evidence),
            "tool_trace": jsonable(result["tool_trace"]),
            "degraded_tools": jsonable(result.get("degraded_tools", [])),
            "planner_source": result["planner_source"],
        }
