from __future__ import annotations

from pathlib import Path

import psycopg


def test_reimport_does_not_duplicate_fixture(
    empty_db_conn: psycopg.Connection,
) -> None:
    from backend.importer import import_fixture

    fixture_root = Path(__file__).resolve().parents[1] / "data" / "mock" / "shared_v1"
    first = import_fixture(empty_db_conn, fixture_root)
    second = import_fixture(empty_db_conn, fixture_root)

    with empty_db_conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM sensor_reading")
        reading_count = cursor.fetchone()[0]

    assert reading_count == 96768
    assert first.duplicate is True
    assert second.duplicate is True
    assert first.inserted == 0
    assert second.inserted == 0

def test_changed_fixture_is_rejected_before_writes(tmp_path: Path):
    import shutil, pytest
    from backend.importer import import_fixture
    sample = Path(__file__).resolve().parents[1] / 'data' / 'mock' / 'shared_v1'
    copy = shutil.copytree(sample, tmp_path/'sample')
    with (copy/'farm_events.csv').open('ab') as f:
        f.write(b'changed')
    with pytest.raises(ValueError, match='farm_events.csv'):
        import_fixture(None, copy)
