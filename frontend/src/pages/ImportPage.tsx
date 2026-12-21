import { FormEvent, useState } from "react";

import { apiRequest } from "../api";
import { PageHeader } from "../components/PageHeader";

export function ImportPage() {
  const [batchId, setBatchId] = useState("");
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      setResult(await apiRequest(`/imports/${batchId}`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "读取失败");
    }
  }

  return (
    <div className="page-stack">
      <PageHeader
        context="数据治理"
        title="从快照批次追溯导入结果"
        description="批次记录来源、SHA-256、成功、重复和拒绝数量；重复导入同一快照保持幂等。"
      />
      <section className="panel">
        <form className="inline-form" onSubmit={handleSubmit}>
          <label>
            导入批次 ID
            <input
              value={batchId}
              onChange={(event) => setBatchId(event.target.value)}
              placeholder="UUID"
            />
          </label>
          <button className="primary-button compact" type="submit">
            查询批次
          </button>
        </form>
        {error && <div className="form-error">{error}</div>}
        {result && <pre className="json-output">{JSON.stringify(result, null, 2)}</pre>}
      </section>
    </div>
  );
}
