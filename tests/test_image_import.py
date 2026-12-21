from __future__ import annotations

import psycopg


def test_plantdoc_images_are_registered_with_provenance(db_conn: psycopg.Connection) -> None:
    with db_conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM image_record")
        image_count = cursor.fetchone()[0]
        cursor.execute(
            """
            SELECT COUNT(DISTINCT original_label)
            FROM image_record
            WHERE source_type = 'public'
            """
        )
        label_count = cursor.fetchone()[0]
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM image_record
            WHERE license = 'CC-BY-4.0' AND length(sha256) = 64
            """
        )
        licensed_count = cursor.fetchone()[0]

    assert image_count == 40
    assert label_count == 8
    assert licensed_count == 40
