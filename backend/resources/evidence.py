from __future__ import annotations

from flask import current_app
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.errors import ApiError
from backend.security import require_roles
from backend.serialization import jsonable


class SessionEvidenceResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self, session_id: str):
        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        s.id AS session_id,
                        s.zone_id,
                        s.question,
                        er.id AS evidence_id,
                        er.audit_version,
                        er.status,
                        er.confidence,
                        er.recommendation,
                        er.sensor_facts,
                        er.vision_facts,
                        er.knowledge_citations,
                        er.farm_events,
                        er.risk_facts,
                        er.missing_evidence,
                        er.conflicting_evidence,
                        COALESCE((
                            SELECT jsonb_agg(
                                jsonb_build_object(
                                    'evidence_type', el.evidence_type,
                                    'reference_id', el.reference_id,
                                    'tool_call_id', el.tool_call_id,
                                    'details', el.details
                                ) ORDER BY el.id
                            )
                            FROM evidence_link AS el
                            WHERE el.evidence_id = er.id
                        ), '[]'::jsonb) AS evidence_links
                    FROM ai_session AS s
                    JOIN evidence_record AS er ON er.session_id = s.id
                    WHERE s.id = %s
                    ORDER BY er.audit_version DESC
                    """,
                    (session_id,),
                )
                items = cursor.fetchall()
        if not items:
            raise ApiError(404, "not_found", "No evidence was found for the session")
        return {"items": jsonable(items)}
