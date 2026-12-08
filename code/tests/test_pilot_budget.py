import asyncio
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pilot_budget', ROOT / 'baseline/BuildArena/agents/pilot_budget.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'outputs')
        self.db = str(Path(self.temp.name) / 'budget.db')
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('CREATE TABLE budget (id INTEGER PRIMARY KEY, attempts INTEGER, max_attempts INTEGER)')
            db.execute('INSERT INTO budget VALUES (1,0,7)')

    def tearDown(self):
        self.temp.cleanup()

    def test_shared_atomic_reservations_never_exceed_limit(self):
        def attempt(_):
            try:
                module.reserve(self.db)
                return True
            except RuntimeError:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(40))), 7)

    def test_request_limits_and_failed_attempts_are_reserved(self):
        client = module.make_client('offline-placeholder')
        fake_api = AsyncMock(side_effect=RuntimeError('simulated API failure'))
        with patch.dict(os.environ, {'BUILDARENA_PILOT_BUDGET_DB': self.db}), \
             patch.object(module.OpenAIChatCompletionClient, 'create', fake_api):
            with self.assertRaisesRegex(RuntimeError, 'simulated API failure'):
                asyncio.run(client.create([], extra_create_args={'max_tokens':99999, 'n':20}))
        self.assertEqual(fake_api.call_args.kwargs['extra_create_args']['max_tokens'], 2048)
        self.assertEqual(fake_api.call_args.kwargs['extra_create_args']['n'], 1)
        self.assertEqual(client._client.max_retries, 0)
        with closing(sqlite3.connect(self.db)) as db, db:
            self.assertEqual(db.execute('SELECT attempts FROM budget').fetchone()[0], 1)
        asyncio.run(client.close())

    def test_no_request_after_exhaustion(self):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('UPDATE budget SET attempts=7')
        client = module.make_client('offline-placeholder')
        fake_api = AsyncMock()
        with patch.dict(os.environ, {'BUILDARENA_PILOT_BUDGET_DB': self.db}), \
             patch.object(module.OpenAIChatCompletionClient, 'create', fake_api):
            with self.assertRaisesRegex(RuntimeError, 'PILOT_BUDGET_STOP'):
                asyncio.run(client.create([]))
        fake_api.assert_not_called()
        asyncio.run(client.close())


if __name__ == '__main__':
    unittest.main()
