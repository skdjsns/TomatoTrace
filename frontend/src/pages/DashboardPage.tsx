import { ZONES, useZone } from "../zone";
import { ArrowRight, Image as ImageIcon, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  apiRequest,
  type Greenhouse,
  type PagedResponse,
  type SensorSummary,
} from "../api";
import { EmptyState } from "../components/EmptyState";
import { MetricValue } from "../components/MetricValue";
import { PageHeader } from "../components/PageHeader";


function metricLabel(metric: string): string {
  const labels: Record<string, string> = {
    air_temperature: "空气温度",
    air_humidity: "空气湿度",
    soil_moisture: "土壤含水率",
    soil_ph: "土壤 pH",
    co2: "CO₂",
    light: "光照",
  };
  return labels[metric] ?? metric;
}


export function DashboardPage() {
  const [greenhouses, setGreenhouses] = useState<Greenhouse[]>([]);
  const [sensors, setSensors] = useState<SensorSummary[]>([]);
  const {zone, selectZone: setActiveZone} = useZone(); const activeZone = zone.id;
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let current = true;
    setLoading(true);
    setError("");
    setSensors([]);
    Promise.all([
      apiRequest<PagedResponse<Greenhouse>>("/greenhouses?page_size=20"),
      apiRequest<{ items: SensorSummary[] }>(
        `/zones/${activeZone}/sensor-summary`,
      ),
    ])
      .then(([greenhouseData, sensorData]) => {
        if (!current) return;
        setGreenhouses(greenhouseData.items);
        setSensors(sensorData.items);
      })
      .catch((reason: Error) => { if (current) setError(reason.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [activeZone]);

  const activeZoneName =
    ZONES.find((zone) => zone.id === activeZone)?.name ?? activeZone;

  return (
    <div className="page-stack">
      <PageHeader
        context="温室运维总览"
        title="从现场读到证据链"
        description="先确认分区和最新环境状态，再进入图像、AI 巡检或处理队列。全部数据来自固定模拟快照。"
        actions={
          <Link className="primary-button dashboard-action" to="/assistant">
            开始 AI 巡检 <ArrowRight size={16} />
          </Link>
        }
      />
      {error && <div className="form-error">{error}</div>}
      <section className="dashboard-hero">
        <div className="greenhouse-summary">
          <div className="greenhouse-summary-heading">
            <span>共享数据底座</span>
            <strong>{greenhouses.length} 个温室</strong>
          </div>
          <div className="zone-map" aria-label="温室分区">
            {ZONES.map((zone) => (
              <button
                type="button"
                key={zone.id}
                className={`zone-map-cell ${zone.position} ${
                  activeZone === zone.id ? "active" : ""
                }`}
                onClick={() => setActiveZone(zone.id)}
              >
                <span>{zone.name}</span>
                <small>{zone.id}</small>
              </button>
            ))}
          </div>
          <div className="greenhouse-summary-foot">
            <span>固定快照</span>
            <strong>2026-11-01 23:55</strong>
          </div>
        </div>
        <div className="environment-ribbon">
          <div className="environment-ribbon-heading">
            <div>
              <span className="page-context">{activeZoneName}</span>
              <h2>14 天环境均值</h2>
            </div>
            <span className="data-tag">{loading ? "读取中" : "模拟数据"}</span>
          </div>
          {!sensors.length && !loading && (
            <EmptyState
              title="该分区暂无传感器摘要"
              description="检查数据导入批次或选择其他分区。"
            />
          )}
          {sensors.length > 0 && (
            <div className="environment-values">
              {sensors.map((sensor) => (
                <MetricValue
                  key={sensor.metric}
                  label={metricLabel(sensor.metric)}
                  value={sensor.mean}
                  unit={sensor.unit}
                  detail={`有效 ${sensor.valid_count} / ${sensor.total_count}`}
                  tone={
                    sensor.metric === "air_humidity" &&
                    (sensor.mean ?? 0) >= 85
                      ? "warning"
                      : "default"
                  }
                />
              ))}
            </div>
          )}
        </div>
      </section>
      <section className="dashboard-lanes">
        <Link to="/admin/images" className="dashboard-lane">
          <ImageIcon size={20} />
          <div>
            <strong>图像证据</strong>
            <span>查看公共叶片图像和本地视觉观察</span>
          </div>
          <ArrowRight size={17} />
        </Link>
        <Link to="/admin/actions" className="dashboard-lane">
          <ShieldCheck size={20} />
          <div>
            <strong>处理与审批</strong>
            <span>核对模拟动作、批准状态和审计链</span>
          </div>
          <ArrowRight size={17} />
        </Link>
      </section>
    </div>
  );
}

