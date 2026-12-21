from __future__ import annotations

from flask import current_app
from flask_restful import Resource
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash

from backend.db import get_connection
from backend.errors import ApiError
from backend.security import create_access_token
from backend.validation import json_body, require_text


class LoginResource(Resource):
    def post(self):
        payload = json_body()
        username = require_text(payload, "username", max_length=80)
        password = require_text(payload, "password", max_length=200)
        with get_connection(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, username, display_name, password_hash, role
                    FROM app_user
                    WHERE username = %s AND is_active = TRUE
                    """,
                    (username,),
                )
                user = cursor.fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            raise ApiError(401, "invalid_credentials", "Invalid username or password")
        return {
            "access_token": create_access_token(user),
            "token_type": "Bearer",
            "user": {
                "id": str(user["id"]),
                "username": user["username"],
                "display_name": user["display_name"],
                "role": user["role"],
            },
        }
