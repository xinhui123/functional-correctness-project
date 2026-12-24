"""Learn and audit a two-step search-updater lineage using earlier physical data.

This module never reads prospective outcome data. Generation zero starts with
the same evidence program for all lineages. Each successor is serialized and
loaded before it becomes the actor. Unqualified lineages are research-only.
"""
from collections import Counter,defaultdict
import csv
from functools import lru_cache
import json
import math
from pathlib import Path
import random
from statistics import mean

import recursive_policy as pol
from recursive_trials import LAB,DOC,HISTORY,ROOT,FAST,WIDTH,stable_seed,read,frozen,sha,csv_text,write
from rsi_improver import digest

SEEDS=(81317,81318,81319,81320,81321)
PROBES=(('lift_hard',),('support_hard','movement'))
CHECKS=(('lift_medium',),('support_other','transport'))
HIST=LAB/'development'


def ledger(name):
    with (HISTORY/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def clip(x):
    return max(0.,min(float(x),1.))


def dataset():
    data=defaultdict(list)
    b={r['receipt']:r for r in ledger('trials')}
    f={r['receipt']:r for r in ledger('field')}
    routes={(r['group'],r['slot']):r for r in ledger('transport')}
    checked={r['receipt']:r for r in ledger('recheck') if r['verified']=='True'}
    plans={}
    for entry in ledger('overlap'):
        if any(entry[k] for k in ('archive','sol','first_in_setting','first_elsewhere')):
            continue
        key=entry['setting']
        if key=='lift_soft' or ('/' in key and key not in ['car/car_level'+str(i) for i in range(1,5)]):
            continue
        name=entry['receipt']
        folder=(ROOT/name).parents[1]
        if folder not in plans:
            plans[folder]=read(folder/'plan.json')
        plan=plans[folder]
        if name in b:
            trial=b[name]
            item=next(x for x in plan['entries'] if x['slot']==trial['slot'])
            params=item['params']
            blueprint=item['prepared_sha256']
            action=trial['group']
            if not key.startswith('car/') and trial['tracking_seed']!='20261222':
                raise ValueError('Mismatched tracker')
            y=float(trial['raw'])
            ok=int(bool(trial['eligible']))
        else:
            trial=f[name]
            item=plan['entries'][int(trial['trial'])]
            params=item['params']['values']
            blueprint=item['sha']
            action=trial['series']
            y=float(trial['score'])
            ok=0
        if checked[name]['blueprint']!=blueprint or entry['geometry']!=item['geometry']:
            raise ValueError('Unverified development input '+name)
        if key.startswith('car/'):
            family='movement'
            domain=family
            level=int(key[-1])
            # Movement is score-only. Its auxiliary target is never a game win.
            ok=int(y>=40.)
            q=clip(y/120)
        else:
            family,level=key.split('_')
            domain=key
            if family=='support':
                if level!='hard':
                    domain='support_other'
                q=ok*clip(y/1500)
            elif family=='transport':
                domain=family
                vehicle=routes[action,trial['slot']]
                ok=int(ok and trial['route_complete']=='True' and float(vehicle['final_error'])<=2)
                q=clip(float(trial['route_progress'] or 0.)) if trial['eligible'] else 0.
            elif family=='lift':
                q=ok*clip(y/15000)
            else:
                raise ValueError('Unknown domain')
        data[domain].append(dict(receipt=name,geometry=entry['geometry'],blueprint=blueprint,
            family=family,level=level,params=params,parts=int(trial['parts']),ok=ok,quality=q))
    allkeys=[r['geometry'] for v in data.values() for r in v]
    if len(allkeys)!=len(set(allkeys)) or set(data)!=set(sum(PROBES+CHECKS,())):
        raise ValueError('Improper development partition')
    return dict(data)


def split(data,seed):
    """Whole historical geometries are unique. A domain has only one role."""
    result={}
    for domain,rows in data.items():
        clone=sorted(rows,key=lambda q:q['geometry'])
        rng=random.Random(stable_seed(domain+'-'+str(seed)))
        rng.shuffle(clone)
        result[domain]=[clone[i:i+WIDTH] for i in range(0,len(clone)-WIDTH+1,WIDTH)]
        if len(result[domain])<5:
            raise ValueError('Not enough complete blocks for '+domain)
    return result


def episodes(blocks):
    """Withhold one entire eight-input block. Give each actor the same four preceding blocks."""
    @lru_cache(maxsize=None)
    def measured(indices,test):
        orders=pol.rankings([blocks[i] for i in indices],blocks[test])
        return {k:pol.outcomes(blocks[test],v) for k,v in orders.items()}
    out=[]
    for i in range(len(blocks)):
        train=sorted((i-j)%len(blocks) for j in range(1,5))
        evidence={k:[] for k in pol.MODELS}
        for j in train:
            folds=measured(tuple(t for t in train if t!=j),j)
            for model in pol.MODELS:
                evidence[model].append(folds[model])
        query=measured(tuple(train),i)
        out.append(dict(block=i,calibration=train,probes=evidence,query=query))
    return out


def apply(actor,episode):
    selected,_=pol.select(actor,episode['probes'])
    return episode['query'][selected],selected


def probe(actor,sets,domains):
    raw=[]
    picked=[]
    for key in domains:
        for episode in sets[key]:
            score,name=apply(actor,episode)
            raw.append(score)
            picked.append(name)
    return raw,picked


def judge(actor,child,sets,domains):
    data={}
    for d in domains:
        a,ap=probe(actor,sets,[d])
        b,bp=probe(child,sets,[d])
        gain=mean(r[2]-l[2] for l,r in zip(a,b))
        data[d]=dict(n=len(a),old=mean(v[2] for v in a),new=mean(v[2] for v in b),
                     paired_gain=gain,changed=sum(x!=y for x,y in zip(ap,bp)))
    gains=[r['paired_gain'] for r in data.values()]
    # Declared diagnostic gate. No substitution of shadow children in the accepted branch.
    return dict(checks=data,accepted=bool(min(gains)>=0 and mean(gains)>=.01))


def lineage(seed,data):
    dest=HIST/str(seed)
    dest.mkdir(parents=True,exist_ok=True)
    blocks=split(data,seed)
    frozen(dest/'split.json',{k:[[r['receipt'] for r in group] for group in b] for k,b in blocks.items()})
    sets={k:episodes(v) for k,v in blocks.items()}
    frozen(dest/'episodes.json',sets)
    start=pol.init()
    frozen(dest/'M0.json',start)
    history=[]
    approved=True
    for idx,(sources,check) in enumerate(zip(PROBES,CHECKS),1):
        actor=read(dest/('M%d.json'%(idx-1)))
        pol.validate(actor)
        if idx>1 and history[-1]['candidate_sha256']!=digest(actor):
            raise ValueError('Stale successor')
        table={}
        chosen={}
        for op,candidate in pol.edits(actor):
            table[op],chosen[op]=probe(candidate,sets,sources)
        report={}
        def qualify(parent,child):
            report.update(judge(parent,child,sets,check))
            return report['accepted']
        candidate,log=pol.propose_edit(actor,table,qualify)
        log.update(round=idx,probes=sources,independent_domains=check,
                   scores=table,builders=chosen,qualification=report,actor_in_shadow=not approved)
        if idx==2:
            choice,ablation=pol.ablate(start,actor,table)
            if ablation['evidence']!=log['evidence']:
                raise ValueError('Counterfactual changed evidence')
            log.update(ablation=ablation,changed_nomination=choice!=log['selected_cases'][0],
                       changed_ranking=ablation['ranking']!=log['ranking'])
            frozen(dest/'disabled.json',dict(pol.edits(actor))[choice])
        approved=approved and report['accepted']
        log['qualified_lineage']=approved
        frozen(dest/('M%d.json'%idx),candidate)
        # Normalize tuples in the probe and ranking logs before checking an existing run.
        frozen(dest/('edit%d.json'%idx),json.loads(json.dumps(log,allow_nan=False)))
        history.append(log)
    # Fixed updater may use the entire archived probe budget to pick a global builder as well.
    direct={k:[ep['query'][k] for domains in PROBES for d in domains for ep in sets[d]] for k in pol.MODELS}
    fixed,decision=pol.select(start,direct)
    frozen(dest/'fixed.json',dict(model=fixed,decision=decision))
    return [dict(seed=seed,step=r['round'],parent=r['operations'],actor=r['actor_sha256'],
                 child=r['child'],child_hash=r['candidate_sha256'],selected=r['selected_cases'][0],
                 candidates=len(r['scores']),probe_blocks=len(next(iter(r['scores'].values()))),
                 qualification=r['outcome'],qualified_lineage=r['qualified_lineage'],
                 average_gain=mean(v['paired_gain'] for v in r['qualification']['checks'].values()),
                 changed_nomination=r.get('changed_nomination'),
                 disabled_choice=(r.get('ablation',{}).get('selected_cases') or [''])[0],
                 fixed=fixed) for r in history]


def run():
    data=dataset()
    HIST.mkdir(exist_ok=True)
    frozen(HIST/'evidence.json',data)
    print('Unique development records',sum(map(len,data.values())),{k:len(v) for k,v in data.items()},flush=True)
    results=[]
    for seed in SEEDS:
        rows=lineage(seed,data)
        results.extend(rows)
        print(seed,[(r['selected'],r['qualification'],round(r['average_gain'],3),r['disabled_choice']) for r in rows],flush=True)
    write(DOC/'lineages.csv',csv_text(results))


if __name__=='__main__':
    run()
