interface TraceItem {
  tool_name: string;
  status: string;
  duration_ms?: number;
  arguments?: unknown;
}

interface ToolTraceProps {
  items: TraceItem[];
}

export function ToolTrace({ items }: ToolTraceProps) {
  if (!items.length) {
    return <div className="empty-state">尚未发生工具调用。</div>;
  }
  return (
    <ol className="tool-trace">
      {items.map((item, index) => (
        <li key={`${item.tool_name}-${index}`}>
          <code>{item.tool_name}</code>
          <span>{item.status}</span>
          {typeof item.duration_ms === "number" && <small>{item.duration_ms} ms</small>}
        </li>
      ))}
    </ol>
  );
}
