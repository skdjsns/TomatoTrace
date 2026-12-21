import { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";

import { apiRequest, type Evidence } from "../api";
import { EvidenceCard } from "../components/EvidenceCard";
import { PageHeader } from "../components/PageHeader";
import { StatusBadge } from "../components/StatusBadge";

const MISSING_LABELS: Record<string, string> = {
  soil_moisture: "缺少土壤含水率证据",
  vision: "缺少图像观察证据",
  knowledge: "缺少本地规范引用",
  farm_event: "缺少近期农事记录",
};

interface EvidencePageProps {
  evidence?: Evidence;
}

export function EvidencePage({ evidence: providedEvidence }: EvidencePageProps = {}) {
  if (providedEvidence) {
    return <EvidenceView evidence={providedEvidence} />;
  }
  return <EvidenceLoader />;
}

function EvidenceLoader() {
  const { sessionId } = useParams();
  const [searchParams] = useSearchParams();
  const requestedSession = sessionId ?? searchParams.get("session");
  const [versions, setVersions] = useState<Evidence[]>([]);
  const [selected, setSelected] = useState(0);
  const evidence = versions[selected];
  const [error, setError] = useState("");

  useEffect(() => {
    if (!requestedSession) return;
    let current = true;
    setError(''); setSelected(0); setVersions([]);
    apiRequest<{ items: Evidence[] }>(`/sessions/${requestedSession}/evidence`)
      .then((response) => { if (current) setVersions(response.items); })
      .catch((err: Error) => { if (current) setError(err.message); });
    return () => { current = false; };
  }, [requestedSession]);

  if (!requestedSession) {
    return <div className="empty-state">请从助手回答进入证据链，或提供会话 ID。</div>;
  }
  if (error) return <div className="form-error">{error}</div>;
  if (!evidence) return <div className="empty-state">正在读取证据账本…</div>;
  return <>
    <nav className="filter-bar panel" aria-label="证据版本">
      <strong>历史版本</strong>
      {versions.map((item, index) => <button key={item.audit_version} type="button"
        className={index === selected ? 'primary-button compact' : 'secondary-button'}
        aria-pressed={index === selected} onClick={() => setSelected(index)}>
        v{item.audit_version} · {item.status === 'superseded' ? '已取代' : index === 0 ? '最新' : '历史'}
      </button>)}
    </nav>
    <EvidenceView evidence={evidence} />
  </>;
}

function EvidenceView({ evidence }: { evidence: Evidence }) {
  return (
    <div className="page-stack">
      <PageHeader
        context={`决策证据 · 版本 v${evidence.audit_version ?? 1}`}
        title="每条建议都能回到原始证据"
        description="传感器、图像、知识、农事记录和缺失证据分别保留，便于核对和解释。"
        actions={
          evidence.status ? <StatusBadge status={evidence.status} /> : undefined
        }
      />
      <section className="panel recommendation-panel">
        <span className="page-context">该版本建议</span>
        <p>{evidence.recommendation ?? "系统尚未生成建议"}</p>
      </section>
      <div className="evidence-grid">
        <EvidenceCard index={1} title="传感器事实">
          {evidence.sensor_facts?.length
            ? evidence.sensor_facts.map((item, index) => (
                <pre key={index}>{JSON.stringify(item, null, 2)}</pre>
              ))
            : "无传感器证据"}
        </EvidenceCard>
        <EvidenceCard index={2} title="图像观察" tone="blue">
          {evidence.vision_facts?.length
            ? evidence.vision_facts.map((item, index) => (
                <pre key={index}>{JSON.stringify(item, null, 2)}</pre>
              ))
            : "无图像证据"}
        </EvidenceCard>
        <EvidenceCard index={3} title="规范依据" tone="amber">
          {evidence.knowledge_citations?.length
            ? evidence.knowledge_citations.map((item, index) => (
                <pre key={index}>{JSON.stringify(item, null, 2)}</pre>
              ))
            : "无本地规范引用"}
        </EvidenceCard>
        <EvidenceCard index={4} title="农事记录">
          {evidence.farm_events?.length
            ? evidence.farm_events.map((item, index) => (
                <pre key={index}>{JSON.stringify(item, null, 2)}</pre>
              ))
            : "无近期农事记录"}
        </EvidenceCard>
        <EvidenceCard index={5} title="缺失与冲突证据" tone="red">
          {(evidence.missing_evidence ?? []).map((item) => (
            <p className="evidence-gap" key={item}>
              {MISSING_LABELS[item] ?? `缺少${item}证据`}
            </p>
          ))}
          {(evidence.conflicting_evidence ?? []).map((item) => (
            <p className="evidence-gap" key={item}>
              证据冲突：{item}
            </p>
          ))}
          {!evidence.missing_evidence?.length && !evidence.conflicting_evidence?.length && (
            <p>未发现显式证据缺口。</p>
          )}
        </EvidenceCard>
      </div>
    </div>
  );
}
