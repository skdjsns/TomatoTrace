import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { SensorPoint } from "../api";

interface SensorChartProps {
  data: SensorPoint[];
  metric: string;
}

export function SensorChart({ data, metric }: SensorChartProps) {
  const chartData = data
    .map((item) => ({
      time: new Date(item.observed_at).toLocaleString("zh-CN", {
        timeZone: "Asia/Shanghai",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      }),
      value: item.value,
    }));

  if (!chartData.some(item => item.value !== null)) {
    return <div className="empty-state">当前时间窗没有有效数值，未进行插值。</div>;
  }

  return (
    <div className="chart-wrap" aria-label={`${metric} 时间曲线`}>
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 5" stroke="#d7ddd9" />
          <XAxis dataKey="time" minTickGap={30} tick={{ fontSize: 11 }} />
          <YAxis width={50} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Line
            type="monotone"
            dataKey="value"
            stroke="#1f7a5a"
            strokeWidth={2.2}
            dot={false}
            connectNulls={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
