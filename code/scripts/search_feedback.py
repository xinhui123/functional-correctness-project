"""Two feedback rounds on a shared four-attempt prefix. No future scores are consulted."""
import argparse
from itertools import zip_longest
import math
import numpy as np

from search_extensions import BASE, STUDY, TRACKING, frozen, campaign, native, prepare_ordered, lift_priority, bridge_priority
from mechanism_search import support_program

DEST=BASE/"n3"


def history(task,round_no):
    if task not in ("lift","support") or round_no not in (1,2):
        raise ValueError("Expected Lift or Support and round one or two")
    sources=[(BASE/"n2"/(task[0]+"v"),4)]
    if round_no==2:
        sources.append((DEST/(task[0]+"a"),2))
    rows=[]
    for folder,n in sources:
        plan=native.read(folder/"plan.json")
        entries=[r for r in plan['entries'] if 'skip' not in r][:n]
        if len(entries)!=n or plan["request"]["seed"]!=TRACKING:
            raise ValueError("Unexpected comparison prefix")
        for row in entries:
            path=folder/row["slot"]/"receipt.json"
            r=native.read(path)
            if r["status"] not in ("scored","unscored"):
                raise ValueError(f"Awaiting {path}")
            j=r['job']
            if (r["design_key"]!=row["design_key"] or r["tracking_seed"]!=TRACKING or
                row["setting"]!=task+"_hard" or j["prepared_sha256"]!=native.digest(j["prepared_bsg"])):
                raise ValueError("Prefix mismatch")
            a=j.get("analysis") or {}
            if r['status']=='scored':
                if (j['scene_proof']['environment']!=('barren_expanse' if task=='lift' else 'support_hard')
                   or native.digest(j['csv_path'])!=j['csv_sha256']):
                    raise ValueError("Unverified physics")
            rows.append(dict(parent=row['design_key'],params=row["params"],source=path.relative_to(BASE).as_posix(),
                 hash=native.digest(path),geometry=row['geometry'],outcome=campaign.observed(r),
                 hold_s=a.get('hold_time_above_threshold')))
    return rows


def merit(row):
    # Raw behavior can direct a diagnostic edit. Flags cannot win the benchmark.
    out=row["outcome"]
    if not out:
        return (-1,0.,0.)
    return (int(out["eligible"]),out["score"],row.get("hold_s") or 0.)


def edit(p, **new):
    return tuple(int(new.get('p'+str(i),v)) for i,v in enumerate(p))


def neighbors(task,p):
    if task=='lift':
        pairs,stride,radius,ties,h,shift,cant=p
        for c in (cant-1,cant+1,-cant,cant-2,cant+2):
            if 0<abs(c)<=8:
                yield 'matched inclination',edit(p,p5=round(75*math.sin(math.radians(c))),p6=c)
        for step in (2,-2,1,-1):
            if 165<=h+step<=210:
                yield 'heater separation',edit(p,p4=h+step)
            if abs(shift+step)<=12:
                yield 'heater alignment',edit(p,p5=shift+step)
        for count in (1,2,3,5):
            if count!=ties and radius>0:
                yield 'rail bracing',edit(p,p3=count)
        for step in (2,3,4):
            if step!=stride and pairs>1 and (step!=3 or pairs%2):
                yield 'lever arm',edit(p,p1=step,p2=radius+(pairs-1)*(step-stride)//2)
        return
    radius,h,n,pattern,width,lanes,top,spacing,chord=p
    for delta in (-1,1,-2,2):
        if 2<=h+delta<=(9 if top else 7):
            yield 'post height',edit(p,p1=h+delta)
        if 1<=n+delta<=radius:
            yield 'stay density',edit(p,p2=n+delta)
        if 11<=radius+delta<=16 and n<=radius+delta:
            yield 'bearing reach',edit(p,p0=radius+delta)
        if 1<=lanes+delta<=width+(1 if not top else -1):
            yield 'braced lanes',edit(p,p5=lanes+delta)
        if 1<=width+delta<=7 and lanes+delta>=1:
            yield 'deck width',edit(p,p4=width+delta,p5=lanes+delta)
    yield 'stay endpoints',edit(p,p3=1-pattern)
    yield 'chord',edit(p,p8=1-chord)
    if top:
        yield 'under deck',edit(p,p1=min(h,7),p5=width+1,p6=0)


def priority(task,p):
    if task=="lift":
        return float(lift_priority(p[:4],tuple(np.array(v) for v in p[4:]),"hard"))
    return float(bridge_priority(p,"hard"))


def select(task,rows,round_no):
    seen={tuple(row['params']) for row in rows}
    parents=sorted((r for r in rows if r['outcome']),key=merit,reverse=True)[:2]
    if len(parents)<2:
        raise ValueError("Insufficient measured parents")
    pools=[]
    for parent in parents:
        pool=[]
        for op,p in neighbors(task,parent['params']):
            if p in seen or (task=="support" and len(support_program(p)['nodes'])>400):
                continue
            score=priority(task,p)
            # Reserve the second round for changes in layout if possible.
            if round_no==2 and op in ("lever arm","rail bracing","deck width","braced lanes","post height"):
                score*=1.5
            pool.append(dict(params=list(p),priority=score,parent=parent["parent"],operation=op))
        pools.append(sorted(pool,key=lambda x:-x['priority']))
    proposals=[]
    for pair in zip_longest(*pools):
        for prop in pair:
            if prop is not None and tuple(prop['params']) not in seen:
                proposals.append(prop)
                seen.add(tuple(prop['params']))
    return proposals


def prepare(task,round_no):
    folder=DEST/(task[0]+("a" if round_no==1 else "b"))
    folder.mkdir(parents=True,exist_ok=True)
    rows=history(task,round_no)
    props=select(task,rows,round_no)
    previous=native.read(STUDY/'exclude.json')
    exclude=folder/'exclude.json'
    frozen(exclude,dict(keys=sorted(set(previous['keys'])|{r["parent"] for r in rows}),
                        geometries=sorted(set(previous['geometries'])|{r["geometry"] for r in rows})))
    frozen(folder/'decision.json',dict(task=task,round_no=round_no,history=rows,
          policy=native.digest(__file__),tracking_seed=TRACKING,alternatives=props,budget=2))
    choices=[dict(params=v["params"],priority=v["priority"]) for v in props]
    return prepare_ordered(folder,task+"_hard",choices,count=2,exclusions=exclude)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=("lift","support"))
    cli.add_argument("round",choices=(1,2),type=int)
    args=cli.parse_args()
    prepare(args.task,args.round)
