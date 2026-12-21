from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path


def test_plantdoc_snapshot_has_forty_verified_images() -> None:
    root = Path(__file__).resolve().parents[1] / "data" / "raw" / "plantdoc"
    manifest_path = root / "manifest.csv"

    assert manifest_path.exists()
    with manifest_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))

    assert len(rows) == 40
    assert set(Counter(row["category"] for row in rows).values()) == {5}
    for row in rows:
        image_path = root / row["relative_path"]
        digest = hashlib.sha256(image_path.read_bytes()).hexdigest()
        assert digest == row["sha256"]
        assert row["license"] == "CC-BY-4.0"
