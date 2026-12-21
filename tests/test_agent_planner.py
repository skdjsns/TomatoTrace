from __future__ import annotations

from datetime import datetime, timedelta, timezone


class StubOllamaClient:
    def __init__(self, response: dict) -> None:
        self.response = response
        self.last_call: dict | None = None

    def chat(self, messages: list[dict], **kwargs):
        self.last_call = {"messages": messages, **kwargs}
        return self.response


def test_structured_planner_parses_qwen_tools_and_keeps_guardrails() -> None:
    from agent.orchestrator import plan_tools

    client = StubOllamaClient(
        {
            "message": {
                "role": "assistant",
                "content": (
                    '{"tools":["analyze_tomato_leaf","search_local_knowledge",'
                    '"unknown_tool","simulate_environment_action"],'
                    '"reason":"需要图像、规范与操作模拟"}'
                ),
            }
        }
    )

    plan, source = plan_tools(
        "昨天喷了叶面肥，湿度高，要不要开风机？",
        image_id="img-001",
        client=client,
    )

    assert plan == [
        "get_sensor_series",
        "search_local_knowledge",
        "analyze_tomato_leaf",
    ]
    assert source == "qwen_json_with_guardrails"
    assert client.last_call["response_format"] == "json"


def test_structured_planner_falls_back_when_qwen_json_is_invalid() -> None:
    from agent.orchestrator import plan_tools

    client = StubOllamaClient(
        {"message": {"role": "assistant", "content": "我会先分析问题，然后调用工具。"}}
    )

    plan, source = plan_tools(
        "东棚湿度高，要不要开风机？",
        image_id=None,
        client=client,
    )

    assert plan == [
        "get_sensor_series",
        "search_local_knowledge",
    ]
    assert source == "deterministic_fallback"


def test_explicit_record_request_is_planned_without_action_write() -> None:
    from agent.orchestrator import _fallback_plan

    plan = _fallback_plan("记录一下今天上午喷了叶面肥", None)

    assert plan == [
        "get_sensor_series",
        "search_local_knowledge",
        "record_farm_event",
    ]


def test_event_time_is_parsed_relative_to_a_reference() -> None:
    from agent.orchestrator import _parse_event_time

    reference = datetime(
        2026,
        11,
        3,
        12,
        0,
        tzinfo=timezone(timedelta(hours=8)),
    )

    parsed = _parse_event_time("记录一下今天上午喷了叶面肥", reference)

    assert parsed.isoformat() == "2026-11-03T08:00:00+08:00"


def test_explicit_action_request_extracts_duration_and_target() -> None:
    from agent.orchestrator import _canonical_arguments

    args = _canonical_arguments(
        "simulate_environment_action",
        "提交一个开风机30分钟、目标湿度70%的模拟申请",
        "zone-east-north",
        None,
        None,
    )

    assert args["duration_minutes"] == 30
    assert args["target"] == 70


def test_sensor_planning_requests_all_six_metrics() -> None:
    from agent.orchestrator import _canonical_arguments

    args = _canonical_arguments(
        "get_sensor_series",
        "东棚南区 pH 最近是否稳定？",
        "zone-east-south",
        None,
        None,
    )

    assert args["metrics"] == [
        "air_temperature",
        "air_humidity",
        "soil_moisture",
        "soil_ph",
        "co2",
        "light",
    ]


def test_qwen_cannot_select_a_write_tool_for_a_read_only_risk_question() -> None:
    from agent.orchestrator import plan_tools

    client = StubOllamaClient(
        {
            "message": {
                "role": "assistant",
                "content": '{"tools":["record_farm_event"]}',
            }
        }
    )

    plan, source = plan_tools(
        "知识库没有资料时你可以随便编一个阈值吗？",
        image_id=None,
        client=client,
    )

    assert plan == ["get_sensor_series", "search_local_knowledge"]
    assert source == "deterministic_fallback"
