from __future__ import annotations

from flask import current_app, request
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.errors import ApiError
from backend.security import require_roles
from backend.serialization import jsonable
from backend.validation import ALLOWED_METRICS, parse_datetime


class SensorSummaryResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self, zone_id: str):
        start_text = request.args.get("start")
        end_text = request.args.get("end")
        if bool(start_text) != bool(end_text):
            raise ApiError(
                422,
                "validation_error",
                "start and end must be provided together",
            )
        conditions = ["d.zone_id = %s"]
        parameters: list[object] = [zone_id]
        if start_text and end_text:
            start = parse_datetime(start_text, "start")
            end = parse_datetime(end_text, "end")
            if end <= start:
                raise ApiError(422, "validation_error", "end must be later than start")
            conditions.extend(
                [
                    "sr.observed_at >= %s",
                    "sr.observed_at <= %s",
                ]
            )
            parameters.extend([start, end])
        where_clause = " AND ".join(conditions)

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT
                        d.metric,
                        d.unit,
                        COUNT(*) AS total_count,
                        COUNT(*) FILTER (WHERE sr.quality_flag = 'valid') AS valid_count,
                        COUNT(*) FILTER (WHERE sr.quality_flag = 'missing') AS missing_count,
                        COUNT(*) FILTER (WHERE sr.quality_flag = 'device_offline') AS offline_count,
                        COUNT(*) FILTER (WHERE sr.quality_flag = 'outlier') AS outlier_count,
                        COUNT(*) FILTER (WHERE sr.quality_flag = 'conflict') AS conflict_count,
                        ROUND(AVG(sr.value) FILTER (WHERE sr.quality_flag = 'valid'), 3) AS mean,
                        MIN(sr.value) FILTER (WHERE sr.quality_flag = 'valid') AS min,
                        MAX(sr.value) FILTER (WHERE sr.quality_flag = 'valid') AS max,
                        MAX(sr.observed_at) AS latest_observed_at
                    FROM sensor_reading AS sr
                    JOIN device AS d ON d.id = sr.device_id
                    WHERE {where_clause}
                    GROUP BY d.metric, d.unit
                    ORDER BY d.metric
                    """,
                    parameters,
                )
                items = cursor.fetchall()
        return {"zone_id": zone_id, "items": jsonable(items)}


class SensorSeriesResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self, zone_id: str):
        metric = request.args.get("metric", "")
        if metric not in ALLOWED_METRICS:
            raise ApiError(422, "validation_error", "metric is invalid")
        try:
            start = parse_datetime(request.args["start"], "start")
            end = parse_datetime(request.args["end"], "end")
        except KeyError as exc:
            raise ApiError(422, "validation_error", "start and end are required") from exc
        if end <= start:
            raise ApiError(422, "validation_error", "end must be later than start")
        try:
            limit = int(request.args.get("limit", "200"))
        except ValueError as exc:
            raise ApiError(422, "validation_error", "limit must be an integer") from exc
        if not 1 <= limit <= 500:
            raise ApiError(422, "validation_error", "limit must be between 1 and 500")

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT COUNT(*) AS total
                    FROM sensor_reading AS sr
                    JOIN device AS d ON d.id = sr.device_id
                    WHERE d.zone_id = %s
                      AND d.metric = %s
                      AND sr.observed_at >= %s
                      AND sr.observed_at <= %s
                    """,
                    (zone_id, metric, start, end),
                )
                total = cursor.fetchone()["total"]
                cursor.execute(
                    """
                    SELECT
                        sr.observed_at,
                        sr.value,
                        d.unit,
                        sr.quality_flag,
                        sr.source_type
                    FROM sensor_reading AS sr
                    JOIN device AS d ON d.id = sr.device_id
                    WHERE d.zone_id = %s
                      AND d.metric = %s
                      AND sr.observed_at >= %s
                      AND sr.observed_at <= %s
                    ORDER BY sr.observed_at
                    LIMIT %s
                    """,
                    (zone_id, metric, start, end, limit),
                )
                items = cursor.fetchall()
        return {
            "zone_id": zone_id,
            "metric": metric,
            "items": jsonable(items),
            "limit": limit,
            "total": total,
            "truncated": total > len(items),
        }
