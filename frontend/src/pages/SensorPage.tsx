import { useZone } from "../zone";
import { useEffect, useState } from "react";

import { apiRequest, type SensorPoint, type SensorSummary } from "../api";
import { MetricValue } from "../components/MetricValue";
import { PageHeader } from "../components/PageHeader";
import { SensorChart } from "../components/SensorChart";


const METRICS = [
  ["air_temperature", "空气温度"],
  ["air_humidity", "空气湿度"],
  ["soil_moisture", "土壤含水率"],
  ["soil_ph", "土壤 pH"],
  ["co2", "CO₂"],
  ["light", "光照"],
] as const;


function metricLabel(metric: string): string {
  return METRICS.find(([value]) => value === metric)?.[1] ?? metric;
}


export function SensorPage() {
  const {zone} = useZone();
  const [metric, setMetric] = useState("air_humidity");
  const [points, setPoints] = useState<SensorPoint[]>([]);
  const [summaries, setSummaries] = useState<SensorSummary[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let current = true;
    const start = '2026-10-31T00:00:00+08:00';
    const end = '2026-11-01T23:55:00+08:00';
    const endpoint = '/zones/' + zone.id;
    const loadDay = (start: string, end: string) => {
      const query = new URLSearchParams({metric, start, end, limit: '500'});
      return apiRequest<{items: SensorPoint[]}>(endpoint + '/sensor-series?' + query);
    };
    setError(''); setLoading(true); setPoints([]); setSummaries([]);
    // A full day contains 288 readings; the API caps each request at 500.
    Promise.all([
      loadDay(start, '2026-10-31T23:55:00+08:00'),
      loadDay('2026-11-01T00:00:00+08:00', end),
      apiRequest<{items: SensorSummary[]}>(endpoint + '/sensor-summary?' + new URLSearchParams({start,end})),
    ]).then(([first, second, summary]) => {
      if (!current) return;
      const byTime = new Map([...first.items, ...second.items].map(s => [s.observed_at, s]));
      setPoints(Array.from(byTime.values()));
      setSummaries(summary.items);
    }).catch((reason: Error) => { if (current) setError(reason.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [metric, zone.id]);

  const summary = summaries.find((item) => item.metric === metric);
  const presentPoints = points.filter((point) => point.quality_flag === "valid" && point.value !== null);
  const current = presentPoints.length
    ? presentPoints[presentPoints.length - 1]
    : null;

  return (
    <div className="page-stack">
      <PageHeader
        context={zone.name}
        title="传感器读数"
        description="图表负责趋势，右侧数值栏负责精确读数。缺测、冲突和离线状态不会被补成 0。"
        actions={
          <select
            aria-label="传感器指标"
            value={metric}
            onChange={(event) => setMetric(event.target.value)}
          >
            {METRICS.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        }
      />
      {error && <div className="form-error">{error}</div>}
      <div className="sensor-workspace">
        <section className="panel sensor-chart-panel">
          <div className="panel-title">
            <div>
              <h2>{metricLabel(metric)}趋势</h2>
              <p className="muted">
                2026-10-31 00:00 至 2026-11-01 23:55 · 5 分钟采样（北京时间）
              </p>
            </div>
            <span className="data-tag">
              {loading ? "读取中" : `${presentPoints.length} 个有效点`}
            </span>
          </div>
          <SensorChart data={points} metric={metric} />
        </section>
        <aside className="sensor-ledger panel" data-testid="sensor-ledger">
          <span className="page-context">精确读数</span>
          <MetricValue
            label="最新有效值"
            value={current?.value ?? null}
            unit={summary?.unit}
            detail={
              current
                ? `观测时间 ${new Date(current.observed_at).toLocaleString("zh-CN", { hour12: false, timeZone: "Asia/Shanghai" })}`
                : "当前时间窗没有有效读数"
            }
          />
          <dl className="sensor-stat-list">
            <div>
              <dt>窗口均值</dt>
              <dd>{summary?.mean ?? "无"}</dd>
            </div>
            <div>
              <dt>最小值</dt>
              <dd>{summary?.min ?? "无"}</dd>
            </div>
            <div>
              <dt>最大值</dt>
              <dd>{summary?.max ?? "无"}</dd>
            </div>
            <div>
              <dt>有效读数</dt>
              <dd>
                {summary?.valid_count ?? 0} / {summary?.total_count ?? 0}
              </dd>
            </div>
          </dl>
          <div className="quality-legend">
            <span><i className="quality-dot valid" />有效</span>
            <span><i className="quality-dot missing" />缺测</span>
            <span><i className="quality-dot conflict" />冲突</span>
            <span><i className="quality-dot offline" />设备离线</span>
          </div>
        </aside>
      </div>
      <section className="panel">
        <div className="panel-title">
          <h2>最近读数</h2>
          <span className="muted">最多显示最近 20 条</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>时间</th>
                <th>数值</th>
                <th>单位</th>
                <th>质量状态</th>
                <th>来源</th>
              </tr>
            </thead>
            <tbody>
              {points
                .slice(-20)
                .reverse()
                .map((point) => (
                  <tr key={point.observed_at}>
                    <td>
                      {new Date(point.observed_at).toLocaleString("zh-CN", {
                        hour12: false, timeZone: "Asia/Shanghai",
                      })}
                    </td>
                    <td className="numeric">{point.value ?? "NULL"}</td>
                    <td>{point.unit}</td>
                    <td>{point.quality_flag}</td>
                    <td>{point.source_type}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
