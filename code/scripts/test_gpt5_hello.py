"""One user-launched GPT-5 hello request through the official OpenAI API."""
import argparse
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import sys
import time
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from bounded_openrouter import post_json
import experiment_api

MODEL='openai/gpt-5'
STORE=ROOT/'outputs/api_checks'


def planning_prices():
    return experiment_api.openai_prices(MODEL)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-tokens',type=int,default=2048,choices=range(128,4097),metavar='128..4096')
    parser.add_argument('--timeout',type=int,default=180,choices=range(10,901),metavar='10..900')
    args=parser.parse_args(argv)
    try:key=experiment_api.api_key('openai')
    except RuntimeError as error:print(error);return 1
    payload=dict(model=MODEL,messages=[dict(role='user',content='hello')],max_tokens=args.max_tokens,
                 provider=dict(require_parameters=True),stream=False)
    endpoint,payload=experiment_api.chat_request('openai',payload)
    prices=planning_prices()
    allowance=512*max(Decimal(prices['input']),Decimal(prices.get('cache_write') or prices['input']))+args.max_tokens*Decimal(prices['output'])
    print('One GPT-5 request. Prompt: hello. No automatic retries.',flush=True)
    print(f'Planning allowance: USD {allowance:.5f}; saved rates checked {prices["checked"]}. Not a guaranteed charge or dollar cap.',flush=True)
    print(f'Overall timeout: {args.timeout}s; output cap: {args.max_tokens} tokens including reasoning. Reasoning setting unchanged.',flush=True)
    run=STORE/('gpt5_hello_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:4]);run.mkdir(parents=True)
    (run/'request.json').write_text(json.dumps(payload,indent=2)+'\n',encoding='utf-8')
    print('Logs:',run,flush=True)
    began=time.monotonic()
    try:
        status,text=post_json(endpoint,payload,key,run,
                              total_seconds=args.timeout,label='GPT-5 hello')
        text=text.replace(key,'[REDACTED]')
        (run/'response.txt').write_text(text,encoding='utf-8')
        print(f'HTTP {status}; elapsed {time.monotonic()-began:.1f}s',flush=True)
        if status!=200:
            hint={401:'Invalid or unauthorized key.',402:'Insufficient credits/key allowance.',
                  429:'Rate limit or quota rejection. Inspect the saved sanitized response.',
                  503:'Provider temporarily unavailable.'}.get(status,'Inspect the saved sanitized response.')
            print(hint);return 1
        body=json.loads(text)
        (run/'response.json').write_text(json.dumps(body,indent=2)+'\n',encoding='utf-8')
        if body.get('error'):print('Provider returned an error object. Inspect the saved response.');return 1
        print('Model:',body.get('model'))
        print('Response ID:',body.get('id'))
        usage=body.get('usage') or {}
        print('Usage:',json.dumps(usage))
        choices=body.get('choices') or []
        if not choices:print('API returned no completion choices; no retry sent.');return 2
        choice=choices[0];reply=choice.get('message',{}).get('content')
        print('Finish reason:',choice.get('finish_reason'))
        print('Reply:',reply or '(empty)')
        if not isinstance(reply,str) or not reply.strip():
            print('HTTP succeeded but no visible reply was returned. Reasoning may have consumed the token cap; inspect usage/finish reason. No retry sent.')
            return 2
        print('PASS: GPT-5 returned text. This is separate from the BuildArena experiment.')
        return 0
    except (Exception,KeyboardInterrupt) as error:
        print(f'{type(error).__name__}: request stopped after {time.monotonic()-began:.1f}s. No automatic retry. Billing may be unknown.')
        return 1


if __name__=='__main__':raise SystemExit(main())
