from __future__ import annotations

import os

import psycopg
from flask import Flask, jsonify
from flask_restful import Api

from backend.errors import ApiError
from backend.resources.actions import (
    ActionApprovalResource,
    ActionRequestResource,
    ActionSimulationResource,
)
from backend.resources.assistant import AssistantAskResource
from backend.resources.auth import LoginResource
from backend.resources.events import AgronomicEventResource
from backend.resources.evidence import SessionEvidenceResource
from backend.resources.greenhouses import GreenhouseListResource
from backend.resources.images import ImageContentResource, ImageListResource
from backend.resources.imports import ImportBatchResource, ImportListResource
from backend.resources.knowledge import KnowledgeSearchResource
from backend.resources.sensors import SensorSeriesResource, SensorSummaryResource
from backend.resources.system import ReadinessResource
from backend.resources.vision import VisionAnalysisResource


class TomatoTraceApi(Api):
    def handle_error(self, error):
        if isinstance(error, ApiError):
            return self.make_response(error.to_dict(), error.status_code)
        if isinstance(error, psycopg.errors.UniqueViolation):
            return self.make_response(
                {
                    "code": "conflict",
                    "message": "The request conflicts with an existing record",
                    "details": None,
                },
                409,
            )
        if isinstance(
            error,
            (psycopg.errors.CheckViolation, psycopg.errors.ForeignKeyViolation),
        ):
            return self.make_response(
                {
                    "code": "database_rule_violation",
                    "message": str(error).strip(),
                    "details": None,
                },
                422,
            )
        return super().handle_error(error)


def create_app(
    *,
    database_url: str | None = None,
    testing: bool = False,
) -> Flask:
    jwt_secret = os.getenv("JWT_SECRET")
    if not jwt_secret:
        if not testing:
            raise RuntimeError("JWT_SECRET is required")
        jwt_secret = "test-only-secret"

    app = Flask(__name__)
    app.config.update(
        DATABASE_URL=database_url or os.getenv("DATABASE_URL"),
        JWT_SECRET=jwt_secret,
        JWT_TTL_MINUTES=int(os.getenv("JWT_TTL_MINUTES", "480")),
        TESTING=testing,
    )
    if not app.config["DATABASE_URL"]:
        raise RuntimeError("DATABASE_URL is required")

    api = TomatoTraceApi(app)
    api.add_resource(ImportListResource, "/api/v1/imports")
    api.add_resource(LoginResource, "/api/v1/auth/login")
    api.add_resource(GreenhouseListResource, "/api/v1/greenhouses")
    api.add_resource(
        SensorSummaryResource,
        "/api/v1/zones/<string:zone_id>/sensor-summary",
    )
    api.add_resource(
        SensorSeriesResource,
        "/api/v1/zones/<string:zone_id>/sensor-series",
    )
    api.add_resource(ImageListResource, "/api/v1/images")
    api.add_resource(
        ImageContentResource,
        "/api/v1/images/<string:image_id>/content",
    )
    api.add_resource(
        SessionEvidenceResource,
        "/api/v1/sessions/<string:session_id>/evidence",
    )
    api.add_resource(AgronomicEventResource, "/api/v1/agronomic-events")
    api.add_resource(ActionRequestResource, "/api/v1/action-requests")
    api.add_resource(
        ActionApprovalResource,
        "/api/v1/action-requests/<string:action_id>/approve",
    )
    api.add_resource(
        ActionSimulationResource,
        "/api/v1/action-requests/<string:action_id>/simulate",
    )
    api.add_resource(
        ImportBatchResource,
        "/api/v1/imports/<string:batch_id>",
    )
    api.add_resource(
        KnowledgeSearchResource,
        "/api/v1/knowledge/search",
    )
    api.add_resource(
        VisionAnalysisResource,
        "/api/v1/vision/analyze",
    )
    api.add_resource(
        AssistantAskResource,
        "/api/v1/assistant/ask",
    )
    api.add_resource(ReadinessResource, "/api/v1/system/readiness")

    @app.get("/api/v1/health")
    def health():
        with app.app_context():
            with psycopg.connect(app.config["DATABASE_URL"]) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
        return {"status": "ok", "database": "ok"}

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(psycopg.errors.UniqueViolation)
    def handle_unique_violation(error: psycopg.errors.UniqueViolation):
        return (
            jsonify(
                {
                    "code": "conflict",
                    "message": "The request conflicts with an existing record",
                    "details": None,
                }
            ),
            409,
        )

    @app.errorhandler(psycopg.errors.CheckViolation)
    @app.errorhandler(psycopg.errors.ForeignKeyViolation)
    def handle_database_rule(error):
        return (
            jsonify(
                {
                    "code": "database_rule_violation",
                    "message": str(error).strip(),
                    "details": None,
                }
            ),
            422,
        )

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=8000, debug=False)
