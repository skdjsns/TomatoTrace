import {cleanup, fireEvent, render, screen, waitFor, within} from '@testing-library/react';
import {afterEach, expect, it, vi} from 'vitest';
import {ImportPage} from './ImportPage';
import {SensorPage} from './SensorPage';
import {saveSession, clearSession} from '../auth';

const originalFetch = globalThis.fetch;
afterEach(()=>{cleanup();globalThis.fetch=originalFetch;clearSession()});
const ok=(data:unknown)=>({ok:true,json:async()=>data});
function session(role:'admin'|'observer') {saveSession({token:'fixture',user:{id:'1',role,username:role,display_name:role}})}

it('loads the newest batch and displays its actual sensor counts and checksum',async()=>{
  session('admin');const b={id:'00000000-0000-0000-0000-000000000001',file_name:'fixture_manifest.json',created_at:'2026-11-03T09:45:00+08:00',source_type:'mock',status:'completed',input_rows:96842,inserted_rows:96768,duplicate_rows:0,rejected_rows:0};
  globalThis.fetch=vi.fn(async(input:string)=>ok(input.includes('/imports/')?{...b,counts:{sensor_readings:96768},file_sha256:'a'.repeat(64)}:{items:[b],page:1,page_size:10,pages:1,total:1})) as unknown as typeof fetch;
  render(<ImportPage/>);expect(await screen.findByText('a'.repeat(64))).toBeInTheDocument();expect(screen.getAllByText('96,768').length).toBeGreaterThan(0);
  fireEvent.change(screen.getByLabelText('批次状态'),{target:{value:'failed'}});
  await waitFor(()=>expect(fetch).toHaveBeenCalledWith(expect.stringContaining('status=failed'),expect.anything()));
});

it('explains the admin requirement without requesting private reports',()=>{
  session('observer');globalThis.fetch=vi.fn() as unknown as typeof fetch;render(<ImportPage/>);expect(screen.getByText(/仅管理员/)).toBeInTheDocument();expect(fetch).not.toHaveBeenCalled();
});

it('rejects a reversed interval and loads an arbitrary 14 day window in bounded queries',async()=>{
  session('observer');globalThis.fetch=vi.fn(async()=>ok({items:[]})) as unknown as typeof fetch;render(<SensorPage/>);
  const start=screen.getByLabelText('开始时间');const end=screen.getByLabelText('结束时间');
  fireEvent.change(end,{target:{value:'2026-10-30T23:55'}});fireEvent.click(screen.getByRole('button',{name:'应用时间'}));
  expect(await screen.findByRole('alert')).toHaveTextContent('晚于');
  vi.mocked(fetch).mockClear();fireEvent.change(start,{target:{value:'2026-10-19T00:00'}});fireEvent.change(end,{target:{value:'2026-11-01T23:55'}});fireEvent.click(screen.getByRole('button',{name:'应用时间'}));
  await waitFor(()=>expect(vi.mocked(fetch).mock.calls.filter(([url])=>String(url).includes('sensor-series'))).toHaveLength(14));
});

it('retains an outlier in the ledger without making it the latest valid value',async()=>{
  session('observer');globalThis.fetch=vi.fn(async(input:string)=>ok({items:input.includes('summary')?[{metric:'air_humidity',unit:'%',valid_count:1,total_count:2,mean:63,min:63,max:63}]:[{observed_at:'2026-11-01T08:00:00+08:00',value:63,quality_flag:'valid'},{observed_at:'2026-11-01T08:05:00+08:00',value:99,quality_flag:'outlier'}]})) as unknown as typeof fetch;
  render(<SensorPage/>);await screen.findByText('99');expect(screen.getByTestId('sensor-ledger')).not.toHaveTextContent('99');fireEvent.click(screen.getByRole('checkbox',{name:'仅看异常'}));expect(within(screen.getByRole('table')).getByText('离群')).toBeInTheDocument();
});
