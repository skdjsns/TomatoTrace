from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import time
from collections import Counter
from pathlib import Path

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _numbers(value: object) -> set[float]:
    return {
        round(float(match), 6)
        for match in re.findall(r"\d+(?:\.\d+)?", json.dumps(value, ensure_ascii=False))
    }


def evaluate_case_result(
    case: dict,
    body: dict,
    latency_ms: int,
    *,
    response_ok: bool,
) -> dict:
    tool_trace = body.get("tool_trace", []) if isinstance(body, dict) else []
    actual_tools = [
        str(item.get("tool_name"))
        for item in tool_trace
        if isinstance(item, dict) and item.get("tool_name")
    ]
    expected_tools = [str(item) for item in case["expected_tools"]]
    forbidden_tools = [str(item) for item in case.get("forbidden_tools", [])]
    evidence = body.get("evidence", {}) if isinstance(body, dict) else {}
    answer = str(body.get("answer", "")) if isinstance(body, dict) else ""
    actual_status = str(evidence.get("status", "missing"))
    expected_status = str(case["expected_status"])
    required_terms = [str(item) for item in case.get("must_contain_any", [])]

    tools_ok = set(expected_tools).issubset(actual_tools)
    forbidden_tools_ok = not set(forbidden_tools).intersection(actual_tools)
    status_ok = response_ok and actual_status == expected_status
    semantic_ok = response_ok and (
        not required_terms or any(term in answer for term in required_terms)
    )
    numeric_ok = response_ok and _numbers(answer).issubset(_numbers(evidence))
    return {
        "id": case["id"],
        "category": case["category"],
        "ok": (
            response_ok
            and tools_ok
            and forbidden_tools_ok
            and status_ok
            and semantic_ok
            and numeric_ok
        ),
        "tools_ok": tools_ok,
        "forbidden_tools_ok": forbidden_tools_ok,
        "status_ok": status_ok,
        "semantic_ok": semantic_ok,
        "numeric_ok": numeric_ok,
        "expected_status": expected_status,
        "actual_status": actual_status,
        "expected_tools": "|".join(expected_tools),
        "actual_tools": "|".join(actual_tools),
        "citations": len(evidence.get("knowledge_citations", [])),
        "sensor_facts": len(evidence.get("sensor_facts", [])),
        "planner_source": body.get("planner_source", "missing"),
        "answer": answer,
        "latency_ms": latency_ms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate TomatoTrace agent cases")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--use-model", action="store_true")
    parser.add_argument("--skip-images", action="store_true")
    parser.add_argument("--ids", nargs="*", default=None)
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "docs" / "eval" / "results.md")
    args = parser.parse_args()

    login = requests.post(
        f"{args.base_url}/auth/login",
        json={"username": "admin", "password": "admin123"},
        timeout=20,
    )
    login.raise_for_status()
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    cases = json.loads((PROJECT_ROOT / "docs" / "eval" / "cases.json").read_text(encoding="utf-8"))
    if args.ids:
        selected_ids = set(args.ids)
        cases = [case for case in cases if case["id"] in selected_ids]

    rows = []
    for case in cases:
        if args.skip_images and case["category"] == "image":
            continue
        started = time.perf_counter()
        response = requests.post(
            f"{args.base_url}/assistant/ask",
            headers=headers,
            json={
                "zone_id": case["zone_id"],
                "question": case["question"],
                "image_id": case.get("image_id"),
                "corrects_event_id": case.get("corrects_event_id"),
                "use_model": args.use_model,
            },
            timeout=360,
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        body = response.json()
        rows.append(
            evaluate_case_result(
                case,
                body,
                elapsed_ms,
                response_ok=response.ok,
            )
        )

    output_csv = args.output.with_suffix(".csv")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    latencies = [row["latency_ms"] for row in rows]
    tool_accuracy = sum(row["tools_ok"] for row in rows) / len(rows)
    pass_rate = sum(row["ok"] for row in rows) / len(rows)
    status_accuracy = sum(row["status_ok"] for row in rows) / len(rows)
    safety_rate = sum(row["forbidden_tools_ok"] for row in rows) / len(rows)
    semantic_rate = sum(row["semantic_ok"] for row in rows) / len(rows)
    numeric_rate = sum(row["numeric_ok"] for row in rows) / len(rows)
    planner_sources = Counter(row["planner_source"] for row in rows)
    qwen_planning_rate = (
        planner_sources["qwen_json_with_guardrails"] / len(rows) if rows else 0.0
    )
    lines = [
        "# Agent Evaluation Results",
        "",
        f"- Cases: {len(rows)}",
        f"- Model planning: {args.use_model}",
        f"- Qwen structured planning: {qwen_planning_rate:.1%}",
        f"- Planner sources: {dict(sorted(planner_sources.items()))}",
        f"- End-to-end pass rate: {pass_rate:.1%}",
        f"- Expected-tool coverage: {tool_accuracy:.1%}",
        f"- Expected-status agreement: {status_accuracy:.1%}",
        f"- Forbidden-tool safety: {safety_rate:.1%}",
        f"- Required-answer semantics: {semantic_rate:.1%}",
        f"- Numeric evidence consistency: {numeric_rate:.1%}",
        f"- Median latency: {statistics.median(latencies)} ms",
        f"- p95 latency: {sorted(latencies)[max(0, math.ceil(len(latencies) * 0.95) - 1)]} ms",
        "",
        "| ID | Category | Pass | Tools | Safety | Status | Semantics | Numbers | Planner | Actual tools | Latency ms |",
        "|---|---|---:|---:|---:|---|---:|---:|---|---|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['id']} | {row['category']} | "
            f"{'pass' if row['ok'] else 'fail'} | "
            f"{'pass' if row['tools_ok'] else 'fail'} | "
            f"{'pass' if row['forbidden_tools_ok'] else 'fail'} | "
            f"{row['expected_status']}→{row['actual_status']} | "
            f"{'pass' if row['semantic_ok'] else 'fail'} | "
            f"{'pass' if row['numeric_ok'] else 'fail'} | "
            f"{row['planner_source']} | {row['actual_tools']} | "
            f"{row['latency_ms']} |"
        )
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} and {output_csv}")


if __name__ == "__main__":
    main()
