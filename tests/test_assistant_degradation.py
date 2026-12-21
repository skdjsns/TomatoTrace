from __future__ import annotations


def test_agent_degrades_when_vision_tool_returns_error(monkeypatch) -> None:
    from agent.orchestrator import run_agent

    async def fake_invoke_mcp(*args, **kwargs):
        results = [
            {
                "tool_name": "get_sensor_series",
                "result": {
                    "series": [
                        {
                            "metric": "air_humidity",
                            "unit": "%",
                            "mean": 82.5,
                            "valid_count": 500,
                            "conflict_count": 0,
                        }
                    ]
                },
            },
            {
                "tool_name": "search_local_knowledge",
                "result": {
                    "items": [
                        {
                            "doc_id": "ventilation",
                            "section": "花期通风",
                        }
                    ]
                },
            },
            {
                "tool_name": "analyze_tomato_leaf",
                "result": {"error": "Ollama is offline"},
            },
        ]
        trace = [
            {
                "tool_name": "analyze_tomato_leaf",
                "arguments": {},
                "status": "failed",
                "duration_ms": 5,
            }
        ]
        return results, trace

    monkeypatch.setattr("agent.orchestrator._invoke_mcp", fake_invoke_mcp)

    result = run_agent(
        "看看叶片，同时根据传感器判断是否通风。",
        "zone-east-north",
        "plantdoc-033",
        use_model=False,
    )

    assert result["answer"]
    assert result["evidence"]["vision_facts"] == []
    assert "vision" in result["evidence"]["missing_evidence"]
    assert result["evidence"]["status"] == "insufficient_evidence"
    assert result["degraded_tools"] == [
        {
            "tool_name": "analyze_tomato_leaf",
            "status": "failed",
            "error": "Ollama is offline",
        }
    ]
