"""One JSON HTTP request with an overall deadline and durable progress.

The API payload remains non-streaming. Incremental HTTP reads only add local
observability; they do not alter model reasoning or submit retries.
"""
import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
import json
from pathlib import Path
import time

import httpx

PROFILE='bounded_json_http_v1'
MAX_RESPONSE_BYTES=32*1024*1024
TIMEOUT_BACKOFF_SECONDS = (5, 15)
_timeout_stop_check = ContextVar('timeout_stop_check', default=None)


@contextmanager
def retry_api_timeouts(stop_check):
    token = _timeout_stop_check.set(stop_check)
    try:
        yield
    finally:
        _timeout_stop_check.reset(token)


class OverallRequestTimeout(TimeoutError):
    pass


def safe_bytes(body,key):
    secret=key.encode('utf-8')
    safe=body.replace(secret,b'[REDACTED]') if secret else body
    # Also redact a partial echoed key at a network-chunk boundary.
    for n in range(min(len(secret)-1,len(safe)),0,-1):
        if safe.endswith(secret[:n]):return safe[:-n]+b'[REDACTED_PARTIAL]'
    return safe


async def send(endpoint,payload,key,directory,*,total_seconds=900,progress_seconds=15,label='model request',transport=None):
    if not isinstance(total_seconds,(int,float)) or isinstance(total_seconds,bool) or not 0<total_seconds<=1800:
        raise ValueError('Invalid overall HTTP deadline.')
    if payload.get('stream') is not False:raise ValueError('Expected unchanged non-streaming API payload.')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    began=time.monotonic();body=bytearray();received=0;last_byte=None;status=None;error=None
    def persist():
        snapshot=dict(transport=PROFILE,total_timeout_seconds=total_seconds,elapsed_seconds=time.monotonic()-began,
                      received_bytes=received,last_byte_elapsed_seconds=last_byte,http_status=status,
                      error_type=type(error).__name__ if error else None,retries=0)
        (directory/'http_progress.json').write_text(json.dumps(snapshot,indent=2)+'\n',encoding='utf-8')
    async def progress():
        while True:
            await asyncio.sleep(progress_seconds)
            persist()
            print(f"  Waiting for {label}: {int(time.monotonic()-began)}s elapsed, {received} response bytes. "
                  f'Overall deadline {total_seconds:g}s.',flush=True)
    async def operation():
        nonlocal received,last_byte,status
        # No per-chunk read deadline: wait_for below bounds the ENTIRE request,
        # including headers, keep-alives, reasoning and body completion.
        timeout=httpx.Timeout(connect=min(30,total_seconds),read=None,write=min(60,total_seconds),pool=min(30,total_seconds))
        async with httpx.AsyncClient(timeout=timeout,follow_redirects=False,transport=transport) as client:
            async with client.stream('POST',endpoint,json=payload,headers={'Authorization':'Bearer '+key}) as response:
                status=response.status_code
                allowed=('content-type','x-request-id','x-openrouter-request-id')
                headers={k:response.headers[k].replace(key,'[REDACTED]') for k in allowed if k in response.headers}
                (directory/'response_http.json').write_text(json.dumps(dict(status=status,headers=headers),indent=2)+'\n',encoding='utf-8')
                async for chunk in response.aiter_bytes():
                    if len(body)+len(chunk)>MAX_RESPONSE_BYTES:raise ValueError('Response exceeds local safety limit.')
                    body.extend(chunk);received+=len(chunk);last_byte=time.monotonic()-began
                    (directory/'response.partial').write_bytes(safe_bytes(bytes(body),key))
                    persist()
        return status,safe_bytes(bytes(body),key).decode('utf-8',errors='replace')
    print(f'  {label}: overall HTTP deadline {total_seconds:g}s, progress every {progress_seconds:g}s.',flush=True)
    ticker=asyncio.create_task(progress())
    try:
        return await asyncio.wait_for(operation(),timeout=total_seconds)
    except TimeoutError as exc:
        error=OverallRequestTimeout(f'Overall {total_seconds:g}s deadline reached for {label}. Partial response/HTTP progress preserved; billing may be unknown.')
        raise error from exc
    except BaseException as exc:
        error=exc;raise
    finally:
        ticker.cancel()
        try:await ticker
        except asyncio.CancelledError:pass
        if body:(directory/'response.partial').write_bytes(safe_bytes(bytes(body),key))
        persist()


def post_json(endpoint,payload,key,directory,*,total_seconds=900,label='model request'):
    check = _timeout_stop_check.get()
    delays = TIMEOUT_BACKOFF_SECONDS if check is not None else ()
    directory = Path(directory)
    for attempt in range(1, len(delays) + 2):
        if check is not None:
            check()
        try:
            result = asyncio.run(send(endpoint,payload,key,directory,total_seconds=total_seconds,label=label))
            status, body = result
            if status not in (408, 504) or attempt > len(delays):
                return result
            reason = f'HTTP {status}'
        except (OverallRequestTimeout, httpx.TimeoutException) as exc:
            if attempt > len(delays):
                raise
            reason = type(exc).__name__
            body = None
        # Keep each failed wire attempt. The caller's request and intent stay in
        # place for the entire logical call, including a crash during backoff.
        archive = directory/'timeout_attempts'/f'{attempt:02}'
        archive.mkdir(parents=True, exist_ok=False)
        for name in ('response_http.json', 'http_progress.json', 'response.partial'):
            path = directory/name
            if path.exists():
                path.rename(archive/name)
        if body is not None:
            (archive/'response.txt').write_text(body, encoding='utf-8')
        delay = delays[attempt-1]
        (archive/'retry.json').write_text(json.dumps(dict(reason=reason, attempt=attempt,
                next_attempt=attempt+1, delay_seconds=delay, billing='unknown')), encoding='utf-8')
        print(f'{label}: {reason}; retrying the same API request in {delay}s '
              f'(attempt {attempt+1}/{len(delays)+1}).', flush=True)
        time.sleep(delay)
