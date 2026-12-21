import { useZone } from "../zone";
import { useEffect, useState } from "react";

import { apiRequest, type PagedResponse } from "../api";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";
import { Pagination } from "../components/Pagination";
import { StatusBadge } from "../components/StatusBadge";


interface ActionItem {
  id: string;
  zone_name?: string;
  zone_id?: string;
  device_type: string;
  action: string;
  duration_minutes: number;
  status: string;
  created_at: string;
}


export function ActionPage() {
  const {zone, selectZone} = useZone();
  const [items, setItems] = useState<ActionItem[]>([]);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [zoneId, setZoneId] = useState<string>(zone.id);
  const [status, setStatus] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const pageSize = 20;

  useEffect(() => {
    const query = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (zoneId) query.set("zone_id", zoneId);
    if (status) query.set("status", status);
    setError("");
    apiRequest<PagedResponse<ActionItem>>(`/action-requests?${query.toString()}`)
      .then((response) => {
        setItems(response.items);
        setTotal(response.total);
      })
      .catch((reason: Error) => setError(reason.message));
  }, [page, reloadKey, status, zoneId]);

  function reload() {
    setReloadKey((value) => value + 1);
  }

  async function createProposal() {
    setError("");
    try {
      await apiRequest("/action-requests", {
        method: "POST",
        body: JSON.stringify({
          zone_id: zoneId || zone.id,
          device_type: "fan",
          action: "on",
          target: 80,
          duration_minutes: 20,
        }),
      });
      setStatus(""); setPage(1); reload();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "创建失败");
    }
  }

  async function decide(id: string, decision: "approved" | "rejected") {
    setError("");
    try {
      await apiRequest(`/action-requests/${id}/approve`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      reload();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "审批失败");
    }
  }

  async function simulate(id: string) {
    setError("");
    try {
      await apiRequest(`/action-requests/${id}/simulate`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      reload();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "模拟执行失败");
    }
  }

  return (
    <div className="page-stack">
      <PageHeader
        context="人工闸门"
        title="证据与模拟处理"
        description="语言模型不能直接控制设备。每次动作都要经过申请、审批、模拟执行和审计记录。"
        actions={
          <button className="primary-button compact" type="button" onClick={createProposal}>
            新建测试申请（{zone.name}）
          </button>
        }
      />
      <section className="filter-bar panel" aria-label="动作筛选">
        <label>
          分区
          <select
            value={zoneId}
            onChange={(event) => {
              setPage(1);
              setZoneId(event.target.value);
              if (event.target.value) selectZone(event.target.value);
            }}
          >
            <option value="">全部分区</option>
            <option value="zone-east-north">东棚北区</option>
            <option value="zone-east-south">东棚南区</option>
            <option value="zone-west-north">西棚北区</option>
            <option value="zone-west-south">西棚南区</option>
          </select>
        </label>
        <label>
          状态
          <select
            value={status}
            onChange={(event) => {
              setPage(1);
              setStatus(event.target.value);
            }}
          >
            <option value="">全部状态</option>
            <option value="proposed">待校验</option>
            <option value="validated">已校验</option>
            <option value="approved">已批准</option>
            <option value="rejected">已拒绝</option>
            <option value="simulated">已模拟</option>
          </select>
        </label>
        <span className="filter-note">所有动作仅在本机模拟，不控制真实设备。</span>
      </section>
      {error && <div className="form-error">{error}</div>}
      <section className="panel">
        {!items.length && (
          <EmptyState
            title="当前筛选下没有动作申请"
            description="调整分区或状态，或者创建一条新的模拟申请。"
          />
        )}
        {items.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>分区</th>
                  <th>模拟动作</th>
                  <th>状态</th>
                  <th>创建时间</th>
                  <th>处理</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.zone_name ?? item.zone_id}</td>
                    <td>
                      {item.device_type} / {item.action} / {item.duration_minutes} 分钟
                    </td>
                    <td>
                      <StatusBadge status={item.status} />
                    </td>
                    <td>
                      {new Date(item.created_at).toLocaleString("zh-CN", {
                        hour12: false,
                      })}
                    </td>
                    <td className="action-buttons">
                      {["proposed", "validated"].includes(item.status) && (
                        <>
                          <button onClick={() => decide(item.id, "approved")}>批准</button>
                          <button
                            className="danger-button"
                            onClick={() => decide(item.id, "rejected")}
                          >
                            拒绝
                          </button>
                        </>
                      )}
                      {item.status === "approved" && (
                        <button onClick={() => simulate(item.id)}>模拟执行</button>
                      )}
                      {!["proposed", "validated", "approved"].includes(item.status) && (
                        <span className="muted">已处理</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <Pagination
        page={page}
        pageSize={pageSize}
        total={total}
        onPageChange={setPage}
      />
    </div>
  );
}
