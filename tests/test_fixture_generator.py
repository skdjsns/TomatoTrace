from pathlib import Path

from scripts.generate_fixture import generate_fixture


def test_fixture_is_frozen_and_complete(tmp_path: Path) -> None:
    manifest = generate_fixture(tmp_path)

    assert manifest["seed"] == 20261102
    assert manifest["counts"] == {
        "greenhouses": 2,
        "zones": 4,
        "sensor_devices": 24,
        "cameras": 4,
        "sensor_readings": 96768,
        "farm_events": 40,
        "correction_events": 8,
    }
    assert (tmp_path / "sensor_readings.csv").exists()
    assert (tmp_path / "fixture_manifest.json").exists()
