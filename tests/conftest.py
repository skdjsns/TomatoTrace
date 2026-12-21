from __future__ import annotations

import os
from pathlib import Path

import psycopg
import pytest


TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://tomato_dev@127.0.0.1:55437/tomato_trace_test",
)
FIXTURE_ROOT = Path(__file__).resolve().parents[1] / "data" / "mock" / "shared_v1"


def _assert_test_database(connection: psycopg.Connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        database_name = cursor.fetchone()[0]
    if not database_name.endswith("_test"):
        raise RuntimeError(f"Refusing destructive test setup against non-test database: {database_name}")


@pytest.fixture(scope="session")
def prepared_database() -> None:
    from backend.db import apply_migrations, get_connection
    from backend.seed import seed_reference_data

    with get_connection(TEST_DATABASE_URL, autocommit=True) as connection:
        _assert_test_database(connection)
        apply_migrations(connection, Path(__file__).resolve().parents[1] / "db" / "migrations")
        seed_reference_data(connection)


@pytest.fixture()
def empty_db_conn(prepared_database: None):
    from backend.db import get_connection

    connection = get_connection(TEST_DATABASE_URL)
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


@pytest.fixture(scope="session")
def fixture_loaded(prepared_database: None) -> None:
    from backend.db import get_connection
    from backend.image_importer import import_plantdoc
    from backend.importer import import_fixture

    with get_connection(TEST_DATABASE_URL) as connection:
        import_fixture(connection, FIXTURE_ROOT)
        import_plantdoc(
            connection,
            Path(__file__).resolve().parents[1] / "data" / "raw" / "plantdoc",
        )


@pytest.fixture()
def db_conn(fixture_loaded: None):
    from backend.db import get_connection

    connection = get_connection(TEST_DATABASE_URL)
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


@pytest.fixture()
def api_client(fixture_loaded: None):
    from backend.app import create_app

    app = create_app(database_url=TEST_DATABASE_URL, testing=True)
    with app.test_client() as client:
        yield client
