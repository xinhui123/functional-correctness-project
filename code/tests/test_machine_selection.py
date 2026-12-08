import importlib.util
from pathlib import Path
import sqlite3
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('one_case', ROOT / 'code/scripts/buildarena_one_case.py')
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


class SelectionTests(unittest.TestCase):
    def test_completed_nonrotating_machine_does_not_require_approval(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'outputs') as directory:
            exported = Path(directory) / 'machine.json'
            exported.write_text('[]', encoding='utf-8')
            db_path = Path(directory) / 'sample.db'
            db = sqlite3.connect(db_path)
            db.execute('CREATE TABLE machine(id TEXT,status TEXT,approved INTEGER,updated_at TEXT,file_path TEXT)')
            db.execute('INSERT INTO machine VALUES (?,?,?,?,?)',
                       ('sample', 'completed', 0, '2026-10-21', str(exported)))
            db.commit()
            db.close()
            row, path = driver.select_completed_machine(db_path)
            self.assertEqual(row['id'], 'sample')
            self.assertEqual(row['approved'], 0)
            self.assertEqual(path, exported.resolve())


if __name__ == '__main__':
    unittest.main()
