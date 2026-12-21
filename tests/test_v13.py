from pathlib import Path
import json


def role(client, user):
    session = client.post('/api/v1/auth/login', json={'username': user,'password':user+'123'})
    return {'Authorization':'Bearer '+session.get_json()['access_token']}


def test_admin_browses_batches_without_uuid(api_client):
    headers=role(api_client,'admin')
    res=api_client.get('/api/v1/imports?status=completed&source_type=mock&q=shared_v1&page_size=1',headers=headers)
    assert res.status_code==200
    result=res.get_json()
    assert result['page']==1 and result['total']==1 and result['pages']==1
    batch=result['items'][0]
    assert batch['file_name'].endswith('fixture_manifest.json')
    assert batch['inserted_rows']==96768 and batch['input_rows']==96842
    detail=api_client.get('/api/v1/imports/'+batch['id'],headers=headers).get_json()
    assert detail['counts']['correction_events']==8 and len(detail['file_sha256'])==64
    assert api_client.get('/api/v1/imports?page=2&page_size=1',headers=headers).get_json()['items']==[]
    assert api_client.get('/api/v1/imports?status=failed',headers=headers).get_json()['total']==0


def test_batch_roles_and_query_validation(api_client):
    assert api_client.get('/api/v1/imports').status_code==401
    assert api_client.get('/api/v1/imports',headers=role(api_client,'observer')).status_code==403
    auth=role(api_client,'admin')
    for suffix in ('?status=unknown','?source_type=unknown','?page=0','?page_size=101','/not-a-uuid'):
        assert api_client.get('/api/v1/imports'+suffix,headers=auth).status_code==422
    assert api_client.get('/api/v1/imports/00000000-0000-0000-0000-000000000001',headers=auth).status_code==404


def test_series_rejects_bad_limits(api_client):
    h=role(api_client,'observer')
    for limit in ['hello','-1','0','501']:
        q={'metric':'air_temperature','start':'2026-10-29T12:00:00+08:00','end':'2026-10-29T14:00:00+08:00','limit':limit}
        assert api_client.get('/api/v1/zones/zone-west-south/sensor-series',query_string=q,headers=h).status_code==422


def test_benchmark_comparison_is_identical_and_repeatable():
    info=json.loads((Path(__file__).resolve().parents[1]/'docs/eval/index-benchmark.json').read_text('utf8'))
    assert info['rows']==96768 and info['warmups']>=2
    for key in ('q01','q02'):
        left,right=[info['results'][k][key] for k in ('baseline','indexed')]
        assert left['row_hash']==right['row_hash'] and len(left['samples_ms'])==len(right['samples_ms'])>=10
        assert 'bench_device_time' in str(right['plan']) and 'bench_device_time' not in str(left['plan'])


def test_native_shortcuts_are_scoped():
    root=Path(__file__).resolve().parents[1]
    for name in ['start','stop','check']:
        assert 'demo.ps1' in (root/(name+'.cmd')).read_text('utf-8')
    text=(root/'scripts/demo.ps1').read_text('utf-8-sig')
    assert 'Get-CimInstance' in text and '/api/v1/health' in text and '-WindowStyle Hidden' in text
    assert 'Remove-Item -Recurse' not in text and 'Stop-Process -Name' not in text
