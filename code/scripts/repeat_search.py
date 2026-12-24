"""Exact-input BuildArena confirmations. Give copies new telemetry IDs, preserving block references."""
import argparse
import hashlib
import re
from pathlib import Path

from search_comparison import BASE, frozen, campaign, native


def normalized_bytes(job,field='prepared_bsg'):
    # Canonicalize only generated identifiers, times and UUIDs. Preserve all other bytes.
    value=Path(job[field]).read_bytes().replace(job['id'].encode(),b'__MACHINE__')
    value=re.sub(rb'-- Created [0-9/]+ [0-9:]+',b'-- Created',value)
    value=re.sub(rb'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',b'UUID',value)
    refs=re.findall(rb'<String key="bmt-lua_ref_key">([^<]+)</String>',value)
    if len(set(refs))!=len(refs):
        raise ValueError("Ambiguous Lua references")
    for i,ref in enumerate(refs):
        value=value.replace(ref,b'REF'+str(i).encode()+b'_')
    return value


def prepare(label,source,reps):
    if not re.fullmatch('[a-z0-9_]+',label) or reps<1:
        raise ValueError('Invalid repeat group')
    prior=(BASE/source).resolve()
    if not prior.is_relative_to(BASE.resolve()):
        raise ValueError('Out-of-study source')
    r=native.read(prior/'receipt.json')
    if r['status']!='scored' or r['job']['category']=='movement':
        raise ValueError('Expected one existing scored BuildArena run.')
    group=prior.parent
    original=next(row for row in campaign.verified(group)['entries'] if row['slot']==prior.name)
    folder=BASE/'n9'/label
    folder.mkdir(parents=True,exist_ok=True)
    source_hash=native.digest(prior/'receipt.json')
    request=dict(settings=[original['setting']],count=reps,seed=r['tracking_seed'],policy='confirmation',
                 source=source,source_receipt=source_hash,sources=native.sources())
    frozen(folder/'request.json',request)
    rows=[]
    for i in range(reps):
        slot='rep'+str(i)
        path=folder/slot/'receipt.json'
        fresh=native.read(path) if path.is_file() else campaign.clone_trial(BASE,prior,folder,slot)
        j=fresh['job']
        restored=Path(j["prepared_bsg"]).read_bytes().replace(j['id'].encode(),r['job']['id'].encode())
        if hashlib.sha256(restored).hexdigest()!=r['job']['prepared_sha256']:
            raise ValueError('Changed prepared machine')
        if r['job']['tracked_ids']!=j['tracked_ids'] or r['tracking_seed']!=fresh['tracking_seed']:
            raise ValueError('Tracker changed in confirmation')
        new=dict(original,slot=slot,arm='fixed-input repeat',raw=Path(j['machine_bsg']).relative_to(folder).as_posix(),
                 prepared_sha256=j['prepared_sha256'],build_seconds=0.)
        new.pop('reference',None)
        rows.append(new)
    frozen(folder/'plan.json',dict(request=request,entries=rows))
    campaign.verified(folder)
    print('Ready',label,source,reps,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('source')
    cli.add_argument('--count',type=int,default=3)
    args=cli.parse_args()
    prepare(args.label,args.source,args.count)
