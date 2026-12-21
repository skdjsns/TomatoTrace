from __future__ import annotations

from flask import current_app
from flask_restful import Resource

from backend.db import get_connection
from backend.rag import search_local_knowledge
from backend.security import require_roles
from backend.validation import json_body, optional_text, require_text


class KnowledgeSearchResource(Resource):
    @require_roles("observer", "admin", "service")
    def post(self):
        payload = json_body()
        query = require_text(payload, "query", max_length=1000)
        crop_stage = optional_text(payload, "crop_stage")
        tags = payload.get("tags", [])
        if not isinstance(tags, list) or any(not isinstance(item, str) for item in tags):
            tags = []
        with get_connection(current_app.config["DATABASE_URL"]) as connection:
            items = search_local_knowledge(
                connection,
                query,
                crop_stage=crop_stage,
                tags=tags,
                limit=int(payload.get("limit", 4)),
            )
        return {"items": items}
