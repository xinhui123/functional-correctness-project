"""Regression checks for resource accounting on the frozen completed runs."""
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('support_generation',ROOT/'code/scripts/compare_support_generation.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SupportGenerationTests(unittest.TestCase):
    def test_actual_requests_include_discarded_build_and_exclude_start_messages(self):
        original=module.original_metrics(module.ORIGINAL)
        self.assertEqual(original['totals']['api_requests'],1470)
        self.assertEqual(original['requests_missing_from_final_task_counters'],300)
        self.assertEqual([d['api_requests'] for d in original['designs']],[352,352,53,352,361])
        self.assertEqual(original['totals']['team_reply_turns'],1460)
        self.assertEqual(original['totals']['input_tokens'],44045813)
        self.assertEqual(original['totals']['output_tokens'],231787)
        self.assertAlmostEqual(original['totals']['reported_cost_usd'],8.2868139)

    def test_one_shot_tokens_do_not_double_count_reasoning(self):
        result=module.one_shot_metrics(module.ONE_SHOT)
        self.assertEqual(result['totals']['api_requests'],5)
        self.assertEqual(result['totals']['team_reply_turns'],0)
        self.assertEqual(result['totals']['output_tokens'],46943)
        self.assertEqual(result['totals']['reasoning_tokens'],13124)
        self.assertEqual(result['totals']['visible_output_tokens'],33819)
        self.assertAlmostEqual(result['totals']['reported_cost_usd'],0.4963024)
        with self.assertRaises(ValueError):
            module.usage_values(dict(prompt_tokens=1,completion_tokens=1,cost=0,
                                     completion_tokens_details=dict(reasoning_tokens=2)))

    def test_gpt5_uses_actual_model_and_preserves_both_one_shot_rows(self):
        result=module.one_shot_metrics(module.GPT5_ONE_SHOT)
        self.assertEqual(module.run_label(result),'GPT-5 (one shot)')
        self.assertEqual(result['totals']['output_tokens'],60045)
        self.assertEqual(result['totals']['reasoning_tokens'],38592)
        self.assertEqual(result['mean_per_design']['input_tokens'],9259)
        self.assertAlmostEqual(result['totals']['reported_cost_usd'],0.61684675)
        audit=module.load(module.ORIGINAL/'support_evaluation/generation_metrics.json')
        self.assertEqual(len(audit['runs']),3)
        text=module.render(audit)
        for label in ('GPT-5 (one shot)','GPT-6.1 Sol (one shot)','GPT-6.1 Sol (original workflow)'):
            self.assertIn(label,text)
        self.assertEqual(len({t['run'] for t in audit['timing']}),3)

    def test_paper_missing_fields_are_not_invented(self):
        report=(module.ORIGINAL/'support_evaluation/generation_comparison.md').read_text(encoding='utf-8')
        self.assertIn('| GPT-5 (paper) | 64 | 115.60 | 10.90 | 24.90 | 7,348.70 | 209.90 | 242.00 | NR | NR | NR |',report)
        self.assertIn('| GPT-4o (paper) | 64 | 29.90 | 0.00 | 0.00 | 1,671.80 | 22.50 | 192.50 | NR | NR | NR |',report)
        self.assertIn('timestamp-derived estimates',report)
        self.assertIn('five seconds per streamed event',report)
        self.assertEqual(module.PAPER['Seed-1.6'][2],5423.0)
        self.assertIn('v7',module.PAPER_SOURCE)

    def test_performance_and_resources_share_the_correct_model_and_denominator(self):
        audit=module.load(module.ORIGINAL/'support_evaluation/generation_metrics.json')
        rows={row[0]:row for row in module.combined_rows(audit)}
        self.assertEqual(rows['GPT-5 (one shot)'][1:5],[5,103.6,0.0,0.0])
        sol=rows['GPT-6.1 Sol (one shot)']
        self.assertEqual(sol[1:4],[5,100.6,60.0])
        self.assertAlmostEqual(sol[4],147.716)
        self.assertEqual(sol[5:9],[9.259,9.3886,1.0,0.0])
        self.assertEqual(rows['GPT-6.1 Sol (original workflow)'][1:5],[5,92.4,0.0,0.0])

    def test_timing_snapshot_is_preserved_separately_from_report_writes(self):
        timing=module.load(module.ORIGINAL/'support_evaluation/generation_timing.json')
        self.assertAlmostEqual(timing[0]['batch_seconds']/60,231.64973245)
        self.assertAlmostEqual(timing[1]['batch_seconds']/60,11.35068795)
        self.assertEqual(timing,module.load(module.ONE_SHOT/'support_evaluation/generation_timing.json'))


if __name__=='__main__':
    unittest.main()
