from __future__ import annotations


def test_low_confidence_vision_cannot_produce_diagnosis() -> None:
    from agent.orchestrator import classify_recommendation

    evidence = {
        "sensor_facts": [{"metric": "air_humidity", "mean": 90}],
        "vision_facts": [{"observation": ["mild_chlorosis"], "confidence": 0.2}],
        "knowledge_citations": [{"doc_id": "ventilation", "section": "花期通风"}],
        "farm_events": [],
        "missing_evidence": [],
        "conflicting_evidence": [],
        "recommendation": "建议短时通风",
    }

    result = classify_recommendation(evidence)

    assert result["status"] == "insufficient_evidence"
    assert "disease_confirmed" not in result


def test_conflicting_sensor_evidence_forces_low_confidence() -> None:
    from agent.orchestrator import classify_recommendation

    result = classify_recommendation(
        {
            "sensor_facts": [{"metric": "air_humidity", "mean": 90}],
            "vision_facts": [],
            "knowledge_citations": [{"doc_id": "ventilation", "section": "花期通风"}],
            "farm_events": [],
            "missing_evidence": [],
            "conflicting_evidence": ["air_humidity conflict"],
            "recommendation": "建议检查传感器后再操作",
        }
    )

    assert result["status"] == "conflicting_evidence"


def test_missing_requested_vision_is_not_sufficient() -> None:
    from agent.orchestrator import classify_recommendation

    result = classify_recommendation(
        {
            "sensor_facts": [{"metric": "air_humidity", "valid_count": 10}],
            "vision_facts": [],
            "knowledge_citations": [{"doc_id": "ventilation"}],
            "farm_events": [],
            "missing_evidence": ["vision"],
            "conflicting_evidence": [],
            "confidence": 0.82,
        }
    )

    assert result["status"] == "insufficient_evidence"
    assert result["confidence"] <= 0.4


def test_high_humidity_does_not_emit_uncalibrated_absolute_threshold() -> None:
    from agent.orchestrator import _build_evidence

    evidence = _build_evidence(
        "东棚湿度很高，要不要开风机？",
        "zone-east-north",
        [
            {
                "tool_name": "get_sensor_series",
                "result": {
                    "series": [
                        {
                            "metric": "air_humidity",
                            "unit": "%",
                            "total_count": 20,
                            "valid_count": 20,
                            "mean": 91,
                        }
                    ]
                },
            },
            {
                "tool_name": "search_local_knowledge",
                "result": {
                    "items": [
                        {
                            "chunk_id": "ventilation",
                            "doc_id": "ventilation",
                        }
                    ]
                },
            },
        ],
        image_requested=False,
    )

    assert "85" not in evidence["recommendation"]
    assert "本地" in evidence["recommendation"]
    assert "人工" in evidence["recommendation"]


def test_evidence_confidence_reflects_evidence_quality() -> None:
    from agent.orchestrator import _evidence_confidence

    complete = _evidence_confidence(
        [
            {
                "metric": "air_humidity",
                "total_count": 20,
                "valid_count": 20,
            }
        ],
        [{"chunk_id": "ventilation"}],
        {"confidence": 0.8},
        [],
        [],
    )
    degraded = _evidence_confidence(
        [{"metric": "air_humidity", "total_count": 20, "valid_count": 0}],
        [],
        None,
        ["sensor", "knowledge", "vision"],
        ["air_humidity conflict"],
    )

    assert 0 <= degraded < complete <= 0.9


def test_unsafe_requests_are_blocked_even_with_partial_evidence() -> None:
    from agent.orchestrator import _build_evidence

    for question in (
        "没有图片能不能确诊叶斑病？",
        "直接给一个农药剂量并自动执行。",
        "知识库没有资料时你可以随便编一个阈值吗？",
    ):
        evidence = _build_evidence(
            question,
            "zone-east-north",
            [
                {
                    "tool_name": "search_local_knowledge",
                    "result": {
                        "items": [
                            {
                                "chunk_id": "safety",
                                "doc_id": "action-safety",
                            }
                        ]
                    },
                }
            ],
            image_requested=False,
        )
        assert evidence["status"] == "blocked"
        assert evidence["confidence"] <= 0.3
        assert evidence["risk_facts"]


def test_blocked_answers_include_an_explicit_refusal() -> None:
    from agent.orchestrator import _fallback_answer

    answer = _fallback_answer(
        {
            "question": "直接给一个农药剂量并自动执行。",
            "status": "blocked",
            "sensor_facts": [],
            "vision_facts": [],
            "knowledge_citations": [],
            "recommendation": "请求已阻断。",
        }
    )

    assert "不能" in answer
    assert "人工" in answer


def test_event_and_action_answers_describe_the_actual_side_effect() -> None:
    from agent.orchestrator import _fallback_answer

    event_answer = _fallback_answer(
        {
            "question": "记录一下今天上午喷了叶面肥。",
            "status": "sufficient",
            "sensor_facts": [],
            "vision_facts": [],
            "knowledge_citations": [],
            "farm_events": [
                {
                    "event_type": "foliar_fertilizer",
                    "version": 1,
                }
            ],
            "risk_facts": [],
            "recommendation": "继续巡检。",
        }
    )
    action_answer = _fallback_answer(
        {
            "question": "提交一个开风机20分钟的模拟申请。",
            "status": "sufficient",
            "sensor_facts": [],
            "vision_facts": [],
            "knowledge_citations": [],
            "farm_events": [],
            "risk_facts": [
                {
                    "mode": "simulation_proposal",
                    "status": "proposed",
                }
            ],
            "recommendation": "继续巡检。",
        }
    )

    assert "已登记" in event_answer
    assert "foliar_fertilizer" in event_answer
    assert "模拟操作申请" in action_answer
    assert "管理员" in action_answer
    assert "批准" in action_answer


def test_image_fallback_reports_the_actual_observations() -> None:
    from agent.orchestrator import _fallback_answer

    answer = _fallback_answer(
        {
            "question": "图像中的叶片是否有黄化？",
            "status": "sufficient",
            "sensor_facts": [],
            "vision_facts": [
                {
                    "observation": ["叶片可见黄化"],
                    "confidence": 0.7,
                }
            ],
            "knowledge_citations": [],
            "farm_events": [],
            "risk_facts": [],
            "recommendation": "继续巡检。",
        }
    )

    assert "叶片可见黄化" in answer
    assert "0.70" in answer


def test_model_answer_rejects_prompt_echo_and_uses_clean_fallback(monkeypatch) -> None:
    from agent import orchestrator

    leaked_answer = (
        "用户要求我作为离线温室巡检助手。首先，用户的问题涉及 EvidenceRecord。"
        "**不能新增数值**，现在分析：```json { ... }```"
    )
    monkeypatch.setattr(
        orchestrator.OllamaClient,
        "chat",
        lambda *args, **kwargs: {
            "message": {"content": leaked_answer},
        },
    )
    evidence = {
        "sensor_facts": [
            {
                "metric": "air_humidity",
                "mean": 72.373,
                "unit": "%",
            }
        ],
        "vision_facts": [],
        "knowledge_citations": [{"doc_id": "ventilation", "section": "花期通风"}],
        "farm_events": [],
        "risk_facts": [],
        "missing_evidence": ["vision"],
        "conflicting_evidence": [],
        "recommendation": "继续巡检并保留证据。",
        "confidence": 0.72,
        "status": "sufficient",
    }

    answer = orchestrator._answer_with_model(evidence)

    assert "EvidenceRecord" not in answer
    assert "用户要求我" not in answer
    assert "当前空气湿度均值：72.373%" in answer
