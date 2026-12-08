"""One explicit OpenRouter hello request; default uses the free-model router."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from local_config import get_openrouter_api_key
from openai import OpenAI, APIConnectionError, APIStatusError


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default='openrouter/free',
                        help='OpenRouter model ID. Choosing a paid model incurs its charges.')
    args = parser.parse_args(argv)
    try:
        key = get_openrouter_api_key()
    except RuntimeError as error:
        print(error)
        return 1
    try:
        with OpenAI(api_key=key, base_url='https://openrouter.ai/api/v1',
                    max_retries=0, timeout=60) as client:
            response = client.chat.completions.create(
                model=args.model,
                messages=[{'role': 'user', 'content': 'Hello! Reply with a short greeting.'}],
                max_tokens=128,
                extra_body={'reasoning': {'enabled': False}},
            )
    except APIStatusError as error:
        # Raw provider errors can contain credential fragments: do not print them.
        hints = {401: 'Key invalid or unauthorized.', 402: 'Insufficient credits or key budget.',
                 429: 'Rate limit reached; free models have limited capacity.',
                 404: 'Model or endpoint unavailable.', 503: 'Provider temporarily unavailable.'}
        print(f'OpenRouter failed: HTTP {error.status_code}. ' + hints.get(error.status_code, 'Check the model and account settings.'))
        return 1
    except APIConnectionError:
        print('Connection failed. Check network/proxy access to openrouter.ai.')
        return 1
    choices = getattr(response, 'choices', None)
    if not choices:
        print('No completion choices returned. No automatic retry was sent.')
        return 1
    reply = choices[0].message.content
    print('Model:', response.model)
    print('Response ID:', response.id)
    print('Reply:', reply or '(empty)')
    if response.usage:
        print('Token usage:', response.usage.model_dump())
    if not reply or not reply.strip():
        print('No visible greeting returned; inspect the selected model or token limit before retrying.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
