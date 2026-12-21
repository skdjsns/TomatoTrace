from __future__ import annotations

from flask import current_app
from flask_restful import Resource

from backend.errors import ApiError
from backend.security import require_roles
from backend.validation import json_body, require_text
from backend.vision_service import analyze_image


class VisionAnalysisResource(Resource):
    @require_roles("observer", "admin", "service")
    def post(self):
        payload = json_body()
        image_id = require_text(payload, "image_id", max_length=100)
        zone_id = require_text(payload, "zone_id", max_length=100)
        try:
            result = analyze_image(
                current_app.config["DATABASE_URL"],
                image_id,
                zone_id,
            )
        except FileNotFoundError as exc:
            raise ApiError(404, "not_found", "The image file is missing") from exc
        except ValueError as exc:
            raise ApiError(404, "not_found", str(exc)) from exc
        except Exception as exc:
            raise ApiError(503, "vision_unavailable", f"Local vision analysis failed: {exc}") from exc
        return result
