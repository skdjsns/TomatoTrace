import {useEffect, useState} from 'react';
import {useZone,ZONES} from '../zone';
import {apiRequest,type SensorPoint,type SensorSummary} from '../api';
import {MetricValue} from '../components/MetricValue';
import {PageHeader} from '../components/PageHeader';
import {Pagination} from '../components/Pagination';
import {SensorChart} from '../components/SensorChart';
import {first,last,defaultWindow,checkWindow,segments,quality,stamp,tones} from '../sensorWindow';

const METRICS:Record<string,string>={air_temperature:'空气温度',air_humidity:'空气湿度',soil_moisture:'土壤含水率',soil_ph:'土壤 pH',co2:'CO₂',light:'光照'};
const pageSize=20;
export function SensorPage(){
  const {zone,selectZone}=useZone();
  const [metric,setMetric]=useState('air_humidity');
  const [draft,setDraft]=useState(defaultWindow);
  const [range,apply]=useState(defaultWindow);
  const [validation,setValidation]=useState('');
  const [points,setPoints]=useState<SensorPoint[]>([]);
  const [summary,setSummary]=useState<SensorSummary>();
  const [error,setError]=useState('');
  const [loading,setLoading]=useState(true);
  const [abnormal,filter]=useState(false);
  const [page,setPage]=useState(1);
  useEffect(()=>{
    const c=new AbortController();const base=`/zones/${zone.id}`;
    const windows=segments(range);
    const batch=windows.map(w=>apiRequest<{items:SensorPoint[];truncated?:boolean}>(`${base}/sensor-series?`+new URLSearchParams({...w,metric,limit:'500'}),{signal:c.signal}));
    const all=new URLSearchParams({start:windows[0].start,end:windows[windows.length-1].end});
    setLoading(true);setError('');setPoints([]);setSummary(undefined);setPage(1);filter(false);
    Promise.all([Promise.all(batch),apiRequest<{items:SensorSummary[]}>(`${base}/sensor-summary?${all}`,{signal:c.signal})])
      .then(([results,agg])=>{
        if (c.signal.aborted) return;
        if(results.some(r=>r.truncated))throw new Error('该时段采样过密，记录被截断。请缩短范围。');
        const unique=new Map(results.flatMap(r=>r.items).map(p=>[p.observed_at,p]));
        setPoints(Array.from(unique.values()));setSummary(agg.items.find(s=>s.metric===metric));
      }).catch(e=>{if(!c.signal.aborted)setError(e.message)}).finally(()=>{if(!c.signal.aborted)setLoading(false)});
    return ()=>c.abort();
  },[range,zone.id,metric]);
  const valid=points.filter(p=>p.quality_flag==='valid' && p.value!==null);
  const current=valid[valid.length-1];
  const filtered=points.filter(p=>!abnormal||p.quality_flag!=='valid').reverse();
  const rows=filtered.slice((page-1)*pageSize,page*pageSize);
  const counts:Record<string,number>={valid:summary?.valid_count??0,missing:summary?.missing_count??0,device_offline:summary?.offline_count??0,outlier:summary?.outlier_count??0, conflict:summary?.conflict_count??0};
  return <div className="page-stack tt-review">
    <PageHeader context={zone.name} title="传感器读数" description="北京时间，每 5 分钟采样。趋势保留异常标记，统计只采用有效值。" actions={<>
      <select aria-label="监测分区" value={zone.id} onChange={e=>selectZone(e.target.value)}>{ZONES.map(z=><option key={z.id} value={z.id}>{z.name}</option>)}</select>
      <select aria-label="传感器指标" value={metric} onChange={e=>setMetric(e.target.value)}>{Object.entries(METRICS).map(([key,text])=><option key={key} value={key}>{text}</option>)}</select></>}/>
    <form noValidate className="window-form panel" onSubmit={e=>{e.preventDefault();const err=checkWindow(draft);setValidation(err);if(!err)apply({...draft})}}>
      {(['start','end'] as const).map(k=><label key={k}>{k==='start'?'开始时间':'结束时间'}<input type="datetime-local" min={first} max={last} step={300} value={draft[k]} onChange={e=>{setDraft({...draft,[k]:e.target.value});setValidation('')}}/></label>)}
      <button className="primary-button compact" type="submit">应用时间</button>
      <button className="secondary-button" type="button" onClick={()=>{const full={start:first,end:last};setDraft(full);apply(full);setValidation('')}}>全部 14 天</button>
      <button className="secondary-button" type="button" onClick={()=>{setDraft(defaultWindow);apply(defaultWindow);setValidation('')}}>最近两天</button>
    </form>
    {validation && <div role="alert" className="form-error">{validation} 图表保持上次查询结果。</div>}
    {error && <div role="alert" className="form-error">{error}</div>}
    <div className="sensor-workspace">
      <section className="panel sensor-chart-panel">
        <div className="panel-title"><div><h2>{METRICS[metric]}趋势{summary?.unit?`（${summary.unit}）`:''}</h2><p className="muted">{range.start.replace('T',' ')} 至 {range.end.replace('T',' ')}</p></div><span className="data-tag">{loading?'读取中':`${valid.length} 个有效点`}</span></div>
        {loading?<p role="status">正在读取采样窗口…</p>:<SensorChart data={points} metric={metric}/>}
        <div className="quality-legend">{Object.entries(quality).map(([k,v])=><span key={k}><i className="quality-dot" style={{background:tones[k]}}/>{v} {counts[k]}</span>)}</div>
      </section>
      <aside data-testid="sensor-ledger" className="sensor-ledger panel"><span className="page-context">精确读数</span>
        <MetricValue label="最新有效值" value={current?.value??null} unit={summary?.unit} detail={current?`观测时间 ${stamp(current.observed_at)}`:'暂无有效读数'}/>
        <dl className="sensor-stat-list"><div><dt>窗口均值</dt><dd>{summary?.mean??'—'}</dd></div><div><dt>最小值</dt><dd>{summary?.min??'—'}</dd></div><div><dt>最大值</dt><dd>{summary?.max??'—'}</dd></div><div><dt>有效读数</dt><dd>{summary?.valid_count??0} / {summary?.total_count??0}</dd></div></dl>
      </aside>
    </div>
    <section className="panel"><div className="panel-title"><h2>原始读数</h2><label className="invalid-toggle"><input type="checkbox" checked={abnormal} onChange={e=>{filter(e.target.checked);setPage(1)}}/>仅看异常</label></div>
      <div className="table-wrap"><table><thead><tr><th>时间（北京时间）</th><th>数值</th><th>单位</th><th>质量状态</th><th>来源</th></tr></thead>
        <tbody>{rows.map(p=><tr key={p.observed_at}><td>{stamp(p.observed_at)}</td><td>{p.value??'NULL'}</td><td>{p.unit}</td><td style={{color:tones[p.quality_flag],fontWeight:700}}>{quality[p.quality_flag]??p.quality_flag}</td><td>{p.source_type}</td></tr>)}</tbody></table></div>
      {!loading&&!rows.length&&<p>{abnormal?'所选窗口无异常记录。':'当前范围没有记录。'}</p>}
      <Pagination page={page} pageSize={pageSize} total={filtered.length} onPageChange={setPage}/>
    </section>
  </div>;
}
