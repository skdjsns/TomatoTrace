from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]

def test_container_contract():
    entry = (ROOT / 'deployment/backend-entrypoint.sh').read_bytes()
    assert entry.startswith(b'#!/bin/sh\n') and b'\r' not in entry
    cfg = yaml.safe_load((ROOT / 'deployment/docker-compose.yml').read_text('utf-8'))
    assert 'tomato_pgdata:/var/lib/postgresql' in cfg['services']['db']['volumes']

def test_list_inputs_and_limits_are_documented():
    spec = yaml.safe_load((ROOT / 'docs/api/openapi.yaml').read_text('utf-8'))
    for route, cols in {'greenhouses': ['q','source_type'], 'images': ['label','source_type','vision_status'],
                        'agronomic-events': ['zone_id','event_type','status'], 'action-requests': ['zone_id','status'], 'imports': ['status','source_type','q']}.items():
        op = spec['paths']['/'+route]['get']
        params = {f['name']:f for f in op.get('parameters', []) if f.get('in')=='query'}
        assert {'page','page_size',*cols} <= params.keys(), route
        assert params['page_size']['schema']['maximum']==100
        assert '422' in op['responses']

def test_portable_database_instructions():
    for name in ('backup','postgres_dev'):
        text=(ROOT/f'scripts/{name}.ps1').read_text('utf-8')
        assert 'git -C' not in text and 'rev-parse' not in text and '$env:LOCALAPPDATA' in text
    assert 'pg_restore --clean' not in (ROOT/'scripts/restore.ps1').read_text('utf-8')

def test_dependencies_and_unambiguous_schema():
    deps=(ROOT/'backend/requirements.txt').read_text('utf-8').lower()
    assert 'pillow==' in deps and 'pyyaml==' in deps
    text=(ROOT/'docs/diagrams/er.mmd').read_text('utf-8')
    assert 'CAMERA |o--o{ IMAGE_RECORD' in text
    assert 'AGRONOMIC_EVENT |o--o| AGRONOMIC_EVENT' in text
    assert 'EVIDENCE_RECORD |o--o{ ACTION_REQUEST' in text

def test_normal_rebuild_keeps_data_and_knowledge_ids():
    import inspect
    from backend.db import apply_migrations
    from backend.seed import seed_knowledge
    assert 'DROP SCHEMA' not in inspect.getsource(apply_migrations)
    assert 'DELETE FROM knowledge_chunk' not in inspect.getsource(seed_knowledge)
    assert 'ON CONFLICT (document_id, chunk_index)' in inspect.getsource(seed_knowledge)
