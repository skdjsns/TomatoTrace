from __future__ import annotations

import psycopg


def test_knowledge_search_returns_source_metadata(db_conn: psycopg.Connection) -> None:
    from backend.rag import search_local_knowledge

    results = search_local_knowledge(
        db_conn,
        "花期高湿通风",
        crop_stage="flowering",
        tags=["ventilation"],
        limit=4,
    )

    assert results
    assert len(results) <= 4
    assert all(item["doc_id"] and item["section"] for item in results)
    assert all(0 <= item["score"] <= 1 for item in results)


def test_knowledge_search_can_return_no_answer(db_conn: psycopg.Connection) -> None:
    from backend.rag import search_local_knowledge

    results = search_local_knowledge(
        db_conn,
        "完全无关的星际旅行问题",
        crop_stage="flowering",
        tags=["irrigation"],
        limit=4,
    )

    assert results == []


def test_knowledge_summaries_are_marked_as_derived(db_conn: psycopg.Connection) -> None:
    with db_conn.cursor() as cursor:
        cursor.execute("SELECT DISTINCT source_type FROM knowledge_document")
        assert [row[0] for row in cursor.fetchall()] == ["derived"]
