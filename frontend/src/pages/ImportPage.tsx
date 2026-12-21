import { useEffect, useState } from 'react';
import { RefreshCw, FileCheck2, Database } from 'lucide-react';
import { apiRequest, type PagedResponse } from '../api';
import { getSession } from '../auth';
import { PageHeader } from '../components/PageHeader';
import { Pagination } from '../components/Pagination';
import { StatusBadge } from '../components/StatusBadge';

interface Batch {
  id: string;
  file_name: string;
  source_type: string;
  status: string;
  input_rows: number;
  inserted_rows: number;
  duplicate_rows: number;
  rejected_rows: number;
  created_at: string;
  completed_at: string | null;
}
interface Report extends Batch {
  counts: Record<string, number>;
  file_sha256: string;
  error_message: string | null;
}
const sourceNames: Record<string, string> = {mock:'模拟', public:'公共', derived:'派生'};
const countNames: Record<string, string> = {greenhouses:'温室',zones:'分区',sensor_devices:'传感器',cameras:'相机',farm_events:'农事记录',correction_events:'其中纠错',sensor_readings:'传感器读数'};
const fmt = new Intl.NumberFormat('zh-CN');
const time = (value: string | null) => value ? new Date(value).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false}) : '—';

export function ImportPage() {
  if (getSession()?.user.role !== 'admin') return <section className="panel"><h2>导入记录</h2><p>仅管理员可以查阅批次、文件校验值和导入明细。</p></section>;
  return <ImportHistory/>;
}

function ImportHistory() {
  const [filters,setFilters]=useState({status:'',source_type:'',q:'',page:1});
  const [revision,refresh]=useState(0);
  const [result,setResult]=useState<PagedResponse<Batch>|null>(null);
  const [id,select]=useState('');
  const [detail,setDetail]=useState<Report|null>(null);
  const [error,setError]=useState('');
  const [detailError,setDetailError]=useState('');
  const filter = (field: string, value: string) => setFilters(f => ({...f, [field]:value, page:1}));
  useEffect(()=>{
    const controller=new AbortController();
    const query=new URLSearchParams({page:String(filters.page),page_size:'10'});
    for (const key of ['q','source_type','status'] as const) if(filters[key].trim()) query.set(key,filters[key].trim());
    setResult(null);setError('');select('');setDetail(null);
    apiRequest<PagedResponse<Batch>>(`/imports?${query}`,{signal:controller.signal})
      .then(data=>{if(!controller.signal.aborted){setResult(data);select(data.items[0]?.id??'')}})
      .catch(err=>{if(!controller.signal.aborted)setError(err.message)});
    return ()=>controller.abort();
  },[filters,revision]);
  useEffect(()=>{
    setDetail(null);setDetailError('');
    if (!id) return;
    const controller=new AbortController();
    apiRequest<Report>(`/imports/${id}`,{signal:controller.signal})
      .then(value=>{if(!controller.signal.aborted)setDetail(value)})
      .catch(err=>{if(!controller.signal.aborted)setDetailError(err.message)});
    return ()=>controller.abort();
  },[id,revision]);

  return <div className="page-stack tt-review">
    <PageHeader title="导入批次" context="数据治理" description="按创建时间倒序排列。选择一条记录，核对本次写入量和来源文件。"
      actions={<button type="button" className="secondary-button" onClick={()=>refresh(v=>v+1)}><RefreshCw size={16}/>刷新记录</button>}/>
    <div className="filter-bar panel">
      <label>清单文件<input type="search" placeholder="按文件名查找" maxLength={128} value={filters.q} onChange={e=>filter('q',e.target.value)}/></label>
      <label>数据来源<select aria-label="数据来源" value={filters.source_type} onChange={e=>filter('source_type',e.target.value)}><option value="">全部来源</option>{Object.entries(sourceNames).map(([k,v])=><option value={k} key={k}>{v}</option>)}</select></label>
      <label>批次状态<select aria-label="批次状态" value={filters.status} onChange={e=>filter('status',e.target.value)}><option value="">全部状态</option><option value="completed">已完成</option><option value="running">运行中</option><option value="failed">失败</option></select></label>
    </div>
    {error?<div role="alert" className="form-error">{error}</div>:!result?<p role="status">正在读取批次…</p>:!result.items.length?<section className="panel"><h2>没有匹配的批次</h2><p>请调整筛选条件，或确认初始数据已导入。</p></section>:
      <section className="panel batch-list"><div className="table-wrap"><table>
        <thead><tr><th>清单文件</th><th>来源</th><th>创建时间（北京时间）</th><th>输入行数</th><th>状态</th><th>明细</th></tr></thead>
        <tbody>{result.items.map(b=><tr key={b.id} className={b.id===id?'selected-row':''}><td data-label="清单">{b.file_name}</td><td data-label="来源">{sourceNames[b.source_type]??b.source_type}</td><td data-label="创建时间">{time(b.created_at)}</td><td data-label="输入行数">{fmt.format(b.input_rows)}</td><td data-label="状态"><StatusBadge status={b.status}/></td><td data-label="明细"><button type="button" aria-pressed={id===b.id} onClick={()=>select(b.id)}>{b.id===id?'已选中':'查看'}</button></td></tr>)}</tbody>
      </table></div><Pagination page={result.page} pageSize={result.page_size} total={result.total} onPageChange={page=>setFilters(f=>({...f,page}))}/></section>}
    {id && (detailError?<div role="alert" className="form-error">{detailError}</div>:detail?.id===id?<BatchDetails batch={detail}/>:<p role="status">正在核对批次…</p>)}
  </div>;
}

function BatchDetails({batch:b}:{batch:Report}) {
  return <section className="panel batch-details">
    <div className="panel-title"><h2><Database size={21}/> 批次明细</h2><span className="muted">完成时间　{time(b.completed_at)}</span></div>
    <dl className="batch-stats">{([['全部输入行',b.input_rows],['新增传感器读数',b.inserted_rows],['重复读数',b.duplicate_rows],['拒绝行',b.rejected_rows]] as const).map(([key,val])=><div key={key}><dt>{key}</dt><dd>{fmt.format(val)}</dd></div>)}</dl>
    <div className="batch-meta"><div><h3>导入对象</h3><dl className="batch-objects">{Object.entries(b.counts).filter(([k])=>k!=='sensor_readings').map(([k,v])=><div key={k}><dt>{countNames[k]??k}</dt><dd>{fmt.format(v)}</dd></div>)}</dl></div>
    <div><h3><FileCheck2 size={17}/> 文件核对</h3><p>批次 ID</p><code>{b.id}</code><p>清单 SHA-256</p><code>{b.file_sha256}</code></div></div>
    {b.error_message && <p className="form-error">{b.error_message}</p>}
    <p className="muted">全部输入含温室、分区、设备、相机、读数和农事记录；纠错记录属于农事记录，不重复计数。</p>
  </section>;
}
