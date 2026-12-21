from __future__ import annotations

import csv
from pathlib import Path


DATA_DICTIONARY = (
    Path(__file__).resolve().parents[1] / "docs" / "data-dictionary.csv"
)


def test_data_dictionary_has_semantics_for_every_field() -> None:
    with DATA_DICTIONARY.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))

    required_columns = {
        "business_meaning",
        "requiredness",
        "missing_semantics",
        "unit",
        "source_semantics",
        "identifier_semantics",
        "version_semantics",
    }

    assert len(rows) == 220
    assert required_columns <= set(rows[0])
    assert all(row["business_meaning"].strip() for row in rows)
    assert all(row["requiredness"].strip() for row in rows)


def test_core_semantics_are_specific() -> None:
    with DATA_DICTIONARY.open(encoding="utf-8-sig", newline="") as stream:
        rows = {
            (row["table_name"], row["column_name"]): row
            for row in csv.DictReader(stream)
        }

    assert "设备单位" in rows[("sensor_reading", "value")]["unit"]
    assert "SHA-256" in rows[("image_record", "sha256")]["business_meaning"]
    assert "取代" in rows[("evidence_record", "status")]["business_meaning"]
    assert rows[("action_request", "target")]["business_meaning"] != (
        "设备动作申请与审批记录的target"
    )
    assert rows[("action_request", "target")]["unit"] == "device-dependent"
    assert rows[("action_request", "duration_minutes")]["unit"] == "minutes"
    assert rows[("tool_call", "duration_ms")]["unit"] == "milliseconds"
