"""Read OpenRouter key allowance and account credits without generating tokens."""
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from local_config import get_openrouter_api_key


def amount(value):
    """Missing/null is unknown, never zero or infinite credit."""
    if value is None or isinstance(value, bool):
        return None
    try:
        result = Decimal(str(value))
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def money(value):
    number = amount(value)
    return f'${number:.6f} USD' if number is not None else 'unavailable'


def read_data(client, endpoint):
    response = client.get('https://openrouter.ai/api/v1/' + endpoint)
    response.raise_for_status()
    body = response.json()
    data = body.get('data') if isinstance(body, dict) else None
    if not isinstance(data, dict):
        raise ValueError('Unexpected response structure')
    return data


def report(client):
    data = read_data(client, 'key')
    print('Authentication: accepted')
    print('Key usage:', money(data.get('usage')))
    if 'limit' in data and data['limit'] is None:
        print('Key spending cap: none configured (account balance still applies)')
    else:
        print('Key spending cap:', money(data.get('limit')))
    print('Key allowance remaining:', money(data.get('limit_remaining')))
    # Do not derive remaining from lifetime usage: caps may reset periodically.
    if data.get('limit_reset') in ('daily', 'weekly', 'monthly'):
        print('Key cap reset:', data['limit_reset'])
    try:
        credits = read_data(client, 'credits')
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 403:
            print('Account balance: unavailable with this key (the credits endpoint requires a management key).')
            print('View account credits at https://openrouter.ai/settings/credits')
            print('The key allowance above is not the account credit balance.')
            return 0
        raise
    total = amount(credits.get('total_credits'))
    used = amount(credits.get('total_usage'))
    print('Account total credits:', money(total))
    print('Account total usage:', money(used))
    print('Account credits remaining:', money(total - used) if total is not None and used is not None else 'unavailable')
    print('Balances may update after a delay; other limits can also restrict requests.')
    return 0


def main():
    try:
        key = get_openrouter_api_key()
    except RuntimeError as error:
        print(error)
        return 1
    try:
        # GET only; no redirects, inference, top-ups, mutations or automatic retries.
        with httpx.Client(headers={'Authorization': 'Bearer ' + key}, timeout=20,
                          follow_redirects=False) as client:
            return report(client)
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        hint = {401: 'Invalid or unauthorized key.', 403: 'This key lacks permission.',
                429: 'Rate limited. Retry later.'}.get(status, 'Service request failed.')
        print(f'Balance check failed: HTTP {status}. {hint}')
    except httpx.HTTPError:
        print('Connection failed. Check network/proxy access to openrouter.ai.')
    except (ValueError, TypeError):
        print('Balance check failed: unexpected response format.')
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
