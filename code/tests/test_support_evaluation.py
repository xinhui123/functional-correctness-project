import csv
from contextlib import closing
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('support_evaluator',ROOT/'code/scripts/evaluate_original_support.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SupportEvaluationTests(unittest.TestCase):
    def test_gpt5_report_keeps_current_and_reference_models_distinct(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            target=Path(folder); reference=target/'reference.json'
            reference.write_text(json.dumps({'model':'GPT-6.1 Sol','summary':{
                'n':5,'mean_parts':92.4,'success_rate_percent':0,'mean_max_load':0}}))
            record=dict(design=1,code_index=0,machine_id='fixture',parts=0,status='construction_failed')
            evaluation=dict(model='openai/gpt-5',n=1,records=[record],workflow='one_shot',baseline_reference=str(reference))
            module.report(target,evaluation)
            report=(target/'comparison_table.md').read_text(encoding='utf-8')
            self.assertIn('GPT-5 (one shot)',report)
            self.assertIn('GPT-6.1 Sol (original workflow)',report)
            self.assertNotIn('GPT-6.1 Sol (one shot)',report)

    def test_one_shot_selection_and_comparison_preserve_all_attempts(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            root=Path(folder);source=root/'machine.json';source.write_text('[]')
            generation={'n_sample':2,'status':'generation_finished','designs':[
                {'design':1,'machine_id':'one','status':'ready_for_simulation','parts':10,'machine_json':str(source)},
                {'design':2,'machine_id':'two','status':'construction_failed','parts':1,'error':'Fixture failure'}]}
            records=module.select_one_shot_candidates(generation)
            self.assertEqual(len(records),2)
            self.assertEqual(records[1]['status'],'construction_failed')
            records[0].update(status='evaluated',analysis={'pass':True,'ballast_max_weight_at_threshold':100})
            reference=root/'reference.json'
            reference.write_text(json.dumps({'summary':{'n':5,'mean_parts':92.4,'success_rate_percent':0,'mean_max_load':0}}))
            evaluation={'n':2,'records':records,'workflow':'one_shot','baseline_reference':str(reference)}
            module.report(root,evaluation)
            self.assertEqual(evaluation['summary']['success_rate_percent'],50)
            self.assertEqual(evaluation['summary']['mean_max_load'],50)
            report=(root/'comparison_table.md').read_text(encoding='utf-8')
            self.assertIn('GPT-6.1 Sol (original workflow)',report)
            self.assertIn('GPT-6.1 Sol (one shot)',report)
            original_target=root/'original_view';original_target.mkdir()
            original={'n':2,'records':records,'workflow':'original','one_shot_reference':str(root/'evaluation.json')}
            module.report(original_target,original)
            original_report=(original_target/'comparison_table.md').read_text(encoding='utf-8')
            self.assertEqual(original_report.count('GPT-6.1 Sol (original workflow)'),1)
            self.assertEqual(original_report.count('GPT-6.1 Sol (one shot)'),1)
            generation['designs'][1]['design']=1
            with self.assertRaises(ValueError):module.select_one_shot_candidates(generation)

    def test_short_paths_preflight_all_five_without_touching_game(self):
        evaluation=json.loads((module.DEFAULT_RUN/'support_evaluation/evaluation.json').read_text())
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            with patch.object(module,'BASE',Path(folder)):
                for record in evaluation['records']:
                    path=module.new_attempt_directory(record,2)
                    path.mkdir(parents=True)
                    csv_path=module.preflight_csv(path,record['machine_id']+'_sim')
                    self.assertTrue(csv_path.is_file())
                    with self.assertRaises(FileExistsError): module.preflight_csv(path,record['machine_id']+'_sim')
        for record in evaluation['records']:
            path=module.new_attempt_directory(record,2)
            self.assertLess(len(str(path/f"simulation_log_{record['machine_id']}_sim.csv")),250)

    def test_upstream_scorer_excludes_ballast_and_zeroes_failed_load(self):
        sys_path_before=__import__('sys').path[:]
        previous_cwd=Path.cwd()
        __import__('sys').path.insert(0,str(ROOT/'baseline/BuildArena'))
        try:
            os.chdir(ROOT/'baseline/BuildArena')
            from analyze.sim_support import analyze_simulation_support
            with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
                sim=Path(folder)/'support_hard_fixture_20261104_0000_sim'/'simulation'/'m1'
                sim.mkdir(parents=True)
                (sim/'m1_sim.bsg').write_text('<Machine/>')
                (sim/'m1_sim.json').write_text('[]')
                (sim/'block_id_m1_sim.json').write_text(json.dumps([{'1':'Starting Block'},{'Ballast':'Ballast'}]))
                data=sim/'simulation_log_m1_sim.csv'
                for fails in (False,True):
                    with data.open('w',newline='') as stream:
                        writer=csv.writer(stream)
                        for i in range(151):
                            writer.writerow([i/10,'ID_Ballast',0,3 if fails and i>5 else 5,0])
                            writer.writerow([i/10,'ID_Ballast',10+i])
                        writer.writerow([1.00,'ID_Ballast',0.04,1.5])
                        writer.writerow([1.04,'ID_Ballast',0.04,1.5,''])
                    raw_hash=module.sha(data)
                    with patch.object(module,'BASE',Path(folder)):
                        quality,result=module.score_recorded_csv(data)
                    self.assertEqual(quality['ignored_partial_rows'],2)
                    self.assertEqual(module.sha(data),raw_hash)
                    self.assertEqual(result['num_blocks'],1)
                    self.assertEqual(result['pass'],not fails)
                    self.assertEqual(result['ballast_max_weight_at_threshold'],0 if fails else 160)
        finally:
            os.chdir(previous_cwd)
            __import__('sys').path[:]=sys_path_before

    def test_one_final_per_plan_with_stale_refinement_paths(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            root=Path(folder); database=root/'task_database.db'
            with closing(sqlite3.connect(database)) as db, db:
                db.executescript('CREATE TABLE task(id,name,stage,status,sub_structure); CREATE TABLE machine(id,bind_plan,status,num_blocks,file_path);')
                for i in range(5):
                    db.execute('INSERT INTO task VALUES(?,?,?,?,?)',(f'p{i}',f'plan_{i}','plan','completed',1))
                    db.execute('INSERT INTO machine VALUES(?,?,?,?,?)',(f'm{i}',f'p{i}','objected' if i==2 else 'completed',10,'stale.json'))
                    mid=f'm{i}_rfd' if i==2 else f'm{i}'
                    if i==2: db.execute('INSERT INTO machine VALUES(?,?,?,?,?)',(mid,f'p{i}','unverified',10,'wrong_task_id.json'))
                    path=root/'machine'/mid/(mid+'.json'); path.parent.mkdir(parents=True); path.write_text('[]')
            rows=module.select_candidates(database)
            self.assertEqual(len(rows),5)
            self.assertEqual(rows[2]['machine_id'],'m2_rfd')
            self.assertTrue(Path(rows[2]['source_json']).exists())

    def test_missing_early_logs_or_mass_are_infrastructure_errors(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            path=Path(folder)/'data.csv'
            path.write_text('14,ID_Ballast,0,5,0\n15,ID_Ballast,0,5,0\n14,ID_Ballast,100\n15,ID_Ballast,110\n')
            with self.assertRaisesRegex(ValueError,'Incomplete'): module.validate_telemetry(path)
            path.write_text('0,ID_Ballast,0,5,0\n15,ID_Ballast,0,5,0\n')
            with self.assertRaisesRegex(ValueError,'Missing'): module.validate_telemetry(path)

    def test_complete_telemetry_and_fixed_five_design_denominator(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as folder:
            target=Path(folder); data=target/'data.csv'
            with data.open('w',newline='') as stream:
                writer=csv.writer(stream)
                for i in range(151):
                    writer.writerow([i/10,'ID_Ballast',0,5,0])
                    writer.writerow([i/10,'ID_Ballast',10+i])
            self.assertEqual(module.validate_telemetry(data)['position_rows'],151)
            with data.open('a',newline='') as stream:
                csv.writer(stream).writerow([1.0,'ID_Ballast',0.04,1.5])
                csv.writer(stream).writerow([1.04,'ID_Ballast',0.04,1.5,''])
            checked=module.validate_telemetry(data)
            self.assertEqual(checked['position_rows'],151)
            self.assertEqual(checked['ignored_partial_rows'],2)
            records=[dict(design=i+1,code_index=i,machine_id=f'm{i}',parts=10,status='evaluated',
                          analysis={'pass':i==0,'ballast_max_weight_at_threshold':100 if i==0 else 0}) for i in range(5)]
            evaluation={'records':records}
            module.report(target,evaluation)
            self.assertEqual(evaluation['summary']['success_rate_percent'],20)
            self.assertEqual(evaluation['summary']['mean_max_load'],20)
            records[4]['status']='evaluation_error'
            module.report(target,evaluation)
            self.assertIsNone(evaluation['summary']['success_rate_percent'])
            self.assertIsNone(evaluation['summary']['mean_max_load'])


if __name__=='__main__': unittest.main()
