from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from flask import request

from backend.errors import ApiError


@dataclass(frozen=True)
class PageRequest:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def parse_pagination(default_size: int = 20, max_size: int = 100) -> PageRequest:
    try:
        page = int(request.args.get("page", "1"))
        page_size = int(request.args.get("page_size", str(default_size)))
    except ValueError as exc:
        raise ApiError(422, "validation_error", "page and page_size must be integers") from exc
    if page < 1:
        raise ApiError(422, "validation_error", "page must be at least 1")
    if page_size < 1 or page_size > max_size:
        raise ApiError(
            422,
            "validation_error",
            f"page_size must be between 1 and {max_size}",
        )
    return PageRequest(page=page, page_size=page_size)


def page_response(
    items: list[dict[str, Any]],
    total: int,
    pagination: PageRequest,
) -> dict[str, Any]:
    return {
        "items": items,
        "page": pagination.page,
        "page_size": pagination.page_size,
        "total": total,
        "pages": math.ceil(total / pagination.page_size) if total else 0,
    }
