"""Opt-in provider transport guard and per-request evidence for baseline batches."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import uuid
from decimal import Decimal

import httpx
from autogen_ext.models.openai import OpenAIChatCompletionClient

ALIAS = 'gpt-6-1-sol'
MODEL = 'openai/gpt-6.1-sol'


def reserve(settings, payload):
    # UTF-8 bytes plus overhead conservatively bound text/tool-schema tokens.
    # Text-only calls, no images or server tools; stay below long-context pricing.
    size = len(json.dumps(payload, ensure_ascii=False).encode('utf-8')) + 2048
    if size > 262000:
        raise RuntimeError('BATCH_STOP: prompt exceeds the conservative short-context bound')
    bound = Decimal(size) * Decimal('0.0000025') + Decimal(8192) * Decimal('0.00001')
    call_id = uuid.uuid4().hex
    with closing(sqlite3.connect(settings['ledger'], timeout=30)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        rows = db.execute('SELECT sample, charge FROM calls').fetchall()
        total = sum((Decimal(r[1]) for r in rows), Decimal(0))
        own = [r for r in rows if r[0] == settings['sample']]
        own_total = sum((Decimal(r[1]) for r in own), Decimal(0))
        if len(own) >= settings['max_requests'] or total + bound > Decimal(settings['batch_cap']) or own_total + bound > Decimal(settings['sample_cap']):
            raise RuntimeError('BATCH_STOP: request or dollar reservation cap reached; no API call sent')
        db.execute('INSERT INTO calls VALUES (?,?,?,?,?)', (call_id, settings['sample'], str(bound), None, 'reserved'))
        db.commit()
    return call_id


def settle(settings, call_id, response):
    body = response.json()
    value = body.get('usage', {}).get('cost') if isinstance(body, dict) else None
    actual = Decimal(str(value)) if value is not None else None
    with closing(sqlite3.connect(settings['ledger'], timeout=30)) as db, db:
        if actual is not None and actual.is_finite() and actual >= 0:
            db.execute('UPDATE calls SET charge=?, actual=?, status=? WHERE id=?', (str(actual), str(actual), 'reported', call_id))
        else:
            db.execute('UPDATE calls SET status=? WHERE id=?', ('unknown_cost_reserved', call_id))
        db.commit()


def make_client():
    settings = json.loads(Path(os.environ['BUILDARENA_OPENROUTER_SETTINGS']).read_text(encoding='utf-8'))
    direct = settings.get('api_provider') == 'openai'
    model = 'gpt-6.1-sol' if direct else MODEL
    endpoint = 'https://api.openai.com/v1' if direct else 'https://openrouter.ai/api/v1'
    token_field = 'max_completion_tokens' if direct else 'max_tokens'
    key = os.environ['OPENAI_API_KEY' if direct else 'OPENROUTER_API_KEY']
    policy_path = Path(settings['stop_file']).parent/'runtime_policy.json'
    if policy_path.exists():
        policy = json.loads(policy_path.read_text(encoding='utf-8'))
        if settings['sample'] != 0:
            settings['max_requests'] = int(policy['max_requests'])
        Path(os.environ['BUILDARENA_OPENROUTER_SETTINGS']).write_text(json.dumps(settings, indent=2), encoding='utf-8')
    evidence = Path(settings['evidence'])
    evidence.mkdir(parents=True, exist_ok=True)

    async def before(request):
        if str(request.url) != endpoint+'/chat/completions' or request.method != 'POST':
            raise RuntimeError('Unexpected endpoint blocked')
        payload = json.loads(request.content)
        if payload.get('model') != model or payload.get('stream') or payload.get(token_field) != 8192:
            raise RuntimeError('Unexpected model or generation limits blocked')
        call_id = reserve(settings, payload)
        request.extensions['batch_call_id'] = call_id
        (evidence / f'{call_id}_request.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    async def after(response):
        await response.aread()
        call_id = response.request.extensions['batch_call_id']
        if response.status_code == 200:
            try:
                settle(settings, call_id, response)
            except (ValueError, TypeError):
                pass  # Keep the full reservation if accounting is unavailable.
            (evidence / f'{call_id}_response.json').write_text(response.text.replace(key,'[REDACTED]'), encoding='utf-8')
        else:
            # Raw error messages may include credential fragments.
            (evidence / f'{call_id}_error.json').write_text(json.dumps({'http_status': response.status_code}), encoding='utf-8')
            Path(settings['stop_file']).write_text(f'HTTP {response.status_code}', encoding='utf-8')
        with closing(sqlite3.connect(settings['ledger'])) as db, db:
            values = db.execute('SELECT charge FROM calls').fetchall()
        charged = sum((Decimal(x[0]) for x in values), Decimal(0))
        print(f'[API accounting] sample={settings["sample"]} accounted_or_reserved=${charged:.4f}', flush=True)

    client = httpx.AsyncClient(event_hooks={'request': [before], 'response': [after]}, follow_redirects=False, timeout=120)
    provider_args = {'reasoning_effort':'medium'} if direct else {
        'extra_body':{'reasoning':{'effort':'medium'},'provider':{'require_parameters':True,'allow_fallbacks':False,
                      'max_price':{'prompt':2.5,'completion':10}}}}
    return OpenAIChatCompletionClient(
        model=model, api_key=key, base_url=endpoint,
        max_retries=0, timeout=120, http_client=client,
        model_info={'vision': False, 'function_calling': True, 'json_output': True,
                    'family': 'unknown', 'structured_output': False},
        **{token_field:8192}, **provider_args,
    )
