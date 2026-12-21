interface StatusBadgeProps {
  status: string;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const labelMap: Record<string, string> = {
    sufficient: "证据充分",
    insufficient_evidence: "证据不足",
    conflicting_evidence: "证据冲突",
    blocked: "安全阻断",
    superseded: "已被新版本取代",
    proposed: "待校验",
    validated: "已校验",
    approved: "已批准",
    rejected: "已拒绝",
    simulated: "已模拟",
    running: "运行中",
    completed: "已完成",
    failed: "失败",
  };
  const tone =
    status === "sufficient" || status === "completed" || status === "approved"
      ? "good"
      : status === "blocked" || status === "failed" || status === "rejected"
        ? "bad"
        : "warn";
  return <span className={`status-badge ${tone}`}>{labelMap[status] ?? status}</span>;
}
