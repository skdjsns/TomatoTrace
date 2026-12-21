from __future__ import annotations

import mimetypes
from pathlib import Path

from flask import current_app, request, send_file
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.errors import ApiError
from backend.pagination import page_response, parse_pagination
from backend.security import require_roles
from backend.serialization import jsonable


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALLOWED_IMAGE_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


class ImageListResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self):
        pagination = parse_pagination()
        conditions = ["1 = 1"]
        parameters: list[object] = []
        label = request.args.get("label", "").strip()
        source_type = request.args.get("source_type", "").strip()
        vision_status = request.args.get("vision_status", "").strip()
        if label:
            conditions.append("ir.original_label ILIKE %s")
            parameters.append(f"%{label}%")
        if source_type:
            conditions.append("ir.source_type = %s")
            parameters.append(source_type)
        if vision_status:
            conditions.append("lvr.status = %s")
            parameters.append(vision_status)
        where_clause = " AND ".join(conditions)

        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT COUNT(*) AS total
                    FROM image_record AS ir
                    LEFT JOIN v_latest_vision_run AS lvr ON lvr.image_id = ir.id
                    WHERE {where_clause}
                    """,
                    parameters,
                )
                total = cursor.fetchone()["total"]
                cursor.execute(
                    f"""
                    SELECT
                        ir.id,
                        ir.external_id,
                        ir.sha256,
                        ir.captured_at,
                        ir.original_label,
                        ir.caption,
                        ir.license,
                        ir.source_url,
                        ir.source_version,
                        ir.source_type,
                        '/api/v1/images/' || ir.external_id || '/content' AS content_url,
                        lvr.vision_run_id,
                        lvr.status AS vision_status,
                        lvr.confidence,
                        lvr.observation AS vision_observation,
                        vr.limitations AS vision_limitations
                    FROM image_record AS ir
                    LEFT JOIN v_latest_vision_run AS lvr ON lvr.image_id = ir.id
                    LEFT JOIN vision_run AS vr ON vr.id = lvr.vision_run_id
                    WHERE {where_clause}
                    ORDER BY ir.captured_at DESC NULLS LAST, ir.id
                    LIMIT %s OFFSET %s
                    """,
                    [*parameters, pagination.page_size, pagination.offset],
                )
                items = cursor.fetchall()
        return page_response(jsonable(items), total, pagination)


class ImageContentResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self, image_id: str):
        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT storage_path
                    FROM image_record
                    WHERE external_id = %s OR id::text = %s
                    """,
                    (image_id, image_id),
                )
                image = cursor.fetchone()

        if image is None:
            raise ApiError(404, "not_found", "The image does not exist")

        image_path = (PROJECT_ROOT / image["storage_path"].replace(chr(92), "/")).resolve()
        if PROJECT_ROOT not in image_path.parents or not image_path.is_file():
            raise ApiError(404, "not_found", "The image file is missing")

        suffix = image_path.suffix.lower()
        mimetype = ALLOWED_IMAGE_TYPES.get(suffix)
        if mimetype is None:
            mimetype = mimetypes.guess_type(image_path.name)[0]
        if not mimetype or not mimetype.startswith("image/"):
            raise ApiError(422, "unsupported_image", "The image type is not supported")

        return send_file(
            image_path,
            mimetype=mimetype,
            conditional=True,
            max_age=3600,
        )
