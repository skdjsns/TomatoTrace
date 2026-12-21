from __future__ import annotations

from flask import current_app, request
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.pagination import page_response, parse_pagination
from backend.security import require_roles
from backend.serialization import jsonable


class GreenhouseListResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self):
        pagination = parse_pagination()
        conditions = ["1 = 1"]
        parameters: list[object] = []
        source_type = request.args.get("source_type", "").strip()
        query = request.args.get("q", "").strip()
        if source_type:
            conditions.append("g.source_type = %s")
            parameters.append(source_type)
        if query:
            conditions.append(
                "(g.name ILIKE %s OR g.greenhouse_code ILIKE %s OR g.location_label ILIKE %s)"
            )
            pattern = f"%{query}%"
            parameters.extend([pattern, pattern, pattern])
        where_clause = " AND ".join(conditions)

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT COUNT(*) AS total
                    FROM greenhouse AS g
                    WHERE {where_clause}
                    """,
                    parameters,
                )
                total = cursor.fetchone()["total"]
                cursor.execute(
                    f"""
                    SELECT
                        g.id,
                        g.greenhouse_code,
                        g.name,
                        g.location_label,
                        g.source_type,
                        COUNT(z.id) AS zone_count
                    FROM greenhouse AS g
                    LEFT JOIN zone AS z ON z.greenhouse_id = g.id
                    WHERE {where_clause}
                    GROUP BY g.id
                    ORDER BY g.greenhouse_code, g.id
                    LIMIT %s OFFSET %s
                    """,
                    [*parameters, pagination.page_size, pagination.offset],
                )
                items = cursor.fetchall()
        return page_response(jsonable(items), total, pagination)
