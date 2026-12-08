import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OriginalRunnerTests(unittest.TestCase):
    def test_estimate_only_never_calls_upstream_or_loads_key(self):
        runner=load('original_runner_estimate',ROOT/'code/scripts/run_buildarena_original.py')
        with patch.object(sys,'argv',['runner','--estimate-only']), patch.object(runner.runpy,'run_module') as run, patch('builtins.print'):
            runner.main()
            run.assert_not_called()

    def test_delegates_five_samples_to_original_entrypoint(self):
        runner=load('original_runner_delegate',ROOT/'code/scripts/run_buildarena_original.py')
        saved_cwd=Path.cwd()
        saved_path=sys.path[:]
        seen=[]
        def capture(name,**kwargs): seen.append((name,kwargs,sys.argv[:],Path.cwd()))
        try:
            with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as directory, \
                 patch.object(runner,'ROOT',Path(directory)), \
                 patch.object(sys,'argv',['runner']), \
                 patch.dict(os.environ,{},clear=False), \
                 patch('local_config.get_openai_api_key',return_value='offline-placeholder'), \
                 patch.object(runner.runpy,'run_module',side_effect=capture), patch('builtins.print'):
                runner.main()
            self.assertEqual(len(seen),1)
            self.assertEqual(seen[0][0],'script.run_construction')
            self.assertEqual(seen[0][2][1:],['--model','gpt-6.1-sol','--category','support','--level','hard','--n_sample','5','--n_worker','1'])
            self.assertEqual(seen[0][3],ROOT/'baseline/BuildArena')
        finally:
            os.chdir(saved_cwd)
            sys.path[:]=saved_path

    def test_adapter_has_no_custom_generation_or_budget_controls(self):
        recorder=load('original_recorder',ROOT/'baseline/BuildArena/agents/openrouter_recording.py')
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as directory, \
             patch.dict(os.environ,{'BUILDARENA_RECORD_DIR':directory,'OPENROUTER_API_KEY':'offline-placeholder'}), \
             patch.object(recorder.httpx,'AsyncClient'), patch.object(recorder,'OpenAIChatCompletionClient') as factory:
            recorder.make_client()
            args=factory.call_args.kwargs
            self.assertEqual(args['model'],'openai/gpt-6.1-sol')
            self.assertEqual(args['base_url'],'https://openrouter.ai/api/v1')
            for key in ['max_tokens','max_completion_tokens','extra_body','max_retries','timeout']:
                self.assertNotIn(key,args)


if __name__=='__main__': unittest.main()
