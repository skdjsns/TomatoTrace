from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import psycopg


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def import_plantdoc(connection: psycopg.Connection, plantdoc_root: Path) -> int:
    plantdoc_root = Path(plantdoc_root)
    manifest_path = plantdoc_root / "manifest.csv"
    with manifest_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))

    inserted = 0
    with connection.transaction():
        with connection.cursor() as cursor:
            for row in rows:
                image_path = plantdoc_root / row["relative_path"]
                actual_hash = _sha256(image_path)
                if actual_hash != row["sha256"]:
                    raise RuntimeError(f"Checksum mismatch for {image_path}")
                cursor.execute(
                    """
                    INSERT INTO image_record (
                        external_id, sha256, storage_path, captured_at,
                        original_label, caption, license, source_url,
                        source_version, source_type
                    )
                    VALUES (
                        %s, %s, %s, NULL, %s, %s, %s, %s, %s, 'public'
                    )
                    ON CONFLICT (external_id) DO UPDATE
                    SET sha256 = EXCLUDED.sha256,
                        storage_path = EXCLUDED.storage_path,
                        original_label = EXCLUDED.original_label,
                        caption = EXCLUDED.caption,
                        license = EXCLUDED.license,
                        source_url = EXCLUDED.source_url,
                        source_version = EXCLUDED.source_version,
                        source_type = EXCLUDED.source_type
                    RETURNING (xmax = 0) AS was_inserted
                    """,
                    (
                        row["image_id"],
                        actual_hash,
                        (Path("data/raw/plantdoc") / row["relative_path"]).as_posix(),
                        row["category"],
                        f"PlantDoc public test image: {row['category']}",
                        row["license"],
                        row["source_url"],
                        row["tree_version"],
                    ),
                )
                if cursor.fetchone()[0]:
                    inserted += 1
    return inserted
