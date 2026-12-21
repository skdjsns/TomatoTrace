from __future__ import annotations

from uuid import UUID
from flask import current_app, request
from flask_restful import Resource
from psycopg.rows import dict_row

from backend.db import get_connection
from backend.errors import ApiError
from backend.pagination import page_response, parse_pagination
from backend.security import require_roles
from backend.serialization import jsonable


class ImportListResource(Resource):
    @require_roles('admin')
    def get(self):
        paging = parse_pagination()
        conditions = ['TRUE']
        params = []
        for key, allowed in [('status', {'completed', 'running', 'failed'}),
                             ('source_type', {'mock', 'derived', 'public'})]:
            value = request.args.get(key, '').strip()
            if value:
                if value not in allowed:
                    raise ApiError(422, 'validation_error', f'Unsupported {key}')
                conditions.append(f'{key} = %s')
                params.append(value)
        search = request.args.get('q', '').strip()
        if len(search) > 128:
            raise ApiError(422, 'validation_error', 'Search text must be at most 128 characters')
        if search:
            conditions.append('strpos(lower(file_name), lower(%s)) > 0')
            params.append(search)
        where = ' AND '.join(conditions)
        with get_connection(current_app.config['DATABASE_URL'], row_factory=dict_row) as conn:
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            total = conn.execute(f'SELECT count(*) AS n FROM import_batch WHERE {where}', params).fetchone()['n']
            rows = conn.execute(f'''
                SELECT id, file_name, source_type, status, input_rows, inserted_rows,
                       duplicate_rows, rejected_rows, created_at, completed_at
                FROM import_batch WHERE {where}
                ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s
            ''', [*params, paging.page_size, paging.offset]).fetchall()
        return page_response(jsonable(rows), total, paging)


class ImportBatchResource(Resource):
    @require_roles('admin')
    def get(self, batch_id: str):
        try:
            key = UUID(batch_id)
        except ValueError as exc:
            raise ApiError(422, 'validation_error', 'Invalid import batch ID') from exc
        with get_connection(current_app.config['DATABASE_URL'], row_factory=dict_row) as conn:
            batch = conn.execute('SELECT * FROM import_batch WHERE id = %s', (key,)).fetchone()
        if batch is None:
            raise ApiError(404, 'not_found', 'The import batch does not exist')
        return jsonable(batch)
