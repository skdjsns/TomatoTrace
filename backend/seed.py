from __future__ import annotations

import json
from pathlib import Path

import psycopg
from werkzeug.security import generate_password_hash

from backend.rag import tokenize_text


DEFAULT_KNOWLEDGE_ROOT = Path(__file__).resolve().parents[1] / "knowledge" / "documents"


def _read_manifest(knowledge_root: Path) -> list[dict[str, object]]:
    manifest_path = knowledge_root.parent / "sources.csv"
    if not manifest_path.exists():
        return []
    with manifest_path.open(encoding="utf-8-sig", newline="") as stream:
        import csv

        rows = list(csv.DictReader(stream))
    return [
        {
            **row,
            "tags": [item for item in row["tags"].split("|") if item],
            "crop_stages": [item for item in row["crop_stages"].split("|") if item],
        }
        for row in rows
    ]


def seed_knowledge(connection: psycopg.Connection, knowledge_root: Path = DEFAULT_KNOWLEDGE_ROOT) -> None:
    for document in _read_manifest(knowledge_root):
        content = (knowledge_root / str(document["file"])).read_text(encoding="utf-8")
        sections = []
        current_title = str(document["title"])
        current_lines: list[str] = []
        for line in content.splitlines():
            if line.startswith("## "):
                if current_lines:
                    sections.append((current_title, "\n".join(current_lines).strip()))
                current_title = line.removeprefix("## ").strip()
                current_lines = []
            elif not line.startswith("# "):
                current_lines.append(line)
        if current_lines:
            sections.append((current_title, "\n".join(current_lines).strip()))

        metadata = {
            "tags": document["tags"],
            "crop_stages": document["crop_stages"],
        }
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO knowledge_document (
                    id, title, source_name, source_url, license, version,
                    source_type, metadata
                )
                VALUES (%s, %s, %s, %s, %s, %s, 'derived', %s::jsonb)
                ON CONFLICT (id) DO UPDATE
                SET title = EXCLUDED.title,
                    source_name = EXCLUDED.source_name,
                    source_url = EXCLUDED.source_url,
                    license = EXCLUDED.license,
                    version = EXCLUDED.version,
                    source_type = EXCLUDED.source_type,
                    metadata = EXCLUDED.metadata
                """,
                (
                    document["doc_id"],
                    document["title"],
                    document["source_name"],
                    document["source_url"],
                    document["license"],
                    document["version"],
                    json.dumps(metadata, ensure_ascii=False),
                ),
            )
            for index, (section, text) in enumerate(sections):
                cursor.execute(
                    """
                    INSERT INTO knowledge_chunk (
                        document_id, chunk_index, section, content, search_tokens
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (document_id, chunk_index) DO NOTHING
                    """,
                    (
                        document["doc_id"],
                        index,
                        section,
                        text,
                        " ".join(
                            tokenize_text(
                                " ".join(
                                    [
                                        str(document["title"]),
                                        section,
                                        text,
                                        " ".join(document["tags"]),
                                        " ".join(document["crop_stages"]),
                                    ]
                                )
                            )
                        ),
                    ),
                )


def seed_reference_data(
    connection: psycopg.Connection,
    knowledge_root: Path = DEFAULT_KNOWLEDGE_ROOT,
) -> None:
    users = (
        ("admin", "温室管理员", "admin", "admin123"),
        ("observer", "只读观测员", "observer", "observer123"),
        ("fixture", "固定数据导入账户", "service", "fixture-only"),
        ("ai-service", "受限 AI 服务账户", "service", "service-dev-token"),
    )
    with connection.cursor() as cursor:
        for username, display_name, role, password in users:
            cursor.execute(
                """
                INSERT INTO app_user (username, password_hash, display_name, role)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (username) DO NOTHING
                """,
                (username, generate_password_hash(password), display_name, role),
            )

        cursor.execute(
            """
            INSERT INTO vision_model (id, model_name, version, runtime)
            VALUES ('qwen2.5vl-3b', 'Qwen2.5-VL-3B', 'local-q4', 'Ollama')
            ON CONFLICT (id) DO UPDATE
            SET model_name = EXCLUDED.model_name,
                version = EXCLUDED.version,
                runtime = EXCLUDED.runtime
            """
        )
    seed_knowledge(connection, knowledge_root)
