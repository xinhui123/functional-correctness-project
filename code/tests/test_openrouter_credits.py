import importlib.util
import io
from pathlib import Path
import unittest
from contextlib import redirect_stdout

import httpx

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('credits_probe', ROOT / 'code/scripts/check_openrouter_credits.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class CreditTests(unittest.TestCase):
    def run_report(self, key_data, credit_data=None, credit_status=200):
        calls = []
        def handler(request):
            calls.append(request)
            if request.url.path.endswith('/key'):
                return httpx.Response(200, json={'data': key_data})
            return httpx.Response(credit_status, json={'data': credit_data})
        out = io.StringIO()
        with httpx.Client(transport=httpx.MockTransport(handler)) as client, redirect_stdout(out):
            self.assertEqual(probe.report(client), 0)
        self.assertEqual([r.method for r in calls], ['GET', 'GET'])
        self.assertEqual([str(r.url) for r in calls], ['https://openrouter.ai/api/v1/key', 'https://openrouter.ai/api/v1/credits'])
        return out.getvalue()

    def test_account_balance_is_not_key_allowance(self):
        output = self.run_report({'usage': 1, 'limit': 2, 'limit_remaining': 1}, {'total_credits': 10, 'total_usage': 3.25})
        self.assertIn('Key allowance remaining: $1.000000 USD', output)
        self.assertIn('Account credits remaining: $6.750000 USD', output)

    def test_ordinary_key_permission_denial_keeps_key_report(self):
        output = self.run_report({'usage': 0, 'limit': None, 'limit_remaining': None}, credit_status=403)
        self.assertIn('none configured', output)
        self.assertIn('Key allowance remaining: unavailable', output)
        self.assertIn('requires a management key', output)
        self.assertNotIn('Account credits remaining: $', output)

    def test_zero_allowance_not_confused_with_missing(self):
        output = self.run_report({'limit': 1, 'limit_remaining': 0}, {'total_credits': 2, 'total_usage': 2})
        self.assertIn('Key allowance remaining: $0.000000 USD', output)
        self.assertIn('Account credits remaining: $0.000000 USD', output)

    def test_missing_account_values_not_treated_as_zero(self):
        output = self.run_report({}, {'total_credits': 10})
        self.assertIn('Account credits remaining: unavailable', output)


if __name__ == '__main__':
    unittest.main()
