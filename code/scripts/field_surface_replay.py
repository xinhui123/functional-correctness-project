"""Read-only decision replay and promotion audit, no UI or game actions."""
from collections import Counter
from field_autonomy.common import check, load, write
from field_autonomy.controller import Ledger, curriculum
from field_surface_report import DEST, output
import run_field_free_search as research
import run_field_goal_refine as extension


def replay_study():
    root=research.SEARCH
    db=Ledger(root,True)
    try:
        check(db.read('complete') is not None,'Study not finished')
        skip=set(load(root/'lock.json')['retired'])
        pools={k:v for k,v in research.read_pools().items() if k not in skip}
        result=curriculum(db,pools)
        check(result==db.read('complete'),'Changed replay')
        lineage={k:r['policies'] for k,r in db.all('lineage/').items()}
        selected=db.all('choose/')
        records=db.all('out/')
        groups=db.all('group/')
        waves=[]
        examples=[]
        for end,meta in db.all('end/').items():
            wave=end[4:]
            entries=[(k,v) for k,v in records.items() if v['wave']==wave]
            choices=[(k[7:],v) for k,v in selected.items() if k.startswith('choose/'+wave+'-')]
            via=Counter(c['via'] for key,r in choices for c in r['choices'] if 'out/'+key+'-c'+str(c['index']) in records)
            waves.append(dict(wave=wave,starts=len(entries),native_wins=sum(v['win'] for k,v in entries),
                        wins=' '.join(k[4:] for k,v in entries if v['win']),choices=len(choices),
                        supported=sum(v['supported'] for k,v in choices),nominated_by=dict(via),
                        complete_groups=sum(len(v['kids'])==3 for k,v in db.all('pairs/'+wave+'-').items())))
            for key,r in choices:
                group=groups['group/'+key]
                outcomes={}
                for choice in r['choices']:
                    idx=choice['index']
                    v=records.get('out/'+key+'-c'+str(idx))
                    outcomes[idx]=v
                for policy,idx in r['picks'].items():
                    v=outcomes.get(idx)
                    examples.append(dict(wave=wave,group=key,setting=group['setting'],policy=policy,
                                  pick=idx,observed=v is not None and not v.get('missing'),
                                  win=v.get('win') if v is not None else None,
                                  progress=v.get('progress') if v is not None else None))
        output('waves.csv',waves)
        output('policy_choices.csv',examples)
        write(DEST/'promotion.json',dict(gates=result['gates'],retained=result['retained'],
              complete_training_groups=result['complete_training_groups'],lineage=lineage,
              search_replay=True,starts=result['starts'],decisions=result['decisions']))
        print('Frozen study',result['starts'],result['solved'],result['retained'],lineage.get('lineage/E2'))
    finally:
        db.db.close()


def replay_refinement():
    root=extension.RUN
    db=Ledger(root,True)
    try:
        check(db.read('complete') is not None,'Extension incomplete')
        pools,dev=extension.inputs()
        result=extension.loop(db,pools,dev)
        counts={k:len(v) for k,v in dev.items()}
        write(DEST/'extension.json',dict(development=counts,replayed=True,
              starts=result['starts'],solved=result['solved'],decisions=result['decisions']))
        print('Refinement',counts,result['starts'],result['solved'])
    finally:
        db.db.close()


if __name__=='__main__':
    replay_study()
    replay_refinement()
