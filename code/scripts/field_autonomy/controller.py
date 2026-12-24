"""Resumable curriculum. Only the evaluator can launch a simulator."""
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
import sqlite3
import json
import traceback
from .common import CFG, SCOPED, WAVES, digest, check, seed, encode, write, load, snapshot
from .learn import BASE, decisions, train
from .updater import generations, qualify, comparison


def now():
    return datetime.now(timezone.utc).isoformat()


class Ledger:
    def __init__(self,run,replay=False):
        self.run=Path(run)
        self.replay=replay
        self.run.mkdir(exist_ok=True,parents=True)
        path=self.run/'ledger.sqlite'
        self.db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) if replay else sqlite3.connect(path)
        if not replay:
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.execute('CREATE TABLE IF NOT EXISTS log(k TEXT PRIMARY KEY, ts TEXT, v TEXT NOT NULL)')
            self.db.commit()

    def read(self,k):
        row=self.db.execute('SELECT v FROM log WHERE k=?',(k,)).fetchone()
        return json.loads(row[0]) if row else None

    def all(self,prefix):
        return {k:json.loads(v) for k,v in self.db.execute(
            'SELECT k,v FROM log WHERE k LIKE ? ORDER BY rowid',(prefix+'%',))}

    def put(self,k,v):
        old=self.read(k)
        if old is not None:
            check(digest(old)==digest(v),'Decision differs from record '+k)
        else:
            check(not self.replay,'No committed record for '+k)
            with self.db:
                self.db.execute('INSERT INTO log VALUES (?,?,?)',(k,now(),encode(v)))

    def stop(self):
        if not self.replay and any((p/'STOP').exists() for p in (self.run,self.run.parent)):
            raise InterruptedError('STOP requested')

    def reserve(self,key,item):
        self.stop()
        counts=Counter(s['setting'] for s in self.all('start/').values())
        check(item['setting'] in SCOPED and sum(counts.values())<CFG['max_starts_total']
              and counts[item['setting']]<CFG['max_starts_per_setting'],'Start budget or scope violation')
        check(self.read('start/'+key) is None,'Already charged')
        self.put('start/'+key,item)


def visible(item):
    return {k:item[k] for k in ('action','x','prior','geometry')}


def fake(key,item,setting):
    """Synthetic learning challenge. No synthetic result is mixed with a native one."""
    u=(seed('fake',key,item['geometry'])%1000)/1000
    v=.55*item['prior']+.25*u+.2*float(item['action']==2)
    return dict(progress=max(0.,min(v,.99)),win=False,trace=[u,v,.2,.3,.1,.6],
                score=round(10*v,5),diag={'synthetic':True})


def measure(ledger,evaluator,setting,wave,key,item):
    fixed=dict(setting=setting,wave=wave,geometry=item['geometry'])
    cached=ledger.read('out/'+key)
    if cached is not None:
        check(all(cached[k]==v for k,v in fixed.items()),'Stale outcome')
        return cached
    check(not ledger.replay,'Missing outcome in replay')
    ledger.stop()
    if ledger.read('start/'+key):
        obs=evaluator.recover(key,item,setting) if evaluator else None
        if not obs:
            obs={'missing':True,'win':False,'reason':'ambiguous start, not retried'}
    elif evaluator is None:
        ledger.reserve(key,fixed)
        obs=fake(key,item,setting)
    else:
        obs=evaluator.launch(key,item,setting,lambda extra:ledger.reserve(key,dict(fixed,**extra)))
    check(ledger.read('start/'+key) is not None,'Uncharged outcome')
    record=dict(fixed,**obs)
    ledger.put('out/'+key,record)
    if evaluator is not None:
        print('MEASURED',key,setting,'score',record.get('score'),'win',obs['win'],'progress',
              round(obs.get('progress',0.),4),record.get('diag',{}),flush=True)
        write(ledger.run/'progress.json',status(ledger))
    return record


def status(ledger):
    starts=ledger.all('start/')
    done=ledger.all('out/')
    out={}
    for name in SCOPED:
        rows=[(k,v) for k,v in done.items() if v['setting']==name and not v.get('missing')]
        win=[k[4:] for k,v in rows if v['win']]
        valid=[v['score'] for k,v in rows if v['score'] is not None]
        best=max(rows,key=lambda kv:(kv[1]['win'],kv[1]['progress']),default=(None,None))
        out[name]=dict(charged=sum(r['setting']==name for r in starts.values()),valid=len(rows),
                       wins=win,peak=max(valid,default=None),mean=sum(valid)/len(valid) if valid else None,
                       best=best[0],best_progress=best[1]['progress'] if best[1] else None)
    return dict(settings=out,starts=len(starts),finished=len(done),solved=sum(bool(r['wins']) for r in out.values()),
                decisions=len(ledger.all('choose/')),gates=ledger.all('gate/'))


def observed(item,result):
    return dict(visible(item),**{k:result[k] for k in ('win','trace','progress')})


def histories(run,inventory):
    pools={}
    for i,name in enumerate(SCOPED):
        meta=inventory['settings'][name]
        if meta.get('retired'):
            continue
        groups=load(run/'pools'/str(i)/'pool.json')
        check(digest(groups)==meta['sha'],'Candidate manifest mismatch')
        pools[name]=groups
    return pools


def curriculum(ledger,pools,evaluator=None):
    """Selected orders are verified before the corresponding responses are read."""
    dev=[]
    retired=set()
    first=0
    accepted=False
    observations=[]
    for spec in CFG['waves']:
        wave=spec['id']
        sealed=spec['role']!='development'
        wave_rows=[]
        if sealed:
            policies,lineage=generations(dev,wave)
            models={k:train(dev,p) for k,p in policies.items()}
            ledger.put('lineage/'+wave,dict(policies=policies,trace=lineage))
            ledger.put('checkpoint/'+wave,models)
        for n,name in enumerate(SCOPED):
            # Within a wave batch settings to minimize scene changes.
            for ordinal in range(first,first+spec['groups_per_setting']):
                if name in retired or ordinal>=len(pools.get(name,[])):
                    break
                group=pools[name][ordinal]
                if not group['parent']:
                    continue
                ledger.stop()
                key=f'{wave}-{n}-{ordinal:02d}'
                parent=group['parent']
                kind=CFG['family_adapters'][name]
                ledger.put('group/'+key,dict(setting=name,template=group['template'],roster=digest(group)))
                pr=measure(ledger,evaluator,name,wave,key+'-p',parent)
                if pr['win']:
                    retired.add(name)
                    continue
                if pr.get('missing') or not group['pool']:
                    continue
                if not sealed:
                    models={'U0':train(dev)}
                    ledger.put('checkpoint/'+key,models)
                p=observed(parent,pr)
                options=[visible(c) for c in group['pool']]
                decision=decisions(models,p,options,key,wave,ordinal)
                ledger.put('choose/'+key,dict(decision,query=digest(options),parent=digest(p)))
                kids=[]
                for idx in decision['order']:
                    c=group['pool'][idx]
                    result=measure(ledger,evaluator,name,wave,key+'-c'+str(idx),c)
                    if result.get('missing'):
                        continue
                    kids.append(dict(observed(c,result),idx=idx))
                    if result['win']:
                        retired.add(name)
                        break
                example=dict(p=p,kids=kids,kind=kind,key=key,template=group['template'],wave=wave,
                             picks=decision['picks'])
                ledger.put('pairs/'+key,example)
                wave_rows.append(example)
                if not sealed:
                    dev.append(example)
        first+=spec['groups_per_setting']
        if wave in ('E1','E2'):
            gate=qualify(wave,wave_rows,lineage,accepted)
            accepted=gate['accepted']
            ledger.put('gate/'+wave,gate)
        if wave=='audit':
            audit={k:comparison(wave_rows,k,'A') for k in
                ('uniform','B','C','permuted','D','U1','U2','disabled','tuning2')}
            ledger.put('gate/audit',audit)
        ledger.put('end/'+wave,dict(count=len(wave_rows),retired=sorted(retired)))
        observations+=wave_rows
        if not ledger.replay:
            print('WAVE',wave,len(wave_rows),'groups',len(retired),'retired',flush=True)
    result=status(ledger)
    result['retained']='U2' if accepted else ('U1' if result['gates']['gate/E1']['accepted'] else 'U0')
    result['complete_training_groups']=sum(len(r['kids'])==3 for r in dev)
    ledger.put('complete',result)
    return result
