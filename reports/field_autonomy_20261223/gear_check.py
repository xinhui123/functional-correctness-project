"""Compute contact distances on the frozen gear boards, independent of the search."""
from pathlib import Path
from collections import Counter
from math import dist
import os
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'code/scripts'))
os.environ['OPENBLAS_NUM_THREADS']='1'
from field_autonomy.common import SCOPED, FAST, load, write
from field_autonomy.designs import gear_menu
import besiegefield_tasks as native
import besiegefield_windows_tasks as windows
import besiegefield_core as core


def contact(tree,compiler):
    parts=compiler.get_3Dinfos_from_json(tree)
    cogs=[(i,int(p['tid']),[p['abs']['center'][i] for i in (0,2)])
          for i,p in enumerate(parts) if int(p['tid']) in (38,39,51)]
    drive=next(c for c in cogs if c[1]==39)
    target=next(c for c in cogs if c[1]==51)
    def gap(a,b):
        return dist(a[2],b[2])-sum(2.5 if c[1]==51 else 1 for c in [a,b])
    reach={drive[0]}
    for _ in cogs:
        for a in cogs:
            if a[0] in reach:
                reach.update(b[0] for b in cogs if abs(gap(a,b))<=.33)
    closest=min((dist(a[2],target[2]) for a in cogs if a!=target and a[1]==38),default=1.e6)
    return target[0] in reach, float(closest)


def main():
    cat=windows.catalog()
    compiler=core.upstream()[1]
    levels={}
    for idx in [4,5]:
        name=SCOPED[idx]
        setting=cat[name]
        counts=Counter()
        closest=[]
        if idx==4:
            candidates=[r for p,r,e in gear_menu(setting)]
        else:
            candidates=[row['tree'] for group in load(FAST/'fa1'/'pools'/str(idx)/'pool.json')
                        for row in [group['parent']]+group['pool'] if row]
        for tree in candidates:
            connected,d=contact(tree,compiler)
            try:
                native.validate(tree,setting)
            except ValueError as exc:
                key='overlap' if 'overlap error:' in str(exc) else 'other'
            else:
                key='valid'
                closest.append(d)
            counts[key+'_'+('within' if connected else 'outside')]+=1
        levels[name]=dict(candidates=len(candidates),counts=dict(counts),minimum_target_distance=min(closest,default=None))
        print(name,levels[name])
    write(HERE/'gear_check.json',dict(levels=levels,meaning='L0 covers all two-site pairs from the generator. L1 covers prepared candidates only. Within requires a continuous chain of center distances within 0.33 units of the sum of nominal radii (1 and 2.5). This diagnostic cannot establish actual tooth contact. The original validator is unchanged.'))


if __name__=='__main__':
    main()
