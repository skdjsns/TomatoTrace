from __future__ import annotations

import os

import requests


class OllamaClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")).rstrip("/")
        self.text_model = os.getenv("LLM_MODEL", "qwen3:4b")
        self.vision_model = os.getenv("VISION_MODEL", "qwen2.5vl:3b")

    def chat(
        self,
        messages: list[dict[str, object]],
        tools: list[dict[str, object]] | None = None,
        *,
        response_format: str | None = None,
        max_tokens: int = 350,
    ) -> dict:
        payload: dict[str, object] = {
            "model": self.text_model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0.1,
                "num_ctx": 8192,
                "num_predict": max_tokens,
            },
        }
        if tools:
            payload["tools"] = tools
        if response_format:
            payload["format"] = response_format
        response = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=180)
        response.raise_for_status()
        return response.json()
