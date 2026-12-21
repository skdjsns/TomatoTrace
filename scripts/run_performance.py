from __future__ import annotations

import os
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_URL = os.environ["DATABASE_URL"]
QUERIES = (
    ("Sensor window aggregation", PROJECT_ROOT / "tests" / "performance" / "explain_q01.sql"),
    (
        "Sensor quality summary view",
        PROJECT_ROOT / "tests" / "performance" / "explain_sensor_quality.sql",
    ),
)


def main() -> None:
    sections = [
        "# PostgreSQL Query Performance Evidence",
        "",
        "- PostgreSQL: 18.6",
        "- Dataset: 96,768 sensor readings",
        "- Command: `EXPLAIN (ANALYZE, BUFFERS)`",
        "",
    ]
    for title, query_path in QUERIES:
        completed = subprocess.run(
            ["psql", DATABASE_URL, "--no-psqlrc", "-f", str(query_path)],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        sections.extend(
            [
                f"## {title}",
                "",
                "```text",
                completed.stdout.strip(),
                "```",
                "",
            ]
        )
    output = Path("local-explain.md")
    with output.open("x", encoding="utf-8") as fp:
        fp.write("\n".join(sections))
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
