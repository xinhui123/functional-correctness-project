"""Recorded provider transport with passive request logging; no task control."""
from contextlib import closing
from datetime import datetime, timezone
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import uuid

import httpx
from autogen_ext.models.openai import OpenAIChatCompletionClient

ALIAS = 'gpt-6.1-sol'
MODEL = 'openai/gpt-6.1-sol'


def make_client():
    root = Path(os.environ['BUILDARENA_RECORD_DIR'])
    evidence = root/'api'
    evidence.mkdir(parents=True, exist_ok=True)
    direct = os.environ.get('BUILDARENA_RECORD_PROVIDER') == 'openai'
    key = os.environ['OPENAI_API_KEY' if direct else 'OPENROUTER_API_KEY']
    endpoint = 'https://api.openai.com/v1' if direct else 'https://openrouter.ai/api/v1'

    async def before(request):
        call_id = uuid.uuid4().hex
        request.extensions['record_call_id'] = call_id
        task = multiprocessing.current_process().name
        payload = json.loads(request.content)
        (evidence/f'{call_id}_request.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
        with closing(sqlite3.connect(root/'requests.db', timeout=30)) as db, db:
            db.execute('INSERT INTO requests(id,task,started,status) VALUES (?,?,?,?)',
                       (call_id,task,datetime.now(timezone.utc).isoformat(),'in_flight'))
        print(f'[API START] task={task} request={call_id[:8]}', flush=True)

    async def after(response):
        await response.aread()
        call_id = response.request.extensions['record_call_id']
        usage = {}
        if response.status_code == 200:
            text = response.text.replace(key, '[REDACTED]')
            (evidence/f'{call_id}_response.json').write_text(text, encoding='utf-8')
            try:
                usage = response.json().get('usage', {})
            except ValueError:
                pass
        else:
            (evidence/f'{call_id}_error.json').write_text(json.dumps({'http_status':response.status_code}), encoding='utf-8')
        cost = usage.get('cost')
        if not isinstance(cost, (int,float)):
            cost = None
        with closing(sqlite3.connect(root/'requests.db', timeout=30)) as db, db:
            db.execute('UPDATE requests SET status=?,http_status=?,cost=?,usage=? WHERE id=?',
                       ('returned',response.status_code,cost,json.dumps(usage),call_id))
            count,total = db.execute('SELECT count(*),sum(cost) FROM requests').fetchone()
        print(f'[API END] request={call_id[:8]} HTTP={response.status_code} cost={cost} total_reported=${total or 0:.4f} attempts={count}', flush=True)

    # No request-count, token, dollar or wall-time caps. Generation parameters,
    # SDK retries, task retries and termination retain their upstream defaults.
    return OpenAIChatCompletionClient(
        model=ALIAS if direct else MODEL, api_key=key, base_url=endpoint,
        model_info={'vision':True,'function_calling':True,'json_output':True,
                    'family':'unknown','structured_output':True},
        http_client=httpx.AsyncClient(event_hooks={'request':[before], 'response':[after]}, follow_redirects=False),
    )
