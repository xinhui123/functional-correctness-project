import importlib.util
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from local_config import get_openrouter_api_key


class OpenRouterTests(unittest.TestCase):
    def test_provider_keys_are_separate(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'outputs') as directory, patch.dict(os.environ, {'OPENROUTER_API_KEY': ''}):
            path = Path(directory) / 'test.config'
            path.write_text('[openai]\napi_key = direct-placeholder\n[openrouter]\napi_key = router-placeholder\n', encoding='utf-8')
            self.assertEqual(get_openrouter_api_key(path), 'router-placeholder')
            path.write_text('[openai]\napi_key = direct-placeholder\n', encoding='utf-8')
            with self.assertRaises(RuntimeError):
                get_openrouter_api_key(path)

    def test_environment_precedence(self):
        with patch.dict(os.environ, {'OPENROUTER_API_KEY': 'environment-placeholder'}):
            self.assertEqual(get_openrouter_api_key(ROOT / 'missing.config'), 'environment-placeholder')

    def test_one_request_correct_endpoint_and_free_default(self):
        spec = importlib.util.spec_from_file_location('router_hello', ROOT / 'code/scripts/test_openrouter_hello.py')
        hello = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hello)
        response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='Hello!'))],
                                   model='offline-model', id='offline-id', usage=None)
        with patch.object(hello, 'get_openrouter_api_key', return_value='offline-placeholder'), \
             patch.object(hello, 'OpenAI') as client_class, patch('builtins.print'):
            create = client_class.return_value.__enter__.return_value.chat.completions.create
            create.return_value = response
            self.assertEqual(hello.main([]), 0)
            create.assert_called_once()
            self.assertEqual(create.call_args.kwargs['model'], 'openrouter/free')
            self.assertEqual(create.call_args.kwargs['max_tokens'], 128)
            self.assertEqual(client_class.call_args.kwargs['base_url'], 'https://openrouter.ai/api/v1')
            self.assertEqual(client_class.call_args.kwargs['max_retries'], 0)


if __name__ == '__main__':
    unittest.main()
