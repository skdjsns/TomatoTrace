"""Read-only acceptance checks for the unmodified BIO3514 snapshot."""
from pathlib import Path
import os, json, psycopg
from decimal import Decimal
ROOT = Path(__file__).resolve().parents[1]

def check(url):
    with psycopg.connect(url) as conn:
        conn.execute('SET TRANSACTION READ ONLY')
        conn.execute("SET LOCAL TIME ZONE 'Asia/Shanghai'")
        counts = {table: conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
                  for table in ('greenhouse','zone','device','camera','sensor_reading','image_record','agronomic_event','knowledge_chunk','vision_run','ai_session','evidence_record','tool_call','action_request','action_execution','schema_migrations')}
        queries = {}
        for f in sorted((ROOT/'db'/'queries').glob('q*.sql')):
            cur = conn.execute(f.read_text('utf8')); rows=cur.fetchall(); k=f.stem[:3]
            queries[k]={'rows':len(rows),'columns':[c.name for c in cur.description]}
            if k=='q01':
                sample=next(r for r in rows if r[0]=='air_humidity')
                assert sample[2:5] == (576,576,Decimal('73.232'))
                queries[k]['humidity']=[str(i) for i in sample]
            if k=='q02':
                assert rows[0][1]==Decimal('80.100')
                queries[k]['first']=[str(i) for i in rows[0]]
            if k=='q08':
                assert any(r[4]==72 and r[8]==Decimal('98.21') for r in rows)
        assert list(counts.values())==[2,4,24,4,96768,40,40,48,0,0,0,0,0,0,8], counts
        assert [x['rows'] for x in queries.values()]==[6,50,50,20,0,8,0,5,0,0]
        return {'counts':counts,'queries':queries}

if __name__=='__main__':
    print(json.dumps(check(os.environ['DATABASE_URL']),indent=2,ensure_ascii=False))
