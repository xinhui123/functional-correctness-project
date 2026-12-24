"""Exploratory capacity audit. Establish all predictions before opening deployment.

This sidecar never changes the primary decisions. Its oracle statistics estimate
headroom, not an achievable performance claim or grounds for promotion.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime
from itertools import combinations, product
from statistics import mean
from pathlib import Path
import json

import recursive_policy as pol
import recursive_experiment as exp
from recursive_trials import LAB, DOC, ROOT, read, sha, write, csv_text, ALLOWED, WIDTH
from rsi_improver import digest

LOCK=LAB/'capacity.json'
DETAIL=DOC/'capacity_protocol.md'


def actors():
    base=pol.init()
    for values in product(*pol.OPS.values()):
        t=deepcopy(base)
        distance=0
        for key,op in zip(pol.OPS,values):
            distance+=int(op!=base['nodes'][key]['op'])
            t['nodes'][key]['op']=op
        yield distance,t


def decisions(evidence):
    out=[]
    for distance,actor in actors():
        model,detail=pol.select(actor,evidence)
        top=detail['ranking'][0][1]
        tied=[name for name,merit in detail['ranking'] if merit==top]
        out.append(dict(program=pol.signature(actor),distance=distance,model=model,tied=tied))
    return out


def build(family):
    doc=read(exp.decision_path(family))
    groups=doc['calibration']
    if doc['contract']!=sha(exp.ANCHOR) or digest(exp.policies(groups))!=digest(doc['learning']):
        raise ValueError('Changed source')
    programs=decisions(doc['learning']['evidence'])
    if len(programs)!=216 or len(set(r['program'] for r in programs))!=216:
        raise ValueError('Incomplete graph')
    baseline=doc['learning']['selection'][str(exp.SEEDS[0])]['models']['M0']
    if programs[0]['model']!=baseline or programs[0]['distance']!=0:
        raise ValueError('Changed reference policy')
    ranks={}
    for i in range(4,12):
        pool=exp.roster(family,i)
        if doc['blocks'][str(i)]['roster']!=digest(pool):
            raise ValueError('Uncommitted roster')
        table=pol.rankings(groups,pool)
        if any(sorted(p)!=list(range(WIDTH)) for p in table.values()):
            raise ValueError('Incomplete ranking')
        ranks[str(i)]=table
    return dict(programs=programs,baseline=baseline,orders=ranks,decision=sha(exp.decision_path(family)))


def sets(table,name,k):
    return tuple(tuple(sorted(table['orders'][str(i)][name][:k])) for i in range(4,12))


def seal():
    if (LAB/'release.json').exists():
        raise ValueError('Capacity experiment must precede primary release')
    if exp.files()!=read(exp.ANCHOR)['files']:
        raise ValueError('Original contract changed')
    for fam in ALLOWED:
        for i in range(4,12):
            for r in exp.roster(fam,i):
                if read(ROOT/r['receipt'])['status']!='prepared':
                    raise ValueError('Deployment already began')
    info={fam:build(fam) for fam in ALLOWED}
    u=exp.locked(LOCK,dict(domains=info,contract=sha(exp.ANCHOR),analysis=sha(Path(__file__)),
                          protocol=sha(DETAIL),time=read(LOCK)['time'] if LOCK.exists() else exp.m.native.now()))
    print('Capacity hash',u,flush=True)
    for fam,t in info.items():
        print(fam,Counter(r['model'] for r in t['programs']),
              'unique first-two allocations',len({sets(t,r['model'],2) for r in t['programs']}),
              'M0 tie',t['programs'][0]['tied'])


def summarize(values):
    return mean(a for a,b in values),mean(b for a,b in values)


def exam(tables,pools,k):
    def outcome(pool,indices):
        return (max(pool[j]['ok'] for j in indices),max(pool[j]['eligible_value'] for j in indices))
    stats={}
    for name in pol.MODELS:
        selected=sets(tables,name,k)
        v=[outcome(pool,picks) for pool,picks in zip(pools,selected)]
        stats[name]=summarize(v)
    random=[]
    for pool in pools:
        random.append(summarize([outcome(pool,p) for p in combinations(range(WIDTH),k)]))
    stats['expected_random']=summarize(random)
    stats['pool_ceiling']=summarize([outcome(pool,range(WIDTH)) for pool in pools])
    return stats


def scope(table,stats,k):
    programs=table['programs']
    fixed=table['baseline']
    for distance in range(5):
        current=[a for a in programs if a['distance']<=distance]
        if distance==4:
            names=set(pol.MODELS)
            label='ranker menu'
            ties=names
        else:
            names={a['model'] for a in current}
            label=f'{distance} edits'
            ties={name for a in current for name in a['tied']}
        def best(options,i):
            return max(stats[n][i] for n in options)
        yield dict(scope=label,programs=len(current) if distance<4 else '',rankers=len(names),tied_rankers=len(ties),
                   distinct_allocations=len({sets(table,n,k) for n in names}),
                   models=' '.join(sorted(names)),m0_success=stats[fixed][0],m0_value=stats[fixed][1],
                   success_bound=best(names,0),value_bound=best(names,1),
                   any_tie_success_bound=best(ties,0),any_tie_value_bound=best(ties,1))


def report():
    log=read(LOCK)
    release=read(LAB/'release.json')
    if datetime.fromisoformat(log['time'])>=datetime.fromisoformat(release['time']):
        raise ValueError('Late capacity table')
    if (log['analysis']!=sha(Path(__file__)) or log['protocol']!=sha(DETAIL)
            or log['contract']!=release['contract'] or sha(exp.ANCHOR)!=release['contract']):
        raise ValueError('Analysis changed')
    if read(DOC/'audit.json')['release']!=sha(LAB/'release.json'):
        raise ValueError('Missing matching primary audit')
    programs,results,summary=[],[],[]
    for fam,t in log['domains'].items():
        if t!=build(fam) or release['decisions'][fam]!=t['decision']:
            raise ValueError('Predictions changed')
        pools=[[exp.calibration_input(r) for r in exp.roster(fam,i)] for i in range(4,12)]
        for a in t['programs']:
            programs.append(dict(family=fam,program=a['program'],distance=a['distance'],selected=a['model'],
                                 first_place_ties=' '.join(a['tied'])))
        for k in (1,2,4):
            stats=exam(t,pools,k)
            for name,(rate,score) in stats.items():
                results.append(dict(family=fam,k=k,ranker=name,solved_rate=rate,mean_best=score))
            summary.extend(dict(family=fam,k=k,**r) for r in scope(t,stats,k))
    for name,arr in [('capacity',summary),('predictions',results),('operators',programs)]:
        write(DOC/(name+'.csv'),csv_text(arr))
    for row in summary:
        if row['k']==2 and row['scope'] in ('2 edits','ranker menu'):
            print(row)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['seal','report'])
    if cli.parse_args().action=='seal':
        seal()
    else:
        report()
