from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_list_queries_use_unique_tie_breakers() -> None:
    greenhouse = (
        PROJECT_ROOT / "backend" / "resources" / "greenhouses.py"
    ).read_text(encoding="utf-8")
    events = (
        PROJECT_ROOT / "backend" / "resources" / "events.py"
    ).read_text(encoding="utf-8")
    actions = (
        PROJECT_ROOT / "backend" / "resources" / "actions.py"
    ).read_text(encoding="utf-8")

    assert "ORDER BY g.greenhouse_code, g.id" in greenhouse
    assert "ORDER BY e.occurred_at DESC, e.id" in events
    assert "ORDER BY aq.created_at DESC, aq.id" in actions
