from __future__ import annotations

from flask import current_app
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.errors import ApiError
from backend.security import require_roles
from backend.serialization import jsonable


class ImportBatchResource(Resource):
    @require_roles("admin")
    def get(self, batch_id: str):
        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM import_batch WHERE id = %s",
                    (batch_id,),
                )
                batch = cursor.fetchone()
        if batch is None:
            raise ApiError(404, "not_found", "The import batch does not exist")
        return jsonable(batch)
