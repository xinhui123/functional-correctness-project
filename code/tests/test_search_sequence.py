import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import mechanism_search as grids
import search_extensions as extensions
import search_results as analysis
import run_search_group as runner
import besiege_machine_import as loader
import buildarena_tree as compiler


class StudyTest(unittest.TestCase):
    def test_original_and_extended_lift(self):
        old = grids.shortlist("lift","hard",140)
        self.assertEqual(old["configurations"],914940)
        self.assertEqual(len(old["candidates"]),130)
        self.assertTrue(all(r["params"][-1]==0 for r in old["candidates"]))
        self.assertGreater(grids.shortlist("lift","hard",12,expanded=True)["configurations"],914940)
        opts=extensions.physical_choices("lift")
        self.assertTrue(any(r["params"][-1]!=0 for r in opts[:4]))
        for row in opts[:8]:
            self.assertTrue(np.isfinite(row['priority']))
            design=grids.lift_program("hard",row["params"])
            self.assertLessEqual(compiler.parse_response(json.dumps(design),"lift","hard")["expected_parts"],400)

    def test_central_post_and_symmetry(self):
        allowed=[(12,5,4,0,2,3,0,2,1),(12,5,4,0,2,2,0,2,1)]
        full,outer=[grids.support_program(p)['nodes'] for p in allowed]
        self.assertEqual(len(full)-len(outer),5+8+1)
        self.assertGreater(extensions.bridge_priority(allowed[0],"hard"),extensions.bridge_priority(allowed[1],"hard"))
        for p in allowed:
            d=grids.support_program(p)
            self.assertEqual(compiler.parse_response(json.dumps(d),"support","hard")["expected_parts"],len(d["nodes"]))

    def test_limits(self):
        tomorrow=datetime.now(timezone.utc)+timedelta(days=1)
        with tempfile.TemporaryDirectory() as t, patch.object(runner,"BASE",Path(t)):
            self.assertEqual(runner.resolve_run("n1/lu"),(Path(t)/"n1/lu").resolve())
            self.assertRaises(ValueError,runner.resolve_run,"../elsewhere/a")
            self.assertRaises(InterruptedError,runner.check_deadline,datetime.now(timezone.utc))
            runner.check_deadline(tomorrow)
            (Path(t)/"STOP").touch()
            self.assertRaises(InterruptedError,runner.check_deadline,tomorrow)

    def test_delayed_loader_and_physics_guard(self):
        obj=loader.ObserverVerifiedGame(Path("."))
        obj.game=Mock()
        obj.bridge=Mock()
        obj.bridge.command.return_value=dict(simulating="False")
        obj.dialog_open=Mock(side_effect=[False,False,True])
        obj.wait_until=Mock(side_effect=loader.LoaderError("late"))
        with patch.object(loader.time,"sleep"):
            obj.open_machine_loader()
        obj.game.click.assert_called_once_with("POS_OPEN_FOLDER",hold=.22)
        obj.bridge.command.return_value=dict(simulating="True")
        obj.dialog_open=Mock(return_value=False)
        self.assertRaises(RuntimeError,obj.open_machine_loader)
        self.assertEqual(obj.game.click.call_count,1)

    def test_missing_not_a_zero(self):
        with tempfile.TemporaryDirectory() as t, patch.object(analysis,"ROOT",Path(t)):
            receipt=Path(t)/'receipt.json'
            receipt.write_text(json.dumps(dict(status='unscored',tracking_seed=4,job=dict(category='lift',
                level='hard',parts=13,prepared_sha256='example',prepared_bsg=str(Path(t)/'x.bsg')))),encoding='utf8')
            r=analysis.collect("test",receipt,"case","uniform")
            self.assertIsNone(r['raw'])
            self.assertIsNone(r['eligible'])
            self.assertIsNone(r['passed'])


if __name__=="__main__":
    unittest.main()
