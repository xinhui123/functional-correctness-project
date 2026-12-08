"""Opt-in, process-shared reservation limit for a GPT-4o-mini setup test.

Reserve $0.021 before every attempted API call, including failed calls. At
the documented $0.15/$0.60 per million input/output tokens, a full 128,000
input tokens plus the enforced 2,048 output tokens costs at most $0.0204288.
No SDK retries, streaming, or alternate models are permitted in this mode.
This is a conservative local estimate, not an OpenAI billing-account limit.
"""
import os
from contextlib import closing
from pathlib import Path
import sqlite3
from autogen_ext.models.openai import OpenAIChatCompletionClient


def reserve(db_path):
    with closing(sqlite3.connect(db_path, timeout=30)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT attempts, max_attempts FROM budget WHERE id=1').fetchone()
        if row is None or row[0] >= row[1]:
            raise RuntimeError('PILOT_BUDGET_STOP: request reservation limit reached')
        db.execute('UPDATE budget SET attempts=attempts+1 WHERE id=1')


class PilotClient(OpenAIChatCompletionClient):
    async def create(self, messages, **kwargs):
        args = dict(kwargs.pop('extra_create_args', {}))
        for key in ('model', 'max_completion_tokens', 'max_tokens', 'n', 'stream', 'service_tier'):
            args.pop(key, None)
        args.update(max_tokens=2048, n=1)
        reserve(os.environ['BUILDARENA_PILOT_BUDGET_DB'])
        return await super().create(messages, extra_create_args=args, **kwargs)

    async def create_stream(self, *args, **kwargs):
        raise RuntimeError('Streaming disabled for budget-limited pilot')
        yield  # retain the async-generator interface without sending any request


def make_client(api_key):
    # Credentials are never placed in the ledger or command-line arguments.
    return PilotClient(model='gpt-4o-mini', api_key=api_key, max_retries=0,
                       timeout=60, max_tokens=2048, base_url='https://api.openai.com/v1')
