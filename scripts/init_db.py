from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.db import apply_migrations, get_connection
from backend.image_importer import import_plantdoc
from backend.importer import import_fixture
from backend.seed import seed_reference_data


def default_database_url() -> str:
    url = os.getenv('DATABASE_URL')
    if not url:
        raise RuntimeError('Set DATABASE_URL for an isolated course database')
    return url


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize the TomatoTrace demonstration database")
    parser.add_argument("--database-url", default=None)
    args = parser.parse_args()
    args.database_url = args.database_url or default_database_url()

    with get_connection(args.database_url, autocommit=True) as connection:
        apply_migrations(connection, PROJECT_ROOT / "db" / "migrations")
        seed_reference_data(connection)

    with get_connection(args.database_url) as connection:
        sensor_import = import_fixture(connection, PROJECT_ROOT / "data" / "mock" / "shared_v1")
    with get_connection(args.database_url) as connection:
        image_count = import_plantdoc(connection, PROJECT_ROOT / "data" / "raw" / "plantdoc")

    print(
        f"Database initialized: fixture_duplicate={sensor_import.duplicate}, "
        f"images_inserted={image_count}, batch_id={sensor_import.batch_id}"
    )


if __name__ == "__main__":
    main()
