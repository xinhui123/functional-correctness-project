"""Secondary hard vs soft selection test on fresh, still-unlaunched pool subsets."""
from collections import Counter
from datetime import datetime
from itertools import product
import argparse
import math
from pathlib import Path
from statistics import mean
import json

import recursive_experiment as x
import recursive_policy as p
import recursive_lineage as h
import recursive_results as results
from recursive_trials import (LAB, DOC, ROOT, read, sha, write, csv_text, WIDTH, ALLOWED, frozen)
from rsi_improver import digest

SIDECAR=LAB/'vote'
SPEC=DOC/'vote_protocol.md'
LOCK=SIDECAR/'commit.json'
BLOCKS=tuple(range(6,12))
ACTORS=('M0','M1','M2','disabled')
MODELS=p.MODELS
CONTROLS=('equal','single_M0','single_M2')
METHODS=ACTORS+CONTROLS


def weights(actor,evidence):
    if tuple(evidence)!=MODELS:
        raise ValueError('Ranker table changed')
    if actor is None:
        return dict.fromkeys(MODELS,1/len(MODELS))
    _,t=p.select(actor,evidence)
    merits=dict(t['ranking'])
    hi,lo=max(merits.values()),min(merits.values())
    base={k:math.exp(4*(merits[k]-hi)/(hi-lo)) if hi>lo else 1. for k in MODELS}
    z=math.fsum(base.values())
    return {k:v/z for k,v in base.items()}


def vote(w,orders):
    if set(w)!=set(MODELS) or set(orders)!=set(MODELS) or any(
        sorted(o)!=list(range(WIDTH)) for o in orders.values()):
        raise ValueError('Bad order table')
    if not math.isclose(math.fsum(w.values()),1.) or min(w.values())<0:
        raise ValueError('Bad vote')
    def value(i):
        return round(math.fsum(w[k]*orders[k].index(i) for k in MODELS),12),i
    return sorted(range(WIDTH),key=value)


def blind(pool):
    return [{k:r[k] for k in ('family','level','geometry','params','parts')} for r in pool]


def historical(seed,records):
    source=h.HIST/str(seed)
    split=read(source/'split.json')
    saved=read(source/'episodes.json')
    sets={}
    for key,blocks in split.items():
        pool=[[records[path] for path in b] for b in blocks]
        subsets=[]
        for episode in saved[key]:
            i=episode['block']
            if i in episode['calibration']:
                raise ValueError('Target in training')
            groups=[pool[j] for j in episode['calibration']]
            orders=p.rankings(groups,blind(pool[i]))
            if any(p.outcomes(pool[i],orders[k])!=episode['query'][k] for k in MODELS):
                raise ValueError('Historical order mismatch')
            subsets.append((episode['probes'],orders,pool[i]))
        sets[key]=subsets
    return sets


def run_on(actor,episodes):
    outputs=[]
    for evidence,orders,pool in episodes:
        indices=vote(weights(actor,evidence),orders)
        outputs.append(p.outcomes(pool,indices))
    return outputs


def judge(old,new,sets,domains):
    checks={}
    for d in domains:
        before=run_on(old,sets[d])
        after=run_on(new,sets[d])
        diff=mean(b[2]-a[2] for a,b in zip(before,after))
        checks[d]=dict(blocks=len(before),old=mean(r[2] for r in before),
                       new=mean(r[2] for r in after),change=diff)
    gains=[v['change'] for v in checks.values()]
    return dict(checks=checks,accepted=bool(min(gains)>=0 and mean(gains)>=.01))


def develop(seed,records):
    sets=historical(seed,records)
    branch=SIDECAR/str(seed)
    branch.mkdir(exist_ok=True,parents=True)
    frozen(branch/'M0.json',p.init())
    history=[]
    qualified=True
    for step in (1,2):
        actor=read(branch/f'M{step-1}.json')
        if step==2 and digest(actor)!=history[-1]['candidate_sha256']:
            raise ValueError('Reloaded actor mismatch')
        cases=[item for domain in h.PROBES[step-1] for item in sets[domain]]
        table={name:run_on(child,cases) for name,child in p.edits(actor)}
        checks={}
        def qualify(parent,candidate):
            checks.update(judge(parent,candidate,sets,h.CHECKS[step-1]))
            return checks['accepted']
        child,info=p.propose_edit(actor,table,qualify)
        info.update(step=step,qualification=checks,shadow_actor=not qualified,scores=table)
        if step==2:
            name,trace=p.ablate(p.init(),actor,table)
            if trace['evidence']!=info['evidence']:
                raise ValueError('Different counterfactual evidence')
            alternative=dict(p.edits(actor))[name]
            info.update(disabled=trace,changed=name!=info['selected_cases'][0])
            frozen(branch/'disabled.json',alternative)
        qualified=qualified and checks['accepted']
        info['qualified_lineage']=qualified
        frozen(branch/f'M{step}.json',child)
        frozen(branch/f'edit{step}.json',info)
        history.append(info)
    return history


def selections(family,seed):
    branch=SIDECAR/str(seed)
    doc=read(x.decision_path(family))
    if doc['family']!=family:
        raise ValueError('Wrong family')
    evidence=doc['learning']['evidence']
    w={k:weights(read(branch/(k+'.json')),evidence) for k in ACTORS}
    w['equal']=weights(None,evidence)
    orders={}
    for i in BLOCKS:
        pool=x.roster(family,i)
        original=doc['blocks'][str(i)]
        if digest(pool)!=original['roster']:
            raise ValueError('Wrong pool')
        rankers=p.rankings(doc['calibration'],blind(pool))
        block={k:vote(v,rankers) for k,v in w.items()}
        primary=original['orders'][str(seed)]
        block.update(single_M0=primary['M0'],single_M2=primary['M2'])
        orders[str(i)]=block
    return dict(weights=w,orders=orders)


def unstarted():
    for f,i in product(ALLOWED,BLOCKS):
        for row in x.roster(f,i):
            if read(ROOT/row['receipt'])['status']!='prepared':
                raise ValueError('Secondary comparison must precede all protected measurements')


def files():
    paths=[x.ANCHOR,LAB/'release.json',SPEC,Path(__file__),Path(results.__file__)]
    paths.extend(x.decision_path(f) for f in ALLOWED)
    paths.extend(SIDECAR/str(s)/(n+'.json') for s in h.SEEDS for n in ACTORS+('edit1','edit2'))
    return {q.resolve().relative_to(ROOT).as_posix():sha(q) for q in paths}


def seal():
    unstarted()
    if read(x.ANCHOR)['files']!=x.files():
        raise ValueError('Original contract changed')
    records={v['receipt']:v for rows in read(h.HIST/'evidence.json').values() for v in rows}
    choices={}
    for seed in h.SEEDS:
        events=develop(seed,records)
        choices[str(seed)]={fam:selections(fam,seed) for fam in ALLOWED}
        print(seed,[(ev['child'],ev['outcome'],ev.get('changed')) for ev in events],flush=True)
    sources=files()
    unstarted()
    payload=dict(time=read(LOCK)['time'] if LOCK.exists() else x.m.native.now(),files=sources,
                 orders=choices,blocks=BLOCKS,primary=h.SEEDS[0])
    print('Vote lock',x.locked(LOCK,payload),flush=True)


def report():
    lock=read(LOCK)
    if files()!=lock['files'] or tuple(lock['blocks'])!=BLOCKS or read(DOC/'audit.json')['release']!=sha(LAB/'release.json'):
        raise ValueError('No verifiable lock or primary scores')
    groups={}
    for f,i in product(ALLOWED,BLOCKS):
        groups[f,i]=[x.calibration_input(r) for r in x.roster(f,i)]
        if any(datetime.fromisoformat(r['when'])<=datetime.fromisoformat(lock['time']) for r in groups[f,i]):
            raise ValueError('Late lock')
    rows,edits,summaries,pairs=[],[],[],[]
    for seed in h.SEEDS:
        for step in (1,2):
            ev=read(SIDECAR/str(seed)/f'edit{step}.json')
            edits.append(dict(seed=seed,step=step,actor=ev['operations'],proposal=ev['child'],
                              qualification=ev['outcome'],qualified_lineage=ev['qualified_lineage'],
                              disabled_choice=(ev.get('disabled',{}).get('selected_cases') or [''])[0],
                              changed=ev.get('changed'),checks=json.dumps(ev['qualification']['checks'])))
        for family in ALLOWED:
            choice=lock['orders'][str(seed)][family]
            if digest(choice)!=digest(selections(family,seed)):
                raise ValueError('Different choices on replay')
            for i in BLOCKS:
                for method,order in choice['orders'][str(i)].items():
                    pool=groups[family,i]
                    for k in (1,2,4):
                        rows.append(dict(seed=seed,family=family,k=k,method=method,level=pool[0]['level'],block=i,
                                         **results.prefix(pool,order,k)))
        for k,domain in product((1,2,4),('both',*ALLOWED)):
            matching=[r for r in rows if r['k']==k and r['seed']==seed and (domain=='both' or r['family']==domain)]
            by={m:[r for r in matching if r['method']==m] for m in METHODS}
            for m,data in by.items():
                summaries.append(dict(seed=seed,k=k,domain=domain,method=m,solved=sum(r['solved'] for r in data),
                                      count=len(data),mean_best=mean(r['best'] for r in data) if domain!='both' else ''))
            for lhs,rhs in [('M2','M0'),('M1','M0'),('M2','M1'),('M2','disabled'),('M2','single_M2'),('M2','equal')]:
                pairs.append(dict(seed=seed,k=k,domain=domain,challenger=lhs,base=rhs,
                                  **results.paired(by[lhs],by[rhs])))
    for name,table in [('vote_choices',rows),('vote_edits',edits),('vote_scores',summaries),('vote_paired',pairs)]:
        write(DOC/(name+'.csv'),csv_text(table))
    print([r for r in pairs if r['seed']==h.SEEDS[0] and r['domain']=='both' and r['k']==2][:3])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['seal','report'])
    if cli.parse_args().action=='seal':
        seal()
    else:
        report()
