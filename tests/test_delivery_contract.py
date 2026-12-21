from __future__ import annotations

import re
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_QMD = (
    PROJECT_ROOT / "docs" / "report" / "db" / "tomato-trace-report.qmd",
)
DB_REPORT = PACKAGE_QMD[0]


def test_packaged_qmd_assets_resolve() -> None:
    for qmd in PACKAGE_QMD:
        text = qmd.read_text(encoding="utf-8")
        for reference in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text):
            assert (qmd.parent / reference).resolve().exists(), (qmd, reference)


def test_report_distinguishes_public_images_from_local_evidence() -> None:
    text = DB_REPORT.read_text(encoding="utf-8")
    assert "不是本项目温室实拍" in text


def test_report_describes_actual_retrieval_scores() -> None:
    text = DB_REPORT.read_text(encoding="utf-8")
    assert "词项检索分数" in text


def test_source_readme_identifies_release_tag() -> None:
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v1.3.0-bio3514" in readme


def test_source_readme_uses_portable_paths() -> None:
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert r"C:\Users\25249" not in readme
    assert r"E:\study" not in readme
    assert "2026-12-21" in readme
    assert "nomic-embed-text" not in readme


def test_initialize_script_uses_database_url_environment(monkeypatch) -> None:
    from scripts.init_db import default_database_url

    expected = "postgresql://example/test_database"
    monkeypatch.setenv("DATABASE_URL", expected)

    assert default_database_url() == expected


def test_start_and_packaging_scripts_do_not_hardcode_user_paths() -> None:
    for relative in (
        "scripts/start_dev.ps1",
        "scripts/start_prod.ps1",
        "scripts/start_nginx.ps1",
        "scripts/package_releases.ps1",
    ):
        text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
        assert r"C:\Users\25249" not in text, relative
        assert r"E:\study" not in text, relative


def test_package_identity_keeps_source_archive_name_readable() -> None:
    text = (PROJECT_ROOT / "scripts" / "package_releases.ps1").read_text(
        encoding="utf-8"
    )
    assert "extract the source ZIP" in text
    assert "extract `tomato-trace-source.zip`" not in text


def test_runtime_secrets_are_required_from_the_environment() -> None:
    compose = (PROJECT_ROOT / "deployment" / "docker-compose.yml").read_text(
        encoding="utf-8"
    )
    assert "JWT_SECRET:?Set JWT_SECRET" in compose
    for relative in ("scripts/start_dev.ps1", "scripts/start_prod.ps1"):
        text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
        assert "Set JWT_SECRET in the environment" in text
        assert "tomato-trace-local-dev-secret" not in text


def test_production_app_refuses_a_missing_jwt_secret(monkeypatch) -> None:
    from backend.app import create_app

    monkeypatch.setenv("JWT_SECRET", "")
    with pytest.raises(RuntimeError, match="JWT_SECRET is required"):
        create_app(database_url="postgresql://localhost/test", testing=False)


def test_database_release_excludes_ai_only_evaluation_artifacts() -> None:
    db_release = PROJECT_ROOT / "releases" / "db"
    if not db_release.exists():
        db_release = PROJECT_ROOT
    names = {
        str(path.relative_to(db_release)).replace("\\", "/")
        for path in db_release.rglob("*")
        if path.is_file()
    }

    assert "docs/eval/qwen-tool-call.json" not in names
    assert "docs/eval/results-model.csv" not in names
    assert "docs/decisions/2026-11-02-qwen-structured-tool-planning.md" not in names


def test_backup_and_packaging_are_portable() -> None:
    for relative in ("scripts/backup.ps1", "scripts/package_releases.ps1"):
        text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
        assert "rev-parse --git-common-dir" not in text, relative
