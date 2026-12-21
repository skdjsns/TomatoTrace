"""Metadata-filtered lexical retrieval over local knowledge chunks."""

from __future__ import annotations

import math
import re
from typing import Any

import psycopg


CJK_SEQUENCE = re.compile(r"[\u3400-\u9fff]+")
LATIN_WORD = re.compile(r"[a-zA-Z0-9_]+")


def tokenize_text(text: str) -> list[str]:
    lowered = text.lower()
    tokens = {match.group(0) for match in LATIN_WORD.finditer(lowered)}
    for sequence in CJK_SEQUENCE.findall(lowered):
        tokens.update(sequence)
        tokens.update(sequence[index : index + 2] for index in range(len(sequence) - 1))
    return sorted(token for token in tokens if token)


def _metadata_matches(
    metadata: dict[str, Any],
    *,
    crop_stage: str | None,
    tags: list[str] | None,
) -> bool:
    stages = {str(item) for item in metadata.get("crop_stages", ["all"])}
    if crop_stage and crop_stage not in stages and "all" not in stages:
        return False
    if tags:
        document_tags = {str(item) for item in metadata.get("tags", [])}
        if not document_tags.intersection(tags):
            return False
    return True


def search_local_knowledge(
    connection: psycopg.Connection,
    query: str,
    *,
    crop_stage: str | None = None,
    tags: list[str] | None = None,
    limit: int = 4,
) -> list[dict[str, Any]]:
    query_tokens = set(tokenize_text(query))
    if not query_tokens:
        return []

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                d.id,
                d.title,
                d.source_name,
                d.source_url,
                d.version,
                d.metadata,
                c.id,
                c.section,
                c.content,
                c.search_tokens
            FROM knowledge_document AS d
            JOIN knowledge_chunk AS c ON c.document_id = d.id
            """
        )
        rows = cursor.fetchall()

    scored: list[dict[str, Any]] = []
    for row in rows:
        metadata = row[5]
        if not _metadata_matches(metadata, crop_stage=crop_stage, tags=tags):
            continue
        chunk_tokens = set(row[9].split())
        intersection = len(query_tokens.intersection(chunk_tokens))
        if intersection == 0:
            continue
        coverage = intersection / len(query_tokens)
        tag_bonus = 0.04 if tags and set(tags).intersection(metadata.get("tags", [])) else 0.0
        score = min(1.0, coverage + tag_bonus)
        if score < 0.12:
            continue
        scored.append(
            {
                "chunk_id": str(row[6]),
                "doc_id": row[0],
                "title": row[1],
                "source_name": row[2],
                "source_url": row[3],
                "version": row[4],
                "section": row[7],
                "text": row[8],
                "score": round(score, 4),
            }
        )

    scored.sort(key=lambda item: (-item["score"], math.inf if not item["doc_id"] else 0, item["doc_id"]))
    return scored[: max(1, min(limit, 10))]
