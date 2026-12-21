import { X } from "lucide-react";

import type { Evidence } from "../api";
import { StatusBadge } from "./StatusBadge";
import { ToolTrace } from "./ToolTrace";


interface TraceItem {
  tool_name: string;
  status: string;
  duration_ms?: number;
}

interface EvidenceDrawerProps {
  evidence: Evidence;
  toolTrace: TraceItem[];
  onClose: () => void;
}


function factList(items: Array<Record<string, unknown>> | undefined, empty: string) {
  if (!items?.length) return <p className="drawer-empty">{empty}</p>;
  return (
    <ul className="fact-list">
      {items.map((item, index) => (
        <li key={index}>
          {Object.entries(item).map(([key, value]) => (
            <span key={key}>
              <strong>{key}</strong>
              <em>{typeof value === "object" ? JSON.stringify(value) : String(value)}</em>
            </span>
          ))}
        </li>
      ))}
    </ul>
  );
}


export function EvidenceDrawer({
  evidence,
  toolTrace,
  onClose,
}: EvidenceDrawerProps) {
  return (
    <aside className="evidence-drawer" aria-label="证据抽屉">
      <header className="evidence-drawer-header">
        <div>
          <span className="page-context">证据账本 v{evidence.audit_version ?? 1}</span>
          <h2>判断依据</h2>
        </div>
        <button type="button" className="icon-button" onClick={onClose} aria-label="关闭证据抽屉">
          <X size={18} />
        </button>
      </header>
      <section>
        <div className="drawer-section-heading">
          <h3>当前状态</h3>
          <StatusBadge status={evidence.status ?? "insufficient_evidence"} />
        </div>
        <p>{evidence.recommendation ?? "系统尚未生成建议。"}</p>
      </section>
      <section>
        <h3>传感器事实</h3>
        {factList(evidence.sensor_facts, "没有传感器证据")}
      </section>
      <section>
        <h3>视觉观察</h3>
        {factList(evidence.vision_facts, "没有可用视觉证据")}
      </section>
      <section>
        <h3>知识引用</h3>
        {factList(evidence.knowledge_citations, "缺少本地规范引用")}
      </section>
      <section>
        <h3>农事记录</h3>
        {factList(evidence.farm_events, "没有近期农事记录")}
      </section>
      <section>
        <h3>缺失与冲突</h3>
        {(evidence.missing_evidence ?? []).map((item) => (
          <p className="evidence-gap" key={`missing-${item}`}>
            缺少 {item} 证据
          </p>
        ))}
        {(evidence.conflicting_evidence ?? []).map((item) => (
          <p className="evidence-gap" key={`conflict-${item}`}>
            证据冲突：{item}
          </p>
        ))}
        {!evidence.missing_evidence?.length &&
          !evidence.conflicting_evidence?.length && (
            <p className="drawer-empty">未发现显式证据缺口。</p>
          )}
      </section>
      <section>
        <h3>MCP 工具轨迹</h3>
        <ToolTrace items={toolTrace} />
      </section>
    </aside>
  );
}
