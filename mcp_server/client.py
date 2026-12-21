from __future__ import annotations

import os
from typing import Any

import requests


class ApiClient:
    def __init__(
        self,
        base_url: str | None = None,
        *,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = (
            base_url or os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api/v1")
        ).rstrip("/")
        self.session = session or requests.Session()
        self._token: str | None = None

    def login(self) -> None:
        response = self.session.post(
            f"{self.base_url}/auth/login",
            json={
                "username": "ai-service",
                "password": os.getenv("AI_SERVICE_PASSWORD", "service-dev-token"),
            },
            timeout=20,
        )
        response.raise_for_status()
        self._token = response.json()["access_token"]

    def request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        if self._token is None:
            self.login()
        headers = dict(kwargs.pop("headers", {}))
        headers["Authorization"] = f"Bearer {self._token}"
        response = self.session.request(
            method,
            f"{self.base_url}{path}",
            headers=headers,
            timeout=60,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()
