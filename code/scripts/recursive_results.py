"""Replay prospective orders and rescore their raw telemetry. Never launches a game."""
import argparse
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
from statistics import mean

import recursive_experiment as x
from recursive_trials import DOC, ROOT, LAB, WIDTH, ALLOWED, LEVELS, read, sha, write, csv_text
from recursive_lineage import HIST, SEEDS
from rsi_improver import digest


METHODS=('uniform','mechanical','direct_reuse','fixed_ridge','history_fixed','M0','M1','M2','disabled')
PAIRS=(('M2','M0'),('M1','M0'),('M2','M1'),('M2','disabled'),
       ('M2','history_fixed'),('M2','fixed_ridge'),('M2','mechanical'),('M2','uniform'),('M2','direct_reuse'))
BUDGETS=(1,2,4,8)


def checked(value,message):
    if not value:
        raise ValueError(message)


def timestamp(t):
    v=datetime.fromisoformat(t)
    checked(v.tzinfo is not None,'No timezone')
    return v


def rescore(family,i,raw=True):
    pool=x.roster(family,i)
    group=[]
    for row in pool:
        v=x.calibration_input(row,raw)
        rec=read(ROOT/row['receipt'])
        job=rec['job']
        checked(timestamp(v['when'])<timestamp(v['finished']),'Trial chronology')
        checked(int(job['parts'])==row['parts'],'Part count mismatch')
        if family=='lift':
            observed=job['scene_proof']['observed']
            checked(x.m.scenes.matches(observed,x.m.scenes.target('barren_expanse')),'Wrong scene')
        else:
            result=read(Path(job['capture_dir'])/'outcome.json')
            checked(result['complete'] and bool(result['won'])==bool(v['ok']),'Incomplete native outcome')
        group.append(v)
    return group


def verify_history():
    import recursive_lineage as history
    import recursive_policy as p
    data=read(HIST/'evidence.json')
    checked(data==history.dataset(),'Archived development set changed')
    log=[]
    for seed in SEEDS:
        d=HIST/str(seed)
        episodes=read(d/'episodes.json')
        actor=p.init()
        for step in (1,2):
            event=read(d/('edit%d.json'%step))
            checked(actor==read(d/('M%d.json'%(step-1))),'Wrong actor')
            checked(digest(actor)==event['actor_sha256']==event['target_sha256'],'Nomination mismatch')
            evidence={key:history.probe(a,episodes,event['probes'])[0] for key,a in p.edits(actor)}
            checked(evidence==event['scores'],'Incorrect evidence')
            checks={}
            def qualify(old,new):
                checks.update(history.judge(old,new,episodes,event['independent_domains']))
                return checks['accepted']
            child,trace=p.propose_edit(actor,evidence,qualify)
            checked(child==read(d/('M%d.json'%step)) and checks==event['qualification'],'Wrong successor')
            for field in ('actor_sha256','candidate_sha256','retained','selected_cases','outcome',
                          'ranking','evidence','executed_nodes'):
                checked(trace[field]==event[field],field+' changed')
            if step==2:
                name,ablation=p.ablate(p.init(),actor,evidence)
                checked(event['ablation']==ablation and ablation['evidence']==trace['evidence'],'Disabled control')
                checked(dict(p.edits(actor))[name]==read(d/'disabled.json'),'Disabled successor')
            for domain,entry in checks['checks'].items():
                log.append(dict(seed=seed,step=step,choice=trace['selected_cases'][0],
                                status=trace['outcome'],domain=domain,**entry))
            actor=child
    return log


def audit():
    x.check.m.native.bootstrap_core()
    release=read(LAB/'release.json')
    lock=read(x.ANCHOR)
    checked(sha(x.ANCHOR)==release['contract'] and lock['files']==x.files(),'Changed contract')
    checked(tuple(lock['seeds'])==SEEDS and lock['primary']==SEEDS[0] and
            lock['primary_pair']==['M2','M0'] and lock['primary_k']==2,'Primary analysis changed')
    opened=timestamp(release['time'])
    seen=x.archive()
    unique=set()
    observations={}
    docs={}
    for family in ALLOWED:
        decision=x.decision_path(family)
        doc=docs[family]=read(decision)
        checked(sha(decision)==release['decisions'][family],'Unapproved selection')
        time=timestamp(doc['time'])
        checked(timestamp(lock['created'])<=time<=opened,'Order not locked before release')
        for i in range(12):
            if i>=4:
                x.verify_commit(family,i,x.roster(family,i))
            pool=observations[family,i]=rescore(family,i)
            for row in pool:
                checked(row['geometry'] not in seen,'Duplicate or archived geometry')
                seen.add(row['geometry'])
                checked(row['blueprint'] not in unique,'Duplicate blueprint')
                unique.add(row['blueprint'])
                if i<4:
                    checked(timestamp(row['finished'])<=time,'Calibration completed after selection')
                else:
                    checked(timestamp(row['when'])>opened,'Query measured early')
            print('Rechecked',family,i,len(pool),flush=True)
        groups=[observations[family,i] for i in range(4)]
        checked(doc['calibration']==groups,'Calibration changed')
        learning=x.policies(groups)
        checked(digest(learning)==digest(doc['learning']),'Acquisition replay differs')
        for i in range(4,12):
            orders=x.order_block(groups,x.roster(family,i),learning['selection'])
            checked(doc['blocks'][str(i)]['orders']==orders,'Ranking replay differs')
    records=[r for group in observations.values() for r in group]
    checked(len(records)==192 and len({r['receipt'] for r in records})==192,'Expected 192 measurements')
    ordered=sorted(records,key=lambda r:r['when'])
    checked(all(timestamp(a['finished'])<=timestamp(b['when']) for a,b in zip(ordered,ordered[1:])),
            'Unexpected concurrent simulations')
    checks=verify_history()
    return observations,docs,checks


def prefix(pool,order,k):
    if sorted(order)!=list(range(len(pool))) or not 1<=k<=len(order):
        raise ValueError('Invalid ordered pool or budget')
    attempts=[pool[idx] for idx in order[:k]]
    wins=[r for r in attempts if r['ok']]
    best=max(wins,key=lambda r:r['eligible_value']) if wins else None
    return dict(picks=' '.join(str(r['slot']) for r in attempts),
                successes=len(wins),solved=int(bool(wins)),flags=sum(r['flagged'] for r in attempts),
                best_slot=best['slot'] if best else '',best=best['eligible_value'] if best else 0.,
                raw_max=max(r['raw'] for r in attempts),quality=max(r['quality'] for r in attempts))


def scores(groups,docs):
    rows=[]
    choices=[]
    for seed in SEEDS:
        for family,doc in docs.items():
            models=dict(doc['learning']['selection'][str(seed)]['models'],uniform='permutation')
            for method in METHODS:
                model=models[method]
                choices.append(dict(seed=seed,family=family,method=method,model=model))
                for i in range(4,12):
                    pool=groups[family,i]
                    order=doc['blocks'][str(i)]['orders'][str(seed)][method]
                    for k in BUDGETS:
                        rows.append(dict(seed=seed,method=method,model=model,family=family,block=i,
                                         level=pool[0]['level'],k=k,**prefix(pool,order,k)))
    return rows,choices


def sign_test(w,l):
    n=w+l
    return min(1.,2*sum(math.comb(n,k) for k in range(min(w,l)+1))/(2**n))


def paired(first,second):
    def key(r):
        return r['family'],r['block']
    a,b=({key(r):r for r in arr} for arr in [first,second])
    checked(a.keys()==b.keys() and a and len(a)==len(first)==len(second),'Unequal block sets')
    for i in a:
        checked(all(a[i][k]==b[i][k] for k in ('seed','k','level')),'Mismatched conditions')
    delta=[a[i]['solved']-b[i]['solved'] for i in a]
    w,l=delta.count(1),delta.count(-1)
    changed=sum(set(a[i]['picks'].split())!=set(b[i]['picks'].split()) for i in a)
    order=sum(a[i]['picks']!=b[i]['picks'] for i in a)
    same_units=len({k[0] for k in a})==1
    return dict(blocks=len(a),changed_order=order,changed_set=changed,wins=w,losses=l,ties=len(a)-w-l,
                gain=mean(delta),sign_p=sign_test(w,l),
                best_delta=mean(a[i]['best']-b[i]['best'] for i in a) if same_units else '')


def summarize(rows):
    summaries=[]
    pairs=[]
    for seed in SEEDS:
        for k in BUDGETS:
            subset=[r for r in rows if r['seed']==seed and r['k']==k]
            for domain in ('both',*ALLOWED):
                select=[r for r in subset if domain=='both' or r['family']==domain]
                bymethod={m:[r for r in select if r['method']==m] for m in METHODS}
                for method,v in bymethod.items():
                    n=16 if domain=='both' else 8
                    checked(len(v)==n,'Missing blocks')
                    summaries.append(dict(seed=seed,k=k,domain=domain,method=method,blocks=n,
                        solved=sum(r['solved'] for r in v),rate=mean(r['solved'] for r in v),
                        successes=sum(r['successes'] for r in v),attempts=n*k,flags=sum(r['flags'] for r in v),
                        mean_best=mean(r['best'] for r in v) if domain!='both' else '',
                        peak=max(r['best'] for r in v) if domain!='both' else ''))
                for challenger,base in PAIRS:
                    p=paired(bymethod[challenger],bymethod[base])
                    if k==WIDTH:
                        checked(p['changed_set']==p['wins']==p['losses']==0,'Unequal full-pool results')
                    pairs.append(dict(seed=seed,k=k,domain=domain,challenger=challenger,base=base,**p))
    return summaries,pairs

def make_ledger(groups,docs):
    records=[]
    for (family,i),pool in groups.items():
        for pos,r in enumerate(pool):
            rec=read(ROOT/r['receipt'])
            job=rec['job']
            launch=r['when']
            t=(timestamp(r['finished'])-timestamp(launch)).total_seconds()
            stage='calibration' if i<4 else 'deployment'
            meta=dict(stage=stage,**r,elapsed_seconds=t,
                      prepared=Path(job['prepared_bsg']).relative_to(ROOT).as_posix(),machine=job['machine_name'])
            meta['params']=json.dumps(r['params'],separators=(',',':'))
            if family=='lift':
                observed=job['scene_proof']['observed']
                meta.update(scene=observed['name'],setting='lift_'+r['level'],asset='',
                            termination='pass' if r['ok'] else ('flag' if r['flagged'] else 'fail'))
            else:
                outcome=read(Path(job['capture_dir'])/'outcome.json')
                meta.update(scene=outcome['scene_signature'],setting=rec['task'],
                            asset=x.field_catalog()[rec['task']]['level_sha256'],termination=outcome['reason'])
            for method in METHODS:
                meta['rank_'+method]=(docs[family]['blocks'][str(i)]['orders'][str(SEEDS[0])][method].index(pos)+1
                                      if i>=4 else '')
            records.append(meta)
    return records


def champions(ledger):
    winners=[]
    for setting in sorted({r['setting'] for r in ledger if r['stage']=='deployment'}):
        available=[r for r in ledger if r['stage']=='deployment' and r['setting']==setting and r['ok']]
        for label in ['all','M0','M1','M2','disabled']:
            selected=[r for r in available if label=='all' or r['rank_'+label]<=2]
            if not selected:
                continue
            top=max(selected,key=lambda r:r['raw'])
            winners.append(dict(setting=setting,policy=label,budget=8 if label=='all' else 2,
                           **{k:top[k] for k in ('raw','parts','block','slot','machine','prepared',
                                                 'blueprint','rank_M0','rank_M1','rank_M2','receipt')}))
    return winners


def markdown(summaries,pairs,models,ledger,winners):
    index={(r['seed'],r['method'],r['domain'],r['k']):r for r in summaries}
    decisions={(r['seed'],r['method'],r['family']):r['model'] for r in models}
    def point(method,domain='both',k=2,seed=SEEDS[0]):
        return index[seed,method,domain,k]
    def f(r):
        return f"{r['solved']}/{r['blocks']}"
    rows=['# Deployment measurements','',
          'The primary permutation is **81317**. All methods share the same measured pools. Each column counts pools with a success among the first *k* preselected machines. There are eight pools per domain. [Protocol](protocol.md) · [Full results](by_method.csv) · [Measurements](trials.csv)','',
          '| Method | First | First two | First four | All eight | Lift at two | Delivery at two |',
          '|---|---:|---:|---:|---:|---:|---:|']
    for m in METHODS:
        match=[f(point(m,k=k)) for k in BUDGETS]+[f(point(m,'lift')),f(point(m,'delivery'))]
        rows.append('| '+m+' | '+' | '.join(match)+' |')
    rows+=['','## Ranker choices and secondary outcomes','',
           'Each domain provided 32 calibration measurements. Height and displacement are the average of the best eligible value in each pool within two attempts. A pool with no success contributes zero. The individual success columns count both attempts in each pool.','',
           '| Method | Lift ranker | Passed | Height (m) | Delivery ranker | Won | Displacement (m) |',
           '|---|---|---:|---:|---|---:|---:|']
    for m in METHODS:
        a,b=point(m,'lift'),point(m,'delivery')
        la,lb=(decisions[SEEDS[0],m,d] for d in ALLOWED)
        rows.append(f"| {m} | {la} | {a['successes']}/16 | {a['mean_best']:,.2f} | {lb} | {b['successes']}/16 | {b['mean_best']:.2f} |")
    rows+=['','## Paired comparisons at two attempts','',
           'Each win is one extra solved pool relative to the comparator. The exact two-sided sign tests are descriptive. Several pools share a level. [All paired comparisons](paired.csv)','',
           '| Comparison | Different sets | Wins | Ties | Losses | Difference (pp) | Sign p |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for r in pairs:
        if (r['seed'],r['k'],r['domain'])==(SEEDS[0],2,'both'):
            rows.append(f"| {r['challenger']} vs {r['base']} | {r['changed_set']}/16 | {r['wins']} | {r['ties']} | {r['losses']} | {100*r['gain']:+.2f} | {r['sign_p']:.4f} |")
    rows+=['','## Sensitivity to grouping the archival data','',
           'These rows use the same 128 deployment observations. They cannot be pooled as five independent experiments. A changed nomination means that removing the first edit changed the choice of the second edit in the archival replay.','',
           '| Permutation | Changed nomination | M0 | M1 | M2 | Disabled | M2 Lift model | M2 Delivery model |',
           '|---|---|---:|---:|---:|---:|---|---|']
    for seed in SEEDS:
        altered=read(HIST/str(seed)/'edit2.json')['changed_nomination']
        results=[f(point(m,seed=seed)) for m in ['M0','M1','M2','disabled']]
        results+=[decisions[seed,'M2',fam] for fam in ALLOWED]
        rows.append(f"| {seed} | {'yes' if altered else 'no'} | "+' | '.join(results)+' |')
    rows+=['','## Machines on each deployment setting','',
           'Only a rank of 1 or 2 earns credit in the primary comparison. The highest measured value in each full pool collection is a single observation. [Selected machines and paths](machines.csv)','',
           '| Setting | Successful machines | Best in full set | M0 best at two | M1 best at two | M2 best at two |',
           '|---|---:|---:|---:|---:|---:|']
    for setting in sorted({r['setting'] for r in ledger if r['stage']=='deployment'}):
        trials=[r for r in ledger if r['setting']==setting and r['stage']=='deployment']
        values={r['policy']:f"[{r['raw']:,.2f} m](../../{r['prepared']})" for r in winners if r['setting']==setting}
        rows.append(f"| {setting} | {sum(t['ok'] for t in trials)}/{len(trials)} | "+
                    ' | '.join(values.get(m,'—') for m in ['all','M0','M1','M2'])+' |')
    rows+=['','[Per-block choices](deployment.csv) · [Qualification checks](qualification.csv) · [Models](models.csv) · [Audit](audit.json)','']
    return '\n'.join(rows)


def run():
    observations,docs,checks=audit()
    rows,models=scores(observations,docs)
    summary,pairs=summarize(rows)
    ledger=make_ledger(observations,docs)
    winners=champions(ledger)
    receipts={}
    for name,table in [('trials',ledger),('qualification',checks),('by_method',summary),('paired',pairs),
                       ('deployment',rows),('models',models),('machines',winners)]:
        path=DOC/(name+'.csv')
        write(path,csv_text(table))
        receipts[path.name]=sha(path)
    write(DOC/'results.md',markdown(summary,pairs,models,ledger,winners))
    manifest=dict(contract=sha(x.ANCHOR),release=sha(LAB/'release.json'),
                  released=read(LAB/'release.json')['time'],decisions=read(LAB/'release.json')['decisions'],
                  files=receipts,code=sha(Path(__file__)),unique=len({r['geometry'] for r in ledger}),
                  trials=len(ledger),replayed_orders=len(models)*8,stages=Counter(r['stage'] for r in ledger),
                  first_query=min(r['when'] for r in ledger if r['stage']=='deployment'),
                  final_finished=max(r['finished'] for r in ledger),
                  flags=sum(r['flagged'] for r in ledger),receipts=digest(sorted(r['measured_sha'] for r in ledger)))
    write(DOC/'audit.json',json.dumps(manifest,indent=2)+'\n')
    print('Verified',manifest['trials'],'trials and',manifest['replayed_orders'],'rankings')
    print(next(r for r in pairs if r['seed']==SEEDS[0] and r['k']==2 and r['domain']=='both'))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check-calibration',choices=ALLOWED)
    args=cli.parse_args()
    if args.check_calibration:
        x.check.m.native.bootstrap_core()
        counts=[sum(v['ok'] for v in rescore(args.check_calibration,i)) for i in range(4)]
        print('Verified calibration',args.check_calibration,counts)
    else:
        run()
