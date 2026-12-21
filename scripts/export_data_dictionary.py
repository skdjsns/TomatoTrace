from __future__ import annotations

import csv
import os
from pathlib import Path

import psycopg


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SEMANTICS_FILE = PROJECT_ROOT / "docs" / "data-dictionary-semantics.csv"
DATABASE_URL = os.environ["DATABASE_URL"]

TABLE_MEANINGS = {
    "action_execution": "设备模拟执行记录",
    "action_request": "设备动作申请与审批记录",
    "agronomic_event": "结构化农事事件及纠错版本",
    "ai_session": "一次 AI 巡检会话",
    "ai_turn": "AI 会话中的一轮消息",
    "alert": "业务告警",
    "app_user": "应用用户",
    "audit_log": "业务审计日志",
    "camera": "分区相机",
    "device": "分区传感器设备",
    "evidence_link": "证据与具体来源对象的关联",
    "evidence_record": "带审计版本的 AI 证据账本",
    "greenhouse": "温室",
    "image_record": "图像记录与来源元数据",
    "import_batch": "可重复导入批次及其统计",
    "knowledge_chunk": "可检索知识片段",
    "knowledge_document": "本地知识文档",
    "schema_migrations": "数据库模式演进迁移",
    "sensor_reading": "传感器时间序列读数",
    "tool_call": "MCP 工具调用轨迹",
    "v_action_queue": "动作审批队列派生视图",
    "v_latest_vision_run": "每张图像的最新视觉运行派生视图",
    "v_sensor_quality_summary": "传感器质量汇总派生视图",
    "vision_model": "本地视觉模型版本",
    "vision_run": "视觉模型分析运行",
    "zone": "温室分区",
}

COLUMN_MEANINGS = {
    "id": "稳定主键",
    "external_id": "外部来源提供的稳定标识",
    "sha256": "SHA-256 校验和",
    "storage_path": "受控本地存储路径",
    "captured_at": "采集或生成时间",
    "created_at": "记录创建时间",
    "updated_at": "记录更新时间",
    "status": "业务状态",
    "source_type": "数据来源类型",
    "version": "记录版本",
    "audit_version": "证据审计版本",
    "source_version": "外部来源版本",
    "name": "用户可读名称",
    "unit": "物理单位",
    "value": "业务数值",
    "metric": "传感器指标",
    "zone_id": "所属分区",
    "greenhouse_id": "所属温室",
    "device_id": "关联设备",
    "session_id": "关联 AI 会话",
    "image_id": "关联图像",
    "request_id": "关联动作申请",
    "document_id": "关联知识文档",
    "model_id": "关联模型版本",
    "user_id": "关联用户",
    "requested_by": "申请人",
    "approved_by": "批准人",
    "approved_at": "批准时间",
    "completed_at": "完成时间",
    "started_at": "开始时间",
    "executed_at": "执行时间",
    "observed_at": "测量时刻",
    "occurred_at": "农事发生时间",
    "confidence": "置信度",
    "recommendation": "系统建议文本",
    "missing_evidence": "缺失证据列表",
    "conflicting_evidence": "冲突证据列表",
}


def load_semantic_overrides() -> dict[tuple[str, str], dict[str, str]]:
    if not SEMANTICS_FILE.exists():
        return {}
    with SEMANTICS_FILE.open(encoding="utf-8-sig", newline="") as stream:
        return {
            (row["table_name"], row["column_name"]): row
            for row in csv.DictReader(stream)
        }


def semantics_for(
    table_name: str,
    column_name: str,
    is_nullable: str,
    overrides: dict[tuple[str, str], dict[str, str]],
) -> list[str]:
    table_meaning = TABLE_MEANINGS.get(table_name, table_name)
    column_meaning = COLUMN_MEANINGS.get(column_name)
    if not column_meaning and column_name.endswith("_id"):
        column_meaning = f"关联 {column_name.removesuffix('_id')} 标识"
    if not column_meaning:
        column_meaning = column_name.replace("_", " ")
    business_meaning = f"{table_meaning}的{column_meaning}"
    requiredness = "必填" if is_nullable == "NO" else "可空"
    missing = (
        "不允许 NULL"
        if is_nullable == "NO"
        else "NULL 表示该属性未提供或未知；不得用 0 或空字符串代替"
    )
    unit = ""
    source = "由导入批次、固定夹具或应用业务操作写入，详细过程见 audit_log"
    identifier = ""
    version = ""

    if column_name == "id":
        identifier = f"{table_meaning}主键"
    elif column_name == "external_id":
        identifier = "公共数据源中的稳定外部标识"
    elif column_name == "sha256":
        identifier = "内容完整性校验标识"
    elif column_name.endswith("_id"):
        identifier = f"引用 {column_name.removesuffix('_id')} 对象"
    if column_name == "source_type":
        source = "受控来源值：public、mock 或 derived"
    if column_name in {"version", "audit_version", "source_version"}:
        version = f"{column_meaning}；已使用版本不得静默覆盖"

    override = overrides.get((table_name, column_name), {})
    return [
        override.get("business_meaning") or business_meaning,
        requiredness,
        override.get("missing_semantics") or missing,
        override.get("unit") or unit,
        override.get("source_semantics") or source,
        override.get("identifier_semantics") or identifier,
        override.get("version_semantics") or version,
    ]


def main() -> None:
    query = """
        SELECT
            table_name,
            ordinal_position,
            column_name,
            data_type,
            udt_name,
            is_nullable,
            column_default,
            COALESCE(character_maximum_length, numeric_precision, datetime_precision)
                AS precision_or_length
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
    """
    with psycopg.connect(DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
    overrides = load_semantic_overrides()

    output = PROJECT_ROOT / "docs" / "data-dictionary.csv"
    with output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "table_name",
                "ordinal_position",
                "column_name",
                "data_type",
                "udt_name",
                "is_nullable",
                "column_default",
                "precision_or_length",
                "business_meaning",
                "requiredness",
                "missing_semantics",
                "unit",
                "source_semantics",
                "identifier_semantics",
                "version_semantics",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    *row,
                    *semantics_for(
                        table_name=row[0],
                        column_name=row[2],
                        is_nullable=row[5],
                        overrides=overrides,
                    ),
                ]
            )
    print(f"Wrote {output} with {len(rows)} columns")


if __name__ == "__main__":
    main()
