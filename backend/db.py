from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv


load_dotenv()


def get_connection(
    database_url: str | None = None,
    *,
    autocommit: bool = False,
    row_factory: Any = None,
) -> psycopg.Connection:
    url = database_url or os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg.connect(url, autocommit=autocommit, row_factory=row_factory)


def apply_migrations(connection: psycopg.Connection, migrations_dir: Path) -> None:
    migrations_dir = Path(migrations_dir)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        cursor.execute(
            """
            SELECT to_regclass('public.greenhouse') IS NOT NULL
            """
        )
        core_table_exists = cursor.fetchone()[0]
        if core_table_exists:
            cursor.execute("SELECT COUNT(*) FROM schema_migrations")
            if cursor.fetchone()[0] == 0:
                legacy_baseline = {
                    "001_core.sql",
                    "002_indexes.sql",
                    "003_views.sql",
                }
                for migration in sorted(migrations_dir.glob("*.sql")):
                    if migration.name not in legacy_baseline:
                        continue
                    cursor.execute(
                        "INSERT INTO schema_migrations (version) VALUES (%s) ON CONFLICT DO NOTHING",
                        (migration.name,),
                    )

        cursor.execute("SELECT version FROM schema_migrations")
        applied = {row[0] for row in cursor.fetchall()}

    for migration in sorted(migrations_dir.glob("*.sql")):
        if migration.name in applied:
            continue
        sql = migration.read_text(encoding="utf-8")
        with connection.cursor() as cursor:
            cursor.execute(sql)
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)",
                (migration.name,),
            )
