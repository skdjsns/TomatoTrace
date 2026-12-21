from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path
from typing import Any

import psycopg
import requests
from PIL import Image
from psycopg.rows import dict_row


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def extract_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Vision model did not return a JSON object")
    return json.loads(cleaned[start : end + 1])


def normalize_result(payload: dict[str, Any]) -> dict[str, Any]:
    observations = payload.get("observation", [])
    if isinstance(observations, str):
        observations = [observations]
    limitations = payload.get("limitations", [])
    if isinstance(limitations, str):
        limitations = [limitations]
    try:
        confidence = min(1.0, max(0.0, float(payload.get("confidence", 0.0))))
    except (TypeError, ValueError):
        confidence = 0.0
    try:
        affected = min(1.0, max(0.0, float(payload.get("affected_ratio_estimate", 0.0))))
    except (TypeError, ValueError):
        affected = 0.0
    return {
        "observation": [str(item) for item in observations],
        "affected_ratio_estimate": affected,
        "confidence": confidence,
        "quality": str(payload.get("quality", "unknown")),
        "limitations": [str(item) for item in limitations],
    }


def analyze_image(database_url: str, image_reference: str, zone_id: str) -> dict[str, Any]:
    with psycopg.connect(database_url, row_factory=dict_row) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, external_id, storage_path, original_label, source_type
                FROM image_record
                WHERE external_id = %s OR id::text = %s
                """,
                (image_reference, image_reference),
            )
            image = cursor.fetchone()
            if image is None:
                raise ValueError("Image not found")

            image_path = (PROJECT_ROOT / image["storage_path"].replace(chr(92), "/")).resolve()
            if PROJECT_ROOT.resolve() not in image_path.parents:
                raise ValueError("Image path escaped the project directory")
            if not image_path.exists():
                raise FileNotFoundError(image_path)

            cursor.execute(
                """
                SELECT id, model_name, version
                FROM vision_model
                WHERE id = 'qwen2.5vl-3b'
                """
            )
            model = cursor.fetchone()
            if model is None:
                raise RuntimeError("Vision model metadata is not seeded")

            cursor.execute(
                """
                INSERT INTO vision_run (
                    image_id, model_id, status, started_at, source_type
                )
                VALUES (%s, %s, 'running', NOW(), 'derived')
                RETURNING id
                """,
                (image["id"], model["id"]),
            )
            run_id = cursor.fetchone()["id"]

        with Image.open(image_path) as source_image:
            source_image.thumbnail((1280, 1280))
            buffer = io.BytesIO()
            source_image.convert("RGB").save(buffer, format="JPEG", quality=90)
        image_base64 = base64.b64encode(buffer.getvalue()).decode("ascii")
        prompt = (
            "只做番茄叶片辅助观察，不进行病害确诊。返回一个 JSON 对象，字段必须是："
            "observation（字符串数组）、affected_ratio_estimate（0到1）、confidence（0到1）、"
            "quality（acceptable/low/unknown）、limitations（字符串数组）。"
            "不要给农药、剂量或确定病因。"
        )
        payload = {
            "model": os.getenv("VISION_MODEL", "qwen2.5vl:3b"),
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                    "images": [image_base64],
                }
            ],
            "stream": False,
            "format": "json",
            "keep_alive": "5m",
            "options": {"temperature": 0.0, "num_ctx": 4096},
        }
        try:
            response = requests.post(
                f"{os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434').rstrip('/')}/api/chat",
                json=payload,
                timeout=300,
            )
            response.raise_for_status()
            message = response.json()["message"]["content"]
            normalized = normalize_result(extract_json_object(message))
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE vision_run
                       SET status = 'succeeded',
                           observation = %s::jsonb,
                           confidence = %s,
                           limitations = %s,
                           completed_at = NOW()
                     WHERE id = %s
                    """,
                    (
                        json.dumps(normalized["observation"], ensure_ascii=False),
                        normalized["confidence"],
                        "; ".join(normalized["limitations"]),
                        run_id,
                    ),
                )
        except Exception as exc:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE vision_run
                       SET status = 'failed',
                           error_message = %s,
                           completed_at = NOW()
                     WHERE id = %s
                    """,
                    (str(exc)[:1000], run_id),
                )
            connection.commit()
            raise

    return {
        "vision_run_id": str(run_id),
        "image_id": str(image["id"]),
        "external_id": image["external_id"],
        "zone_id": zone_id,
        "model_id": model["id"],
        "model_name": model["model_name"],
        **normalized,
    }
