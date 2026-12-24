"""Tune release timing and carry forward only trajectories that approach the requested rings."""
import argparse
import json
import math
import statistics
import numpy as np
import field_extensions as e


def proposals():
    # Fixed sequence of paired edits to the twin2 launcher's stop and spring banks.
    for lip,lock,springs,front,mass in [
            (2,0,8,3,2),(2,1,8,3,2),(3,0,8,3,2),(1,1,8,3,2),
            (2,0,10,3,2),(2,1,10,3,2),(1,0,10,3,2),(1,1,10,3,2),
            (2,0,6,3,2),(2,1,6,3,2),(2,0,5,3,2),(2,1,5,3,2),
            (2,0,8,2,2),(2,1,8,2,2),(2,0,8,3,3),(2,1,8,3,3),
            (2,0,9,3,2),(2,0,11,3,2),(2,0,7,3,2),(2,1,9,3,2),
            (1,0,9,3,2),(1,1,9,3,2),(3,1,10,3,2),(3,0,10,3,2),
            (2,0,8,3,1),(2,1,8,3,1),(2,0,9,4,2),(2,1,9,4,2)]:
        yield (2,front,3,springs,2,mass,1,3,lip,lock)


def load(row):
    path=e.ROOT/row['source']
    j=e.read(path)['job']
    f=e.Path(j['capture_dir'])/'samples.jsonl'
    samples={}
    with f.open() as stream:
        for q in map(json.loads,stream):
            if q.get('block_type')==36 and q['alive']:
                samples.setdefault(q['tick'],[q[k] for k in ('x','y','z','t')])
    return np.array(list(samples.values()))


def metrics(row):
    p=load(row)
    if len(p)<3:
        return None
    z=p[:,2]
    if z.max()<10:
        return None
    def nearest(z0,y0):
        return float(np.min(np.linalg.norm(p[:,:3]-[0,y0,z0],axis=1)))
    return dict(forward=float(z.max()),peak=float(p[:,1].max()),landing=nearest(50,0),
                first=nearest(51,12),high=nearest(51,15),both=max(nearest(36,15),nearest(51,15)))


def aim(series,names,count,sources):
    cat=e.f.w.catalog()
    old=e.f.historical()
    table=[]
    for r in e.catalog_history('catapult/catapult_level1'):
        if r['series'] not in sources:
            continue
        stats=metrics(r)
        if not stats:
            continue
        if r['score'] is not None:
            table.append(dict(row=r,fitted=r['score'],**stats))
    for name in names:
        level=cat[name]['level']
        metric={8:'landing',9:'first',10:'high',11:'both'}.get(level,'fitted')
        ordered=sorted(table,key=lambda r:r[metric],reverse=metric=='fitted')
        def trials():
            for s in ordered:
                yield dict(mechanism='aim',metric=metric,estimate=s[metric],parent=s['row']),e.program(s['row'])
        e.prepare(series,name,trials(),count,old,cat,dict(method='rank using measured fitted range or closest 3D approach',metric=metric,shots=table))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['prepare','transfer'])
    cli.add_argument('series')
    cli.add_argument('--limit',type=int)
    cli.add_argument('--levels',nargs='+',type=int,default=list(range(2,12)))
    cli.add_argument('--sources',nargs='+',default=['twin2','release1'])
    a=cli.parse_args()
    if a.mode=='prepare':
        e.prepare(a.series,'catapult/catapult_level1',e.tagged(e.twin,proposals()),a.limit or 24,
                  e.f.historical(),e.f.w.catalog(),'Change arrest position to raise the measured release angle at the same pivot.')
    else:
        aim(a.series,['catapult/catapult_level'+str(n) for n in a.levels],a.limit or 3,a.sources)
