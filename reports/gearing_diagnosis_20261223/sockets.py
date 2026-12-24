"""Offline test of the public compiler's accepted upright placements."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from math import dist
from copy import deepcopy
import os
import sys
import csv

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'code/scripts'))
os.environ['OPENBLAS_NUM_THREADS']='1'
from field_autonomy.common import SCOPED,FAST,check,write,load,filehash
from field_generation import Frame
import besiegefield_windows_tasks as windows
import besiegefield_core as core


def sockets(s,c):
    f=Frame(s['base_program'])
    probes=[]
    for i,b in enumerate(s['base_program']):
        if b['id'] not in {'0','1','63'}:
            continue
        for j in range(len(c.BLOCKPROPERTY[b['id']]['bc_bp'])):
            probes.append((i,j))
            f.add(38,i,j)
    coords=c.get_3Dinfos_from_json(f.rows)
    def xz(d):
        return tuple(round(float(d['abs']['center'][i]),5) for i in (0,2))
    p,q=[xz(next(v for v in coords if v['tid']==k)) for k in (39,51)]
    slots={xz(r):socket for socket,r in zip(probes,coords[len(s['base_program']):],strict=True)
           if r['abs']['orient']=='y+' and xz(r) not in (p,q)}
    return p,q,slots


def status(frame,s,c):
    valid,why=c.valid_check(deepcopy(frame.rows),return_error_reason=True,level_menus=s)
    return 'valid' if valid is True else 'overlap' if 'overlap error' in str(why) else 'other'


def check_chain(cogs,tol):
    touched={0}
    for _ in cogs:
        for i,(p,t) in enumerate(cogs):
            if i in touched:
                for j,(q,u) in enumerate(cogs):
                    if abs(dist(p,q)-t-u)<=tol:
                        touched.add(j)
    return len(cogs)-1 in touched


def main():
    cat=windows.catalog()
    c=core.upstream()[1]
    out={}
    for lv,task in enumerate(SCOPED[-2:]):
        spec=cat[task]
        source,target,sites=sockets(spec,c)
        check(all(abs(x-round(x))<1e-5 for pos in [*sites,source,target] for x in pos),'Noninteger board')
        proposals=([[(a,38),(b,38)] for a,b in combinations(sites,2)] if lv==0 else
                   [[(point,tid)] for point in sites for tid in (38,51)])
        rows=[]
        for changes in proposals:
            f=Frame(spec['base_program'])
            for point,tid in changes:
                f.add(tid,*sites[point])
            code=status(f,spec,c)
            path=[(source,1)]+[(p,1 if k==38 else 2.5) for p,k in changes]+[(target,2.5)]
            rows.append(dict(sites=str([(p,sites[p],k) for p,k in changes]),type=changes[0][1],
                             compiler=code,nominal_chain=int(check_chain(path,.33)),
                             source_distance=min(dist(p,source) for p,k in changes),
                             target_distance=min(dist(p,target) for p,k in changes)))
        with (HERE/('sites_'+str(lv)+'.csv')).open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        result=dict(available=len(sites),positions=sorted(sites),source=source,target=target,
                    attempts=len(rows),test='pairs of 38' if lv==0 else 'single 38 or 51 additions')
        for k in sorted(set(r['type'] for r in rows)):
            part=[r for r in rows if r['type']==k]
            result[str(k)]=dict(counts=dict(Counter(r['compiler'] for r in part)),
                                nominal_links=dict(Counter(r['compiler'] for r in part if r['nominal_chain'])),
                                closest_allowed_to_target=min((r['target_distance'] for r in part if r['compiler']=='valid'),default=None),
                                closest_allowed_to_driver=min((r['source_distance'] for r in part if r['compiler']=='valid'),default=None))
        print(lv,{k:v for k,v in result.items() if k!='positions'},flush=True)
        out[str(lv)]=result
    write(HERE/'sites.json',out)


if __name__=='__main__':
    main()
