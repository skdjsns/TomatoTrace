from __future__ import annotations

from pathlib import Path

import psycopg


def test_ten_core_queries_execute(db_conn: psycopg.Connection) -> None:
    query_dir = Path(__file__).resolve().parents[1] / "db" / "queries"
    queries = sorted(query_dir.glob("q*.sql"))

    assert len(queries) == 10
    for query in queries:
        with db_conn.cursor() as cursor:
            cursor.execute(query.read_text(encoding="utf-8"))
            rows = cursor.fetchall()
            assert cursor.description and all(c.name for c in cursor.description)
            if query.name.startswith("q01_"):
                assert len(rows)==6
                sensor = next(row for row in rows if row[0]=="air_humidity")
                assert sensor[2:4]==(576,576) and str(sensor[4])=="73.232"
            if query.name.startswith(("q02_","q03_","q04_","q05_","q07_","q09_")):
                assert len(rows) <= (20 if query.name.startswith(("q04_","q05_")) else 50)
