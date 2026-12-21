export const first = '2026-10-19T00:00';
export const last = '2026-11-01T23:55';
export const defaultWindow = {start:'2026-10-31T00:00',end:last};
export type WindowRange = typeof defaultWindow;
export const quality: Record<string,string> = {
  valid:'有效', missing:'缺测', device_offline:'离线', conflict:'冲突', outlier:'离群',
};
export const tones: Record<string,string> = {
  valid:'#286342', missing:'#637892', device_offline:'#744c83', conflict:'#b06700', outlier:'#b93e34',
};
export const step = 300_000;
const parse = (v:string) => Date.parse(`${v}:00+08:00`);
const iso = (ms:number) => new Date(ms + 8*3600_000).toISOString().slice(0,19)+'+08:00';
export const stamp = (v:string) => iso(Date.parse(v)).slice(0,16).replace('T',' ');
export function checkWindow({start,end}:WindowRange) {
  if (![start,end].every(s=>s.length===16 && Number.isFinite(parse(s)))) return '请填写完整的开始和结束时间。';
  if (start>=end) return '结束时间必须晚于开始时间。';
  if (start<first || end>last) return '时间需在 2026-10-19 00:00 至 2026-11-01 23:55 之间。';
  if (parse(start)%step || parse(end)%step) return '采样间隔为 5 分钟，请将分钟设为 5 的倍数。';
  return '';
}
export function segments(range:WindowRange) {
  const message=checkWindow(range);
  if (message) throw new Error(message);
  const lastMs=parse(range.end), parts=[];
  for(let t=parse(range.start);t<=lastMs;) {
    let to=Math.min(t+287*step,lastMs);
    if(lastMs-to===step) to-=step; // Never leave a single-point request (end must follow start).
    parts.push({start:iso(t),end:iso(to)});
    t=to+step;
  }
  return parts;
}
