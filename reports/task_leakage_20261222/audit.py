"""Recheck archived prompt exposure and exact design reuse without launching the game.

Run with Python 3.10+ from any working directory. Use --csv FILE for a new
request index. The default only reads evidence and reports summary counts.
"""
import argparse
from collections import defaultdict
import json, csv, re
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[2]
def read(p):
    return Path(p).read_text(encoding='utf-8-sig')
def load(p):
    return json.loads(read(p))
def packed(obj):
    return json.dumps(obj, sort_keys=True, separators=(',',':')) if obj else ''
BF = ROOT/'outputs/bf30/20261202_172036_647e6e'
RSI = ROOT/'outputs/bf_rsi30'
def field_rows():
    base = load(BF/'manifest.json')
    prior = {job['id']:job for job in base['jobs']}
    for folder,name in [(BF,'BF30'),(RSI,'BF_RSI')]:
        m = base if folder == BF else load(folder/'manifest.json')
        jobs = m.get('jobs') or [j for c in m['cycles'] for j in c['trials'].values()]
        jobs = sorted(jobs,key=lambda j:j['finished_utc'])
        libs = {l.parent.name:load(l) for l in (folder/'skills').glob('*/library.json')}
        known = defaultdict(dict)
        for job in jobs:
            task=job['task']
            family=task.split('/')[0]
            jid=job['id']
            arm=job.get('arm','online')
            for rev in job['revisions']:
                idx = rev['index']
                loc=folder/'designs'/jid/'requests'/str(idx)/'request.json'
                body = load(loc)
                prompt = body['messages'][-1]['content']
                if name=='BF30':
                    split = prompt.partition('\nAPPLICABLE SKILL GUIDANCE\n')
                    selected = json.loads(split[2]) if split[1] else []
                else:
                    selected = json.loads(prompt.rsplit('\n',1)[-1])['selected_skills']
                assert rev['retrieved_skills']==selected, loc
                origin, same, matches = [],[],[]
                code=packed(rev.get('program'))
                for sk in selected:
                    lib=libs[family]
                    record=lib['skills'][sk['id']]['versions'][sk['version']-1]
                    definition=record['definition']
                    assert len(definition)==5 and all(sk[k]==v for k,v in definition.items()), loc
                    pair=lib['pairs'][record['source_pair']]
                    src=PureWindowsPath(pair['source'])
                    assert src.parent.parent.name==BF.name,src
                    source_job=prior[src.name]
                    original=source_job['task']
                    assert source_job['finished_utc']<job['finished_utc'], (jid,src.name)
                    key=f"{sk['id']}.v{sk['version']}={original}/{src.name}/r{pair['passing']}"
                    origin.append(key)
                    if original==task:
                        same.append(key)
                        previous=source_job['revisions'][pair['passing']]
                        if code and packed(previous.get('program'))==code:
                            matches.append(key)
                yield dict(campaign=name,arm=arm,job=jid,task=task,revision=idx,
                           stage='repair' if idx else 'initial',skill_count=len(selected),
                           same_task_count=len(same),skill_sources='|'.join(origin),
                           same_task_sources='|'.join(same),has_program=int(bool(code)),
                           identical_to_skill_source='|'.join(matches),
                           identical_to_earlier_job=known[task].get(code,''),
                           request=loc.relative_to(ROOT).as_posix())
            for rev in job['revisions']:
                code=packed(rev.get('program'))
                if code:
                    known[task].setdefault(code,f"{jid}/r{rev['index']}")

def plan_key(folder, rev):
    """Ordered commands plus controls. Ignore explanations and metadata."""
    p = folder/'revisions'/f'r{rev:02}'/'design.json'
    if not p.is_file():
        return ''
    d=load(p)
    def clean(x):
        if isinstance(x,dict):
            return {k:clean(v) for k,v in x.items() if k not in ('note','summary','checks','expected_parts','motion_action','skill_use')}
        if isinstance(x,list):
            return list(map(clean,x))
        return x
    if not (d.get('operations') or d.get('components')):
        return ''
    return packed({k:clean(d[k]) for k in ('operations','components','assembly_operations','control_config','control_sequence') if k in d})

def source_folder(s):
    parts=PureWindowsPath(s).parts
    relative=parts[parts.index('outputs'):]
    assert '..' not in relative
    return ROOT.joinpath(*relative)

BA = ROOT/'outputs/buildarena_observer/rsi'
def arena_rows():
    table=read(BA/'skill_leakage_audit.md').split('## Request index')[-1]
    for line in table.splitlines():
        if '/request.json]' not in line:
            continue
        _, task, model, req, item, previous, _ = [s.strip() for s in line.split('|')]
        loc=BA/re.search(r'\]\((.+?request.json)\)',req)[1]
        d=next(p for p in loc.parents if p.name.startswith('design_'))
        lib=load(d.parent/'library.json')
        idx=0 if 'initial_generation' in loc.parts else int(re.search(r'review_(\d+)',str(loc))[1])
        expected=re.findall(r'(S\d+) v(\d+)',item)
        u=load(loc)['messages'][-1]['content']
        content=u if isinstance(u,str) else '\n'.join(t['text']for t in u if 'text' in t)
        selected=[]
        content=content.partition("Previously observed skills, ordered by relevance.")[2]
        for marker in re.finditer(r'\{\s*"id"\s*:\s*"S\d+"\s*,\s*"version"\s*:',content):
            selected.append(json.JSONDecoder().raw_decode(content[marker.start():])[0])
        assert [(sk['id'],str(sk['version'])) for sk in selected]==expected,(loc,expected,[s['id'] for s in selected])
        origin,same,matches=[],[],[]
        code=plan_key(d,idx)
        for sk in selected:
            rec=lib['skills'][sk['id']]['versions'][sk['version']-1]
            assert len(rec['definition'])==5 and all(sk[k]==v for k,v in rec['definition'].items()),loc
            pair=lib['pairs'][rec['source_pair']]
            src=source_folder(pair['source'])
            key=f"{sk['id']}.v{sk['version']}={task}/{pair['level']}:{src.relative_to(ROOT).as_posix()}/r{pair['passing']}"
            origin.append(key)
            if pair['level']=='hard':
                m=load(src/'manifest.json')
                assert m['category'].lower()==task.lower() and m['level']=='hard'
                source=plan_key(src,pair['passing'])
                assert source,src
                same.append(key)
                if code and source==code:
                    matches.append(key)
        assert len(same)==int(previous),loc
        yield dict(campaign='BA_L3',arm=model,job=d.name,task=task.lower()+'/hard',revision=idx,
                   stage='repair' if idx else 'initial',skill_count=len(selected),same_task_count=len(same),
                   skill_sources='|'.join(origin),same_task_sources='|'.join(same),
                   has_program=int(bool(code)),identical_to_skill_source='|'.join(matches),identical_to_earlier_job='',
                   request=loc.relative_to(ROOT).as_posix())

def audit():
    rows=[*arena_rows(),*field_rows()]
    assert len(rows)==len(set(r['request'] for r in rows))==883
    groups=defaultdict(list)
    byjob=defaultdict(list)
    for row in rows:
        path=Path(row['request'])
        jobdir=next(p for p in path.parents if p.name==row['job'])
        byjob[jobdir].append(row)
        groups[row['campaign'],row['stage']].append(row)
    for attempts in byjob.values():
        seen=False
        for row in sorted(attempts,key=lambda r:r['revision']):
            seen=seen or bool(row['same_task_count'])
            row['same_task_in_this_or_prior_request']=int(seen)
    for identifier,reqs in groups.items():
        print(*identifier, 'requests',len(reqs),'any/same/through/available-exposed/matched/previous',
              sum(r['skill_count']>0 for r in reqs), sum(r['same_task_count']>0 for r in reqs),
              sum(r['same_task_in_this_or_prior_request'] for r in reqs),
              sum(r['has_program'] and r['same_task_count']>0 for r in reqs),
              sum(bool(r['identical_to_skill_source']) for r in reqs),
              sum(bool(r['identical_to_earlier_job']) for r in reqs) if identifier[0]!='BA_L3' else 'n/a')
    return rows

def main():
    if not __debug__:
        raise RuntimeError("Use Python with assertions enabled to validate the archive.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, help="Write a new per-request CSV. Existing files are preserved.")
    args=parser.parse_args()
    rows=audit()
    if args.csv:
        with args.csv.open('x',encoding='utf-8',newline='') as out:
            writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)

if __name__=='__main__':
    main()
