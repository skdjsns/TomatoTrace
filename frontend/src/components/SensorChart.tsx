import {CartesianGrid, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis} from 'recharts';
import type {SensorPoint} from '../api';
import {quality,stamp,tones,step} from '../sensorWindow';

export function SensorChart({data,metric}:{data:SensorPoint[];metric:string}) {
  const chart=data.map(p=>({time:Date.parse(p.observed_at), flag:p.quality_flag,
    raw:p.value, valid:p.quality_flag==='valid'?p.value:null,
    outlier:p.quality_flag==='outlier'?p.value:null, conflict:p.quality_flag==='conflict'?p.value:null}));
  if(!chart.length) return <div className="empty-state">所选时间内没有采样记录。</div>;
  const spans: {start:number;end:number;flag:string}[]=[];
  for (const p of chart) {
    if(p.flag==='valid') continue;
    const prev=spans[spans.length-1];
    if(prev && prev.flag===p.flag && prev.end+step===p.time) prev.end=p.time;
    else spans.push({start:p.time,end:p.time,flag:p.flag});
  }
  const unit=data[0].unit;
  if(!chart.some(p=>p.raw!==null))return <div className="empty-state">该时段全部缺测或离线，无数值可绘制。请查看下方原始记录。</div>;
  return <div className="chart-wrap" aria-label={`${metric} 时间曲线`}>
    <ResponsiveContainer width="100%" height={270}>
      <LineChart data={chart} margin={{top:15,right:15,bottom:6,left:0}}>
        <CartesianGrid strokeDasharray="3 5" stroke="#d7ddd9" />
        <XAxis dataKey="time" type="number" scale="time" domain={['dataMin','dataMax']} tickCount={6} minTickGap={28} tick={{fontSize:12}}
          tickFormatter={n=>stamp(new Date(n).toISOString()).slice(5)} />
        <YAxis width={55} tick={{fontSize:12}} domain={['auto','auto']}/>
        {spans.map(s=>s.start===s.end?
          <ReferenceLine key={s.start} x={s.start} stroke={tones[s.flag]} strokeWidth={1.5}/>:
          <ReferenceArea key={s.start} x1={s.start} x2={s.end} fill={tones[s.flag]} fillOpacity={0.16} stroke={tones[s.flag]} strokeOpacity={0.45}/>)}
        <Tooltip filterNull={false} isAnimationActive={false} content={({active,payload})=>{
          const p=payload?.[0]?.payload;
          return active && p?<div className="reading-tip">{stamp(new Date(p.time).toISOString())}<br/><strong style={{color:tones[p.flag]}}>{quality[p.flag]} · {p.raw===null?'无数值':`${p.raw} ${unit}`}</strong></div>:null;
        }}/>
        <Line type="linear" dataKey="valid" stroke={tones.valid} strokeWidth={2} dot={chart.length<45?{r:2}:false} connectNulls={false} isAnimationActive={false}/>
        {['outlier','conflict'].map(key=><Line key={key} type="linear" dataKey={key} stroke={tones[key]} dot={{r:3,fill:tones[key],strokeWidth:0}} connectNulls={false} isAnimationActive={false}/>)}
      </LineChart>
    </ResponsiveContainer>
  </div>;
}
