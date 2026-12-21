interface MetricValueProps {
  label: string;
  value: number | string | null;
  unit?: string;
  detail?: string;
  tone?: "default" | "warning" | "critical";
}


export function MetricValue({
  label,
  value,
  unit,
  detail,
  tone = "default",
}: MetricValueProps) {
  return (
    <article className={`metric-value metric-value-${tone}`}>
      <span className="metric-value-label">{label}</span>
      <div className="metric-value-number">
        <strong>{value ?? "无数据"}</strong>
        {value !== null && unit && <span>{unit}</span>}
      </div>
      {detail && <small>{detail}</small>}
    </article>
  );
}
