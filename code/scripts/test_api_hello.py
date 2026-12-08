"""One tiny live API check, separate from BuildArena. Run explicitly to spend tokens."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from local_config import get_openai_api_key
from openai import OpenAI, APIStatusError, APIConnectionError


def main():
    try:
        key = get_openai_api_key()
    except (RuntimeError, ValueError) as error:
        print(error)
        return 1
    # Same endpoint/model as BuildArena; just one message, no tools or agents.
    try:
        with OpenAI(api_key=key, base_url='https://api.openai.com/v1',
                    max_retries=0, timeout=20) as client:
            response = client.chat.completions.create(
                model='gpt-4o-mini',
                messages=[{'role': 'user', 'content': 'Hello! Reply with a short greeting.'}],
                max_tokens=32,
            )
    except APIStatusError as error:
        body = error.body if isinstance(error.body, dict) else {}
        detail = body.get('error', body)
        code = detail.get('code', 'unknown') if isinstance(detail, dict) else 'unknown'
        # Do not print the raw error/body, which may contain credential fragments.
        print(f'API failed: HTTP {error.status_code}, code={code}.')
        return 1
    except APIConnectionError:
        print('Connection failed. Check network, proxy, and access to api.openai.com.')
        return 1
    print('Reply:', response.choices[0].message.content)
    print('Model:', response.model)
    print('Response ID:', response.id)
    if response.usage:
        print('Token usage:', response.usage.model_dump())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
