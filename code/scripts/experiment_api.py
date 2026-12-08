"""Provider routing for maintained experiment drivers. Never persist API keys."""
from decimal import Decimal
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import local_config

OPENAI = 'https://api.openai.com/v1'
OPENROUTER = 'https://openrouter.ai/api/v1'
DECISIONS = 'https://openrouter.ai/api/alpha/decisions'
OPENAI_RATES = {
    'openai/gpt-6.1-sol': ('0.000002', '0.00001', '0.0000001', '0.0000025', 1050000),
    'openai/gpt-5': ('0.00000125', '0.00001', '0.000000125', '0.00000125', 400000),
}


def provider_for(manifest):
    # Existing manifests predate an explicit provider and used OpenRouter.
    provider = manifest.get('api_provider', 'openrouter')
    if provider not in ('openai', 'openrouter'):
        raise ValueError('Unknown GPT API provider.')
    return provider


def api_key(provider):
    if provider == 'openai':
        key = local_config.get_openai_api_key()
        if key.startswith('sk-or-'):
            raise RuntimeError('Use an official OpenAI key under [openai] or OPENAI_API_KEY.')
        return key
    if provider == 'openrouter':
        key = local_config.get_openrouter_api_key()
        if key.startswith(('sk-proj-', 'sk-svcacct-')):
            raise RuntimeError('Use an OpenRouter key under [openrouter] or OPENROUTER_API_KEY.')
        return key
    raise ValueError('Unknown API provider.')


def chat_request(provider, payload):
    if provider == 'openrouter':
        return OPENROUTER + '/chat/completions', payload
    if provider != 'openai' or not payload['model'].startswith('openai/'):
        raise ValueError('Direct OpenAI requires an OpenAI model.')
    body = dict(payload, model=payload['model'].removeprefix('openai/'))
    body.pop('provider', None)
    body['max_completion_tokens'] = body.pop('max_tokens')
    return OPENAI + '/chat/completions', body


def check_model(model, key=None):
    import httpx
    if key is None:
        key = api_key('openai')
    model = model.removeprefix('openai/')
    try:
        response = httpx.get(f'{OPENAI}/models/{model}', headers={'Authorization': 'Bearer '+key},
                             timeout=20, follow_redirects=False)
        response.raise_for_status()
        if response.json().get('id') != model:
            raise RuntimeError('OpenAI returned an unexpected model ID.')
    except httpx.HTTPStatusError as error:
        raise RuntimeError(f'OpenAI model lookup failed (HTTP {error.response.status_code}).') from None
    except (httpx.RequestError, ValueError):
        raise RuntimeError('OpenAI model lookup could not complete.') from None
    print(f'OpenAI API check passed for {model}. Model lookup only, no inference.', flush=True)


def openai_prices(model):
    input_rate, output_rate, cached, cache_write, context = OPENAI_RATES[model]
    rate = dict(input=input_rate, output=output_rate, cached_input=cached, cache_write=cache_write,
                context_length=context, max_completion_tokens=128000, source='https://developers.openai.com/api/docs/pricing',
                checked='2026-11-23')
    if model == 'openai/gpt-6.1-sol':
        rate['long_context_threshold'] = 272000
    return rate


def estimated_cost(usage, rates):
    if not isinstance(usage, dict):
        return None
    prompt, completion = usage.get('prompt_tokens'), usage.get('completion_tokens')
    cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0
    if not all(type(n) is int and n >= 0 for n in (prompt, completion, cached)) or cached > prompt:
        return None
    input_cost = (prompt-cached)*Decimal(rates['input']) + cached*Decimal(rates['cached_input'])
    output_cost = completion*Decimal(rates['output'])
    if prompt > rates.get('long_context_threshold', prompt):
        input_cost *= 2
        output_cost *= Decimal('1.5')
    return str(input_cost + output_cost)


def record_usage(info, body, rates):
    info.update(status='returned', usage=body.get('usage'), returned_model=body.get('model'),
                response_id=body.get('id'))
    if info.get('api_provider') == 'openai' and rates:
        info['estimated_cost_usd'] = estimated_cost(info['usage'], rates)
