"""Repeat the two real queries on an isolated PostgreSQL temporary table."""
import argparse
import hashlib
import json
import os
import platform
import statistics
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]


def run(url, hardware, rounds=15, warmup=3):
    queries = {n: next((ROOT/'db/queries').glob(n+'_*.sql')).read_text('utf8') for n in ('q01','q02')}
    info = {'host': hardware, 'system':platform.system()+' '+platform.release(), 'rounds':rounds,
            'warmups':warmup, 'results':{}, 'sql':queries}
    with psycopg.connect(url,prepare_threshold=None) as db:
        db.execute("SET LOCAL TIME ZONE 'Asia/Shanghai'")
        db.execute("SET LOCAL statement_timeout='30s'")
        info['postgres'] = db.execute('show server_version').fetchone()[0]
        info['shared_buffers'] = db.execute('show shared_buffers').fetchone()[0]
        db.execute('CREATE TEMP TABLE sensor_reading ON COMMIT DROP AS SELECT * FROM public.sensor_reading')
        db.execute('ANALYZE pg_temp.sensor_reading')
        info['rows'] = db.execute('SELECT count(*) FROM pg_temp.sensor_reading').fetchone()[0]
        if info['rows']!=96768:
            raise ValueError('An unmodified course snapshot is required')
        for stage in ('baseline','indexed'):
            if stage=='indexed':
                db.execute('CREATE UNIQUE INDEX bench_device_time ON pg_temp.sensor_reading (device_id, observed_at)')
                info['index_bytes']=db.execute("SELECT pg_relation_size('pg_temp.bench_device_time')").fetchone()[0]
            info['results'][stage]={}
            for name,sql in queries.items():
                rows=db.execute(sql).fetchall()
                digest=hashlib.sha256(json.dumps(rows,default=str,ensure_ascii=False).encode()).hexdigest()
                if stage=='indexed' and digest!=info['results']['baseline'][name]['row_hash']:
                    raise RuntimeError('Query output changed: '+name)
                plans=[]
                for _ in range(warmup+rounds):
                    plans.append(db.execute('EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) '+sql).fetchone()[0][0])
                plans=plans[warmup:]
                samples=[rec['Execution Time'] for rec in plans]
                median=statistics.median(samples)
                sample=min(plans,key=lambda rec:abs(rec['Execution Time']-median))
                info['results'][stage][name]={'rows':len(rows),'row_hash':digest,'samples_ms':samples,
                   'median_ms':median,'plan':sample['Plan'],'planning_ms':sample['Planning Time']}
                print(name,stage,len(rows),median,min(samples),max(samples))
    return info


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--hardware',default=platform.processor())
    parser.add_argument('--output',type=Path,default=Path('benchmark-local.json'))
    a=parser.parse_args()
    if a.output.exists():parser.error('Use a new output filename')
    result=run(os.environ['DATABASE_URL'],a.hardware)
    with a.output.open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
