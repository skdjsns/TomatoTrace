from __future__ import annotations

from pathlib import Path

import yaml


def test_openapi_contains_required_operations() -> None:
    path = Path(__file__).resolve().parents[1] / "docs" / "api" / "openapi.yaml"
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    operations = {
        (method.upper(), route)
        for route, path_item in document["paths"].items()
        for method in path_item
        if method in {"get", "post", "put", "patch", "delete"}
    }

    assert len(operations) == 20
    assert ("GET", "/imports") in operations
    assert ("GET", "/health") in operations
    assert ("POST", "/assistant/ask") in operations
    assert ("POST", "/vision/analyze") in operations
    assert ("GET", "/images/{image_id}/content") in operations
    assert ("GET", "/system/readiness") in operations
    assert document["components"]["securitySchemes"]["bearerAuth"]["scheme"] == "bearer"


def test_every_operation_has_examples_and_required_roles() -> None:
    path = Path(__file__).resolve().parents[1] / "docs" / "api" / "openapi.yaml"
    document = yaml.safe_load(path.read_text(encoding="utf-8"))

    for route, path_item in document["paths"].items():
        for method, operation in path_item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            assert "x-required-roles" in operation, (method, route)
            assert operation.get("x-response-example"), (method, route)
