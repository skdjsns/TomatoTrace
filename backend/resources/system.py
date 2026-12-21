from __future__ import annotations

import os

import requests
from flask import current_app
from flask_restful import Resource

from backend.db import get_connection
from backend.security import require_roles


class ReadinessResource(Resource):
    @require_roles("observer", "admin", "service")
    def get(self):
        database = False
        try:
            with get_connection(current_app.config["DATABASE_URL"]) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    database = cursor.fetchone()[0] == 1
        except Exception:
            database = False

        ollama = False
        model_names: set[str] = set()
        try:
            response = requests.get(
                f"{os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434').rstrip('/')}/api/tags",
                timeout=3,
            )
            response.raise_for_status()
            model_names = {
                str(item.get("name"))
                for item in response.json().get("models", [])
                if item.get("name")
            }
            ollama = True
        except Exception:
            ollama = False

        text_model = os.getenv("LLM_MODEL", "qwen3:4b")
        vision_model = os.getenv("VISION_MODEL", "qwen2.5vl:3b")
        ready = database and ollama and text_model in model_names and vision_model in model_names
        return {
            "status": "ready" if ready else "degraded",
            "database": database,
            "ollama": ollama,
            "text_model": text_model in model_names,
            "vision_model": vision_model in model_names,
            "models": {
                "text": text_model,
                "vision": vision_model,
            },
        }
