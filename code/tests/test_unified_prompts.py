"""Regression coverage for engineering-detail retention and new-run integration."""
from contextlib import chdir, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'code/scripts'))
import buildarena_one_shot_matrix as matrix
import one_shot_prompts as prompts


class UnifiedPromptTests(unittest.TestCase):
    def test_nine_settings_preserve_original_tasks_and_all_api_documentation(self):
        import inspect
        with chdir(matrix.BASE):
            Machine, _, _, _ = matrix.single.upstream()
            from spatial.build import Assembly
            for category in matrix.CATEGORIES:
                for level in matrix.LEVELS:
                    with self.subTest(category=category, level=level):
                        text, _, task = matrix.task_prompt(category, level)
                        self.assertIn(task, text)
                        self.assertIn('PROMPT VERSION: '+prompts.VERSION, text)
                        for name in matrix.single.ALLOWED:
                            self.assertIn(name+str(inspect.signature(getattr(Machine, name)))+'\n'+prompts.api_doc(inspect.getdoc(getattr(Machine, name))), text)
                        if (category, level) == ('lift', 'hard'):
                            for name in matrix.ASSEMBLY_OPS:
                                self.assertIn(prompts.api_doc(inspect.getdoc(getattr(Assembly, name))), text)
                            self.assertIn('Do not call start on assembly', text)
                            self.assertIn('at least one actual Brace', text)
                        if category == 'transport':
                            for name in ('change_control_key', 'add_control_sequence', 'review_control_config'):
                                self.assertIn(prompts.api_doc(inspect.getdoc(getattr(Machine, name))), text)
                            for detail in ('control_design', 'Keypad#', 'spinning_backward',
                                           'multiple keys', 'T+D<=30', 'must not overlap'):
                                self.assertIn(detail, text)

    def test_detail_retention_and_inventory_are_not_replaced_by_a_short_summary(self):
        import yaml
        config = yaml.safe_load((matrix.BASE/'prompt.yaml').read_text(encoding='utf-8'))
        with chdir(matrix.BASE):
            _, Blocks, _, _ = matrix.single.upstream()
            inventory = Blocks()()
            text, _, _ = matrix.task_prompt('transport', 'hard')
        self.assertEqual(text.count(inventory), 1)
        for detail in (
            'weight of 0.25 units', "This block can't be removed", 'non-redundant and reusable',
            'all neighboring blocks', 'sum of half the block dimensions',
            'carefully calculate their parameters', 'appropriate mounting and alignment',
            'Feasibility over optimality', 'position adjustment note', 'Do not change functional intent',
            'overall_structure.functionality', 'sub_structures', 'design_requirements',
            'Positions may be micro‑adjusted in later stages', 'note argument',
            'review the full predicted structure at least once', 'multiple good-faith',
        ):
            self.assertIn(detail, text)
        # Every source passage outside the explicit workflow-edit allowlist survives verbatim.
        raw_roles = prompts.source_roles(config, True)
        for role, raw in raw_roles.items():
            adapted, record = prompts.adapt_role(role, raw)
            residual = raw
            for edit in record['edits']:
                residual = residual.replace(edit['source'], '\x00', 1)
                self.assertIn(edit['replacement'], adapted)
                self.assertTrue(edit['reason'])
            for unchanged in residual.split('\x00'):
                if unchanged.strip():self.assertIn(unchanged.strip(), adapted)

    def test_no_turn_taking_or_competing_output_formats_in_any_setting(self):
        with chdir(matrix.BASE):
            for category in matrix.CATEGORIES:
                for level in matrix.LEVELS:
                    text, _, _ = matrix.task_prompt(category, level)
                    for obsolete in ('TERMINATE', 'Make only one move in each reply',
                                     'Start the conversation with a detailed introduction',
                                     'Ask the builder', 'Always remind the collaborator', 'You may argue with the reviewer',
                                     'only include the content within the <building_plan>',
                                     'Return only one JSON object wrapped in a Markdown'):
                        self.assertNotIn(obsolete, text)
                    self.assertIn('Return exactly one JSON object', text)
                    self.assertIn('ENTIRE ordered sequence', text)

    def test_all_nine_prompts_keep_checks_without_requesting_standalone_reports(self):
        with chdir(matrix.BASE):
            for category in matrix.CATEGORIES:
                for level in matrix.LEVELS:
                    with self.subTest(category=category,level=level):
                        text, _, _ = matrix.task_prompt(category,level)
                        self.assertIn('buildarena-unified-v3',text)
                        self.assertIn('Do not add engineering_report',text)
                        self.assertIn('existing concise summary and checks',text)
                        self.assertIn('For **each new block**, compute and check all',text)
                        self.assertIn('all neighboring blocks',text)
                        self.assertIn('repair_notes and repair_contract',text)
                        for old in ('Their reports belong inside the final JSON',
                                    'Record the complete building-plan content inside the final JSON engineering report',
                                    'Your JSON engineering report should present',
                                    'These are reporting requirements within the single final JSON'):
                            self.assertNotIn(old,text)

    def test_legacy_report_is_omitted_only_from_model_view_and_operations_stay_exact(self):
        import copy
        design=dict(name='fixture',summary='Short summary',checks={'geometry':'checked'},expected_parts=1,
                    operations=[dict(op='start',params={'note':'engineering_report is descriptive text here'})],
                    components=[{'name':'engine','operations':[]}],assembly_operations=[],
                    control_config=[],control_sequence=[],repair_notes={'diagnosis':'keep me'},
                    repair_contract=[{'kind':'position'}],engineering_report={'unused':'LEGACY_REPORT_MARKER'})
        original=copy.deepcopy(design)
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as temp:
            path=Path(temp)/'design.json';raw=json.dumps(design,indent=2);path.write_text(raw,encoding='utf-8')
            payload=json.loads(prompts.program_text_for_model(path))
            expected={k:v for k,v in design.items() if k!='engineering_report'}
            self.assertEqual(payload,expected)
            self.assertEqual(path.read_text(encoding='utf-8'),raw)
            self.assertEqual(design,original)
            path.write_text(json.dumps(expected,indent=4),encoding='utf-8')
            self.assertEqual(prompts.program_text_for_model(path),path.read_text(encoding='utf-8'))

    def test_both_repair_paths_retain_notes_contracts_and_do_not_resend_legacy_report(self):
        import buildarena_adaptive as adaptive
        import strategy_workflow as strategy
        program={'name':'fixture','summary':'Keep summary','expected_parts':1,'checks':{},
                 'operations':[{'op':'start','params':{}}],
                 'engineering_report':{'unused':'UNUSED_LEGACY_REPORT_MARKER'}}
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as temp:
            run=Path(temp);path=run/'design.json';path.write_text(json.dumps(program),encoding='utf-8')
            (run/'combined_prompt.txt').write_text('Fixture v3 prompt',encoding='utf-8')
            base={'index':0,'design_path':str(path),'directory':str(run)};manifest={'revisions':[base],'max_tokens':1024}
            with patch.object(adaptive,'evidence',return_value={'construction_program':program}):
                old,_=adaptive.repair_payload(run,manifest,False)
            current,_=strategy.repair_payload(run,manifest,{'evidence_bundle':'TEXT_ONLY'},{},{'TEXT_ONLY':[]},base)
            for payload in (old,current):
                text=payload['messages'][0]['content'][0]['text']
                self.assertNotIn('UNUSED_LEGACY_REPORT_MARKER',text)
                self.assertIn('repair_notes',text)
            self.assertIn('repair_contract',current['messages'][0]['content'][0]['text'])
            self.assertIn('UNUSED_LEGACY_REPORT_MARKER',path.read_text(encoding='utf-8'))

    def test_unknown_upstream_workflow_changes_fail_instead_of_silently_dropping_details(self):
        import yaml
        config = yaml.safe_load((matrix.BASE/'prompt.yaml').read_text(encoding='utf-8'))
        raw = config['agents']['builder']['system_message']
        with self.assertRaisesRegex(ValueError, 'source drift'):
            prompts.adapt_role('builder', raw.replace('one tool call in your reply', 'two tool calls in your reply'))

    def test_legacy_support_entry_point_uses_same_adaptation_and_keeps_its_contract(self):
        with chdir(matrix.BASE):
            text, _, task = matrix.single.make_prompt()
        self.assertIn(prompts.VERSION, text)
        self.assertIn(task, text)
        self.assertIn('span_and_bearing', text)
        self.assertIn('Use labels explicitly when a face is not axis-aligned', text)
        self.assertNotIn('TERMINATE', text)

    def test_planning_snapshots_auditable_prompt_version_without_inference(self):
        from test_one_shot_matrix import catalog
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as temp, chdir(matrix.BASE), redirect_stdout(io.StringIO()), patch.object(matrix, 'ROOT', Path(temp)):
            run, manifest = matrix.plan(samples=1, catalog=catalog())
            self.assertEqual(manifest['prompt_version'], prompts.VERSION)
            self.assertEqual(manifest['attempted_requests'], 0)
            self.assertEqual(manifest['prompt_dependencies'], prompts.metadata()['dependency_hashes'])
            matrix.verify_sources(manifest)
            manifest['prompt_dependencies'][str(prompts.EDITS.resolve())] = '0'*64
            with self.assertRaisesRegex(ValueError, 'Prompt implementation changed'):
                matrix.verify_sources(manifest)
            for setting in manifest['tasks'].values():
                path = Path(setting['prompt'])
                self.assertIn(prompts.VERSION, path.read_text(encoding='utf-8'))
                audit = json.loads((path.parent/'prompt_audit.json').read_text(encoding='utf-8'))
                self.assertEqual(audit['version'], prompts.VERSION)
                self.assertIn('planner', audit['roles'])

    def test_audit_snapshot_from_project_root_restores_working_directory(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as temp, chdir(ROOT):
            audit = prompts.snapshot(temp, 'lift', 'hard')
            self.assertEqual(Path.cwd(), ROOT)
            self.assertEqual(audit['version'], prompts.VERSION)
            self.assertTrue((Path(temp)/'prompt_audit.json').is_file())


if __name__ == '__main__':
    unittest.main()
