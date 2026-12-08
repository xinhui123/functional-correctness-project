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
from local_config import get_openai_api_key


class LocalConfigTests(unittest.TestCase):
    def test_environment_takes_precedence(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'offline-environment-placeholder'}):
            self.assertEqual(get_openai_api_key(ROOT / 'missing.config'), 'offline-environment-placeholder')

    def test_config_file_and_missing_key(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'outputs') as directory, patch.dict(os.environ, {'OPENAI_API_KEY': ''}):
            path = Path(directory) / 'test.config'
            path.write_text('[openai]\napi_key = offline-file-placeholder\n', encoding='utf-8')
            self.assertEqual(get_openai_api_key(path), 'offline-file-placeholder')
            path.write_text('[openai]\napi_key =\n', encoding='utf-8')
            with self.assertRaises(RuntimeError):
                get_openai_api_key(path)

    def test_hello_uses_exactly_one_small_request(self):
        spec = importlib.util.spec_from_file_location('hello_probe', ROOT / 'code/scripts/test_api_hello.py')
        hello = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hello)
        response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='Hello!'))],
                                   model='gpt-4o-mini', id='offline-response', usage=None)
        with patch.object(hello, 'get_openai_api_key', return_value='offline-placeholder'), \
             patch.object(hello, 'OpenAI') as client_class, patch('builtins.print'):
            create = client_class.return_value.__enter__.return_value.chat.completions.create
            create.return_value = response
            self.assertEqual(hello.main(), 0)
            create.assert_called_once()
            self.assertEqual(create.call_args.kwargs['max_tokens'], 32)
            self.assertEqual(client_class.call_args.kwargs['max_retries'], 0)


if __name__ == '__main__':
    unittest.main()
