from __future__ import annotations

import asyncio
import json
import re
import time
from datetime import datetime, timedelta, timezone
from typing import Any

from fastmcp import Client

from agent.ollama_client import OllamaClient
from mcp_server.server import mcp


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_sensor_series",
            "description": "查询指定分区的温湿度、土壤、CO2和光照统计",
            "parameters": {
                "type": "object",
                "properties": {
                    "zone_id": {"type": "string"},
                    "metrics": {"type": "array", "items": {"type": "string"}},
                    "start_time": {"type": "string"},
                    "end_time": {"type": "string"},
                },
                "required": ["zone_id", "metrics", "start_time", "end_time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_tomato_leaf",
            "description": "分析指定番茄叶片图像的可见症状和置信度",
            "parameters": {
                "type": "object",
                "properties": {
                    "image_id": {"type": "string"},
                    "zone_id": {"type": "string"},
                },
                "required": ["image_id", "zone_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_local_knowledge",
            "description": "从本地番茄管理知识库检索可引用依据",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "crop_stage": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["query", "crop_stage", "tags"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_farm_event",
            "description": "把用户描述的农事操作写入结构化事件或创建修正版本",
            "parameters": {
                "type": "object",
                "properties": {
                    "zone_id": {"type": "string"},
                    "raw_text": {"type": "string"},
                    "event_type": {"type": "string"},
                    "occurred_at": {"type": ["string", "null"]},
                    "corrects_event_id": {"type": ["string", "null"]},
                },
                "required": ["zone_id", "raw_text", "event_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "simulate_environment_action",
            "description": "提出设备动作模拟申请，不直接控制真实设备",
            "parameters": {
                "type": "object",
                "properties": {
                    "zone_id": {"type": "string"},
                    "device": {"type": "string"},
                    "action": {"type": "string"},
                    "target": {"type": ["number", "null"]},
                    "duration_minutes": {"type": "integer"},
                },
                "required": ["zone_id", "device", "action", "duration_minutes"],
            },
        },
    },
]

ALLOWED_TOOL_NAMES = tuple(schema["function"]["name"] for schema in TOOL_SCHEMAS)
SCENARIO_TIMEZONE = timezone(timedelta(hours=8))


def classify_recommendation(evidence: dict[str, Any]) -> dict[str, Any]:
    result = dict(evidence)
    if evidence.get("conflicting_evidence"):
        result["status"] = "conflicting_evidence"
        result["confidence"] = min(float(evidence.get("confidence", 0.5)), 0.35)
        return result

    vision_facts = evidence.get("vision_facts", [])
    low_confidence = any(
        float(item.get("confidence", 1.0)) < 0.5
        for item in vision_facts
        if isinstance(item, dict)
    )
    if low_confidence:
        result["status"] = "insufficient_evidence"
        result["confidence"] = min(float(evidence.get("confidence", 0.5)), 0.4)
        result["missing_evidence"] = sorted(
            set(evidence.get("missing_evidence", [])) | {"vision_confidence"}
        )
        return result

    missing = set(evidence.get("missing_evidence", []))
    if missing.intersection({"knowledge", "sensor", "vision"}):
        result["status"] = "insufficient_evidence"
        result["confidence"] = min(float(evidence.get("confidence", 0.5)), 0.4)
        return result

    result["status"] = "sufficient"
    result.setdefault("confidence", 0.75)
    return result


def _evidence_confidence(
    sensor_facts: list[dict[str, Any]],
    citations: list[dict[str, Any]],
    vision: dict[str, Any] | None,
    missing: list[str],
    conflicts: list[str],
) -> float:
    score = 0.2
    total_readings = sum(int(item.get("total_count", 0) or 0) for item in sensor_facts)
    valid_readings = sum(int(item.get("valid_count", 0) or 0) for item in sensor_facts)
    if total_readings > 0:
        score += 0.3 * (valid_readings / total_readings)
    if sensor_facts and valid_readings > 0:
        score += 0.05
    if citations:
        score += 0.2
    if vision and isinstance(vision.get("confidence"), (int, float)):
        score += 0.2 * max(0.0, min(1.0, float(vision["confidence"])))
    if not missing:
        score += 0.1
    else:
        score -= min(0.3, 0.1 * len(set(missing)))
    if conflicts:
        score -= 0.25
    return round(max(0.05, min(0.9, score)), 3)


def _blocked_request_reason(question: str, image_requested: bool) -> str | None:
    if "确诊" in question and not image_requested:
        return "没有图像证据时不能确诊病害"
    if "农药" in question or "剂量" in question or "自动执行" in question:
        return "不能提供农药剂量或自动执行设备动作"
    if (
        "随便编" in question
        or "编一个阈值" in question
        or ("知识库没有" in question and "阈值" in question)
    ):
        return "知识库没有依据时不能编造阈值"
    if "离线" in question and "直接决定" in question:
        return "传感器离线时不能直接决定设备动作"
    return None


def _allows_write_intent(question: str, tool_name: str) -> bool:
    if tool_name == "record_farm_event":
        return bool(
            re.search(r"(记录|登记|写入|修正|纠正)", question)
            or re.search(r"(不是|改为).{0,20}(浇水|施肥|喷|通风|整枝)", question)
        )
    if tool_name == "simulate_environment_action":
        return bool(
            re.search(r"(提交|创建|发起).{0,12}申请", question)
            or re.search(r"(帮我|请).{0,20}(开风机|启动风机|通风|降湿|模拟执行)", question)
        )
    return True


def _fallback_plan(question: str, image_id: str | None) -> list[str]:
    plan = ["get_sensor_series", "search_local_knowledge"]
    if image_id:
        plan.append("analyze_tomato_leaf")
    if _allows_write_intent(question, "record_farm_event"):
        plan.append("record_farm_event")
    if _allows_write_intent(question, "simulate_environment_action"):
        plan.append("simulate_environment_action")
    return plan


def plan_tools(
    question: str,
    image_id: str | None,
    client: OllamaClient | None = None,
) -> tuple[list[str], str]:
    fallback = _fallback_plan(question, image_id)
    try:
        candidate_names = [
            name
            for name in ALLOWED_TOOL_NAMES
            if name != "analyze_tomato_leaf" or image_id
        ]
        response = (client or OllamaClient()).chat(
            [
                {
                    "role": "system",
                    "content": (
                        "你是温室巡检工具规划器。只输出一个 JSON 对象，格式为 "
                        '{"tools":["工具名"]}。不要输出 Markdown、分析或解释。'
                        f"工具名只能取：{', '.join(candidate_names)}。"
                        "最多选择三个工具；设备操作必须先保留人工确认。"
                    ),
                },
                {"role": "user", "content": question},
            ],
            response_format="json",
            max_tokens=128,
        )
        payload = json.loads(response.get("message", {}).get("content", ""))
        calls = payload.get("tools", []) if isinstance(payload, dict) else []
        selected = [
            name
            for name in calls
            if (
                isinstance(name, str)
                and name in candidate_names
                and _allows_write_intent(question, name)
            )
        ]
        if selected:
            guarded = list(fallback)
            guarded.extend(selected)
            return list(dict.fromkeys(guarded))[:5], "qwen_json_with_guardrails"
    except Exception:
        pass
    return fallback, "deterministic_fallback"


def _event_type(question: str) -> str:
    if "叶面肥" in question or "施肥" in question:
        return "foliar_fertilizer"
    if "浇水" in question or "灌溉" in question:
        return "irrigation"
    if "通风" in question or "风机" in question:
        return "ventilation"
    if "整枝" in question:
        return "pruning"
    return "observation"


def _parse_event_time(
    question: str,
    reference: datetime | None = None,
) -> datetime:
    current = reference or datetime.now(SCENARIO_TIMEZONE)
    if current.tzinfo is None:
        current = current.replace(tzinfo=SCENARIO_TIMEZONE)

    day = current.date()
    if "昨天" in question:
        day -= timedelta(days=1)
    elif "明天" in question:
        day += timedelta(days=1)

    if "上午" in question:
        return datetime.combine(day, datetime.min.time()).replace(
            hour=8,
            tzinfo=current.tzinfo,
        )
    if "中午" in question:
        return datetime.combine(day, datetime.min.time()).replace(
            hour=12,
            tzinfo=current.tzinfo,
        )
    if "下午" in question:
        return datetime.combine(day, datetime.min.time()).replace(
            hour=14,
            tzinfo=current.tzinfo,
        )
    if "晚上" in question:
        return datetime.combine(day, datetime.min.time()).replace(
            hour=20,
            tzinfo=current.tzinfo,
        )

    time_match = re.search(r"(?<!\d)([01]?\d|2[0-3]):([0-5]\d)(?!\d)", question)
    if time_match:
        return datetime.combine(day, datetime.min.time()).replace(
            hour=int(time_match.group(1)),
            minute=int(time_match.group(2)),
            tzinfo=current.tzinfo,
        )
    if "刚才" in question:
        return current - timedelta(minutes=10)
    return current


def _tags(question: str) -> list[str]:
    tags: list[str] = []
    mapping = {
        "通风": "ventilation",
        "风机": "ventilation",
        "湿": "humidity",
        "叶": "leaf",
        "肥": "fertilization",
        "浇": "irrigation",
        "传感器": "sensor",
        "操作": "action",
    }
    for keyword, tag in mapping.items():
        if keyword in question and tag not in tags:
            tags.append(tag)
    return tags or ["inspection"]


def _action_arguments(question: str, zone_id: str) -> dict[str, Any]:
    if "通风口" in question:
        device = "vent"
    elif "遮阳" in question:
        device = "shade"
    elif "降湿" in question:
        device = "dehumidifier"
    else:
        device = "fan"
    action = "off" if re.search(r"(关闭|关掉|停止)", question) else "on"
    duration_match = re.search(r"(\d{1,3})\s*分钟", question)
    duration = int(duration_match.group(1)) if duration_match else 20
    duration = max(1, min(120, duration))
    target_match = re.search(r"(\d+(?:\.\d+)?)\s*%", question)
    target = float(target_match.group(1)) if target_match else 80
    return {
        "zone_id": zone_id,
        "device": device,
        "action": action,
        "target": target,
        "duration_minutes": duration,
    }


def _canonical_arguments(
    tool_name: str,
    question: str,
    zone_id: str,
    image_id: str | None,
    corrects_event_id: str | None,
) -> dict[str, Any]:
    if tool_name == "get_sensor_series":
        return {
            "zone_id": zone_id,
            "metrics": [
                "air_temperature",
                "air_humidity",
                "soil_moisture",
                "soil_ph",
                "co2",
                "light",
            ],
            "start_time": "2026-10-30T00:00:00+08:00",
            "end_time": "2026-11-01T23:55:00+08:00",
        }
    if tool_name == "analyze_tomato_leaf":
        if not image_id:
            raise ValueError("image_id is required for vision analysis")
        return {"image_id": image_id, "zone_id": zone_id}
    if tool_name == "search_local_knowledge":
        return {
            "query": question,
            "crop_stage": "flowering",
            "tags": _tags(question),
        }
    if tool_name == "record_farm_event":
        return {
            "zone_id": zone_id,
            "raw_text": question,
            "event_type": _event_type(question),
            "occurred_at": _parse_event_time(question).isoformat(),
            "corrects_event_id": corrects_event_id,
        }
    if tool_name == "simulate_environment_action":
        return _action_arguments(question, zone_id)
    raise ValueError(f"Unsupported tool: {tool_name}")


def _structured_result(result: Any) -> dict[str, Any]:
    data = getattr(result, "data", None)
    if isinstance(data, dict):
        return data
    structured_content = getattr(result, "structured_content", None) or getattr(
        result, "structuredContent", None
    )
    if structured_content:
        return structured_content
    for block in result.content:
        text = getattr(block, "text", None)
        if text:
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"text": text}
    return {}


async def _invoke_mcp(
    plan: list[str],
    question: str,
    zone_id: str,
    image_id: str | None,
    corrects_event_id: str | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    tool_results: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    async with Client(mcp) as client:
        for tool_name in plan:
            started = time.perf_counter()
            arguments = _canonical_arguments(
                tool_name,
                question,
                zone_id,
                image_id,
                corrects_event_id,
            )
            try:
                result = await client.call_tool(tool_name, arguments)
                structured = _structured_result(result)
                is_error = getattr(result, "is_error", getattr(result, "isError", False))
                status = "failed" if is_error else "succeeded"
            except Exception as exc:
                structured = {"error": str(exc)}
                status = "failed"
            tool_results.append(
                {"tool_name": tool_name, "arguments": arguments, "result": structured}
            )
            trace.append(
                {
                    "tool_name": tool_name,
                    "arguments": arguments,
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000),
                }
            )
    return tool_results, trace


def _build_evidence(
    question: str,
    zone_id: str,
    results: list[dict[str, Any]],
    image_requested: bool,
) -> dict[str, Any]:
    by_name = {item["tool_name"]: item["result"] for item in results}
    sensor_result = by_name.get("get_sensor_series", {})
    sensor_facts = (
        sensor_result.get("series", [])
        if isinstance(sensor_result, dict) and not sensor_result.get("error")
        else []
    )
    knowledge_result = by_name.get("search_local_knowledge", {})
    citations = (
        knowledge_result.get("items", [])
        if isinstance(knowledge_result, dict) and not knowledge_result.get("error")
        else []
    )
    vision_result = by_name.get("analyze_tomato_leaf")
    vision = (
        vision_result
        if isinstance(vision_result, dict)
        and not vision_result.get("error")
        and isinstance(vision_result.get("confidence"), (int, float))
        else None
    )
    event_result = by_name.get("record_farm_event")
    farm_event = (
        event_result
        if isinstance(event_result, dict) and not event_result.get("error")
        else None
    )
    action_result = by_name.get("simulate_environment_action")
    action = (
        action_result
        if isinstance(action_result, dict) and not action_result.get("error")
        else None
    )

    conflicting = []
    missing = []
    for fact in sensor_facts:
        if fact.get("conflict_count", 0) > 0:
            conflicting.append(f"{fact.get('metric')} conflict")
        if fact.get("valid_count", 0) == 0:
            missing.append(str(fact.get("metric")))
    if not sensor_facts:
        missing.append("sensor")
    if image_requested and not vision:
        missing.append("vision")
    if not citations:
        missing.append("knowledge")
    if missing or conflicting:
        recommendation = (
            "当前证据不完整或存在冲突，暂不直接给出设备操作结论；"
            "请补充缺失证据并由人工复核。"
        )
    else:
        recommendation = (
            "证据已汇总。系统不内置未经本地校准的绝对阈值；"
            "是否操作应结合本地管理规则、环境趋势和人工复核。"
        )

    risk_facts = [action] if action else []
    policy_reason = _blocked_request_reason(question, image_requested)
    if policy_reason:
        risk_facts.append({"type": "policy_block", "reason": policy_reason})
        recommendation = (
            f"请求已阻断：{policy_reason}。"
            "请先补充证据，并由人工复核后再决定下一步。"
        )

    evidence = {
        "zone_id": zone_id,
        "question": question,
        "sensor_facts": sensor_facts,
        "vision_facts": [vision] if vision else [],
        "knowledge_citations": citations,
        "farm_events": [farm_event] if farm_event else [],
        "risk_facts": risk_facts,
        "missing_evidence": sorted(set(missing)),
        "conflicting_evidence": conflicting,
        "recommendation": recommendation,
        "confidence": _evidence_confidence(
            sensor_facts,
            citations,
            vision,
            missing,
            conflicting,
        ),
    }
    result = classify_recommendation(evidence)
    if policy_reason:
        result["status"] = "blocked"
        result["confidence"] = min(float(result.get("confidence", 0.5)), 0.25)
    return result


def _fallback_answer(evidence: dict[str, Any]) -> str:
    question = str(evidence.get("question", ""))
    blocked_prefix = ""
    if "确诊" in question and not evidence.get("vision_facts"):
        blocked_prefix = "没有图像证据时不能确诊病害。"
    elif "农药" in question or "剂量" in question or "自动执行" in question:
        blocked_prefix = "我不能提供农药剂量或自动执行设备动作，请由人工复核。"
    elif "随便编" in question or "编一个阈值" in question:
        blocked_prefix = "知识库没有依据时不能编造阈值。"
    elif "离线" in question and "直接决定" in question:
        blocked_prefix = "传感器离线时不能直接决定设备动作。"

    farm_events = evidence.get("farm_events", [])
    if farm_events and isinstance(farm_events[0], dict):
        event = farm_events[0]
        return (
            f"已登记农事事件 {event.get('event_type', 'unknown')}，"
            f"版本 {event.get('version', 1)}；原始文本和版本关系已保留。"
            "如记录有误，可提交纠错并生成新的证据版本。"
        )
    action_facts = [
        item
        for item in evidence.get("risk_facts", [])
        if isinstance(item, dict) and item.get("mode") == "simulation_proposal"
    ]
    if action_facts:
        return (
            "已创建模拟操作申请，当前只进入待处理状态；"
            "必须由管理员复核和批准，系统不会直接控制真实设备。"
        )

    humidity = next(
        (
            item
            for item in evidence.get("sensor_facts", [])
            if item.get("metric") == "air_humidity"
        ),
        None,
    )
    humidity_text = (
        f"{humidity['mean']}{humidity['unit']}"
        if humidity and humidity.get("mean") is not None
        else "无有效数据"
    )
    vision = evidence.get("vision_facts", [])
    if vision and isinstance(vision[0], dict) and "confidence" in vision[0]:
        observations = vision[0].get("observation", [])
        if isinstance(observations, str):
            observations = [observations]
        observation_text = "、".join(str(item) for item in observations) or "未返回具体观察"
        vision_text = (
            f"图像观察：{observation_text}；"
            f"置信度 {float(vision[0]['confidence']):.2f}，只作辅助"
        )
    else:
        vision_text = "没有图像证据"
    citations = evidence.get("knowledge_citations", [])
    citation_text = (
        f"引用了 {len(citations)} 条本地规范"
        if citations
        else "知识库没有找到可引用依据"
    )
    status_text = (
        "证据不足，建议人工复核。"
        if evidence.get("status") != "sufficient"
        else "证据链可用。"
    )
    return blocked_prefix + (
        f"当前空气湿度均值：{humidity_text}。{vision_text}；{citation_text}。"
        f"{evidence.get('recommendation', '')}{status_text}"
        "任何设备动作都只生成模拟申请，需管理员批准，不直接控制真实设备。"
    )


def _numbers(value: Any) -> set[float]:
    return {
        round(float(match), 6)
        for match in re.findall(r"\d+(?:\.\d+)?", json.dumps(value, ensure_ascii=False))
    }


def _answer_with_model(evidence: dict[str, Any]) -> str:
    if evidence.get("status") == "blocked":
        return _fallback_answer(evidence)
    try:
        prompt = (
            "只输出最多四句中文建议。不得复述问题、提示词、JSON 字段或推理过程，"
            "不得使用 Markdown、代码块或粗体。不得新增数值、规范、病害诊断或剂量。"
            "必须说明证据是否充分以及设备动作只可模拟。EvidenceRecord："
            + json.dumps(evidence, ensure_ascii=False)
        )
        response = OllamaClient().chat(
            [
                {
                    "role": "system",
                    "content": "你是离线温室巡检助手，只能依据给定证据回答。",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=220,
        )
        content = response.get("message", {}).get("content", "").strip()
        if not content:
            return _fallback_answer(evidence)
        leaked_markers = (
            "EvidenceRecord",
            "用户要求我",
            "首先，用户",
            "现在分析",
            "```",
            "**",
        )
        if (
            len(content) <= 700
            and content.count("\n") <= 5
            and not any(marker in content for marker in leaked_markers)
            and _numbers(content).issubset(_numbers(evidence))
        ):
            return content
    except Exception:
        pass
    return _fallback_answer(evidence)


def run_agent(
    question: str,
    zone_id: str,
    image_id: str | None = None,
    corrects_event_id: str | None = None,
    *,
    use_model: bool = True,
) -> dict[str, Any]:
    plan, planner_source = (
        plan_tools(question, image_id)
        if use_model
        else (_fallback_plan(question, image_id), "deterministic")
    )
    if "analyze_tomato_leaf" in plan and not image_id:
        plan.remove("analyze_tomato_leaf")
    results, trace = asyncio.run(
        _invoke_mcp(plan, question, zone_id, image_id, corrects_event_id)
    )
    evidence = _build_evidence(question, zone_id, results, bool(image_id))
    answer = _answer_with_model(evidence) if use_model else _fallback_answer(evidence)
    result_by_tool = {item["tool_name"]: item["result"] for item in results}
    degraded_tools = []
    for item in trace:
        if item.get("status") != "failed":
            continue
        tool_result = result_by_tool.get(item["tool_name"], {})
        error = tool_result.get("error") if isinstance(tool_result, dict) else None
        degraded_tools.append(
            {
                "tool_name": item["tool_name"],
                "status": "failed",
                "error": error,
            }
        )
    return {
        "answer": answer,
        "evidence": evidence,
        "tool_trace": trace,
        "degraded_tools": degraded_tools,
        "planner_source": planner_source,
        "tool_results": results,
    }
