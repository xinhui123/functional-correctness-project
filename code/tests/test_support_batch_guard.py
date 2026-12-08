from contextlib import closing
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('guard', ROOT/'baseline/BuildArena/agents/openrouter_guard.py')
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
spec2 = importlib.util.spec_from_file_location('support_driver', ROOT/'code/scripts/buildarena_support_batch.py')
driver = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(driver)


class GuardTests(unittest.TestCase):
    def test_dollar_caps_and_unknown_cost_reservation(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as directory:
            path = Path(directory)/'costs.db'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE calls(id TEXT PRIMARY KEY,sample INTEGER,charge TEXT,actual TEXT,status TEXT)')
            settings = {'ledger':str(path),'sample':1,'batch_cap':'0.1','sample_cap':'0.1','max_requests':9}
            call = guard.reserve(settings, {'messages':[]})
            with self.assertRaisesRegex(RuntimeError, 'BATCH_STOP'):
                guard.reserve(settings, {'messages':[]})
            class Response:
                def json(self): return {'usage':{}}
            guard.settle(settings, call, Response())
            with closing(sqlite3.connect(path)) as db, db:
                self.assertGreater(float(db.execute('SELECT charge FROM calls').fetchone()[0]),0)

    def test_cost_settlement_and_attempt_cap(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as directory:
            path=Path(directory)/'costs.db'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE calls(id TEXT PRIMARY KEY,sample INTEGER,charge TEXT,actual TEXT,status TEXT)')
            settings={'ledger':str(path),'sample':1,'batch_cap':'1','sample_cap':'1','max_requests':1}
            call=guard.reserve(settings,{})
            class Response:
                def json(self): return {'usage':{'cost':0.001}}
            guard.settle(settings,call,Response())
            with self.assertRaisesRegex(RuntimeError,'BATCH_STOP'): guard.reserve(settings,{})

    def test_multistructure_does_not_select_subassembly(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as directory:
            root=Path(directory)
            plan=root/'plan.json'; plan.write_text(json.dumps({'sub_structures':{'a':{},'b':{}}}))
            machine=root/'part.json'; machine.write_text('[]')
            dbpath=root/'tasks.db'
            with closing(sqlite3.connect(dbpath)) as db, db:
                db.execute('CREATE TABLE task(id TEXT,stage TEXT,status TEXT,result_path TEXT)')
                db.execute('CREATE TABLE machine(id TEXT,bind_task TEXT,status TEXT,updated_at TEXT,file_path TEXT)')
                db.execute('INSERT INTO task VALUES (?,?,?,?)',('p','plan','completed',str(plan.with_suffix('.md'))))
                db.execute('INSERT INTO task VALUES (?,?,?,?)',('b','build','completed',None))
                db.execute('INSERT INTO machine VALUES (?,?,?,?,?)',('part','b','completed','today',str(machine)))
            self.assertIsNone(driver.select_final(dbpath))


if __name__ == '__main__': unittest.main()
