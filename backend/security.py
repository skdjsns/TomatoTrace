from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Callable

import jwt
from flask import current_app, g, request

from backend.errors import ApiError


def create_access_token(user: dict[str, object]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(minutes=int(current_app.config["JWT_TTL_MINUTES"])),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")


def _decode_bearer_token() -> dict[str, object]:
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith("Bearer "):
        raise ApiError(401, "authentication_required", "A bearer token is required")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        claims = jwt.decode(
            token,
            current_app.config["JWT_SECRET"],
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError as exc:
        raise ApiError(401, "token_expired", "The access token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise ApiError(401, "invalid_token", "The access token is invalid") from exc
    return claims


def require_roles(*allowed_roles: str) -> Callable:
    def decorator(function: Callable) -> Callable:
        @wraps(function)
        def wrapped(*args, **kwargs):
            claims = _decode_bearer_token()
            if claims.get("role") not in allowed_roles:
                raise ApiError(403, "forbidden", "The account does not have the required role")
            g.current_claims = claims
            return function(*args, **kwargs)

        return wrapped

    return decorator


def current_claims() -> dict[str, object]:
    claims = getattr(g, "current_claims", None)
    if claims is None:
        raise ApiError(401, "authentication_required", "Authentication is required")
    return claims
