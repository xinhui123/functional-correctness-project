"""Expanded grids and a frozen mechanical ranker. Predictions use only pre-test inputs."""
import argparse
from itertools import product
from math import hypot, exp
import numpy as np

import mechanism_search as grid
from search_comparison import BASE, STUDY, TRACKING, PROPOSALS, BUDGET, frozen, campaign, native

ROOT = BASE/"n2"
ARCHIVE = BASE/"fit1/observations.json"


def lift_priority(prefix, columns, level):
    pairs, stride, radius, ties = prefix
    h, shift, cant = columns
    hard = level == "hard"
    theta = np.radians(cant)
    # A signed tilt displaces the matching torch from the centreline.
    miss2 = (h/100-1-.75*np.cos(theta))**2 + (shift/100-.75*np.sin(theta))**2
    heat = np.exp(-miss2/.09)
    mass = .25+.6*radius+5*pairs
    if hard:
        mass += .25+.6*radius+.5*ties
    elif ties<0:
        mass += .6*(radius+1) + (radius+1 if ties == -2 else 0)
    force = 2*pairs*(1.6+12.16*heat)*np.cos(theta)
    # Finite width and opposite lateral thrust can produce a restoring spin.
    # This is a development hypothesis, not a guaranteed stabilizing effect.
    lever = stride*(pairs-1)/2
    spin = (1-np.exp(-np.square(lever*np.sin(theta)/.16))) * np.exp(-np.square(cant/11))
    frame = 1 + .012*(radius/(1+abs(ties)))**2
    return force/mass*(.60+.45*spin)*(1-exp(-pairs/1.6))/frame


def bridge_priority(p, level):
    radius,h,n,pattern,width,lanes,top,spacing,chord = p
    half = grid.GAPS[level]/2
    # Count the rows under the actual 2.5-wide cargo whose post has a direct load path.
    inner = width-lanes+1
    supported = sum(abs(x)>=inner for x in (-1,0,1))
    reach = min(1., (radius-half+.5)/2.0)
    # Discount high drops and long unbraced runs. Saturate extra stays at each bearing.
    drop = h if top else 0
    vertical = h/hypot(h,half)
    stiffness = (1-exp(-n/3.5)) * vertical * (1+.1*chord)
    transverse = (.8+.2/spacing)*(1+.07*min(width,3))
    return (supported+.45)*reach*stiffness*transverse/(
        (1+drop*.23)*(1+.09*max(0,h-5)**2)*(1+.06*max(0,width-2))*(1+.035*(n-3)**2))


def diverse(ranked, key, limit=64):
    seen, chosen, rest, families = set(), [], [], set()
    for score,p in sorted(ranked, key=lambda x:-x[0]):
        if p in seen:
            continue
        seen.add(p)
        group=key(p)
        (rest if group in families else chosen).append(dict(params=list(p),priority=float(score)))
        families.add(group)
    return (chosen+rest)[:limit]


def physical_choices(task,level="hard"):
    if task=="lift":
        ranked=[]
        for prefix,cols,_ in grid.lift_grid(level,expanded=True):
            if level!='hard' and prefix[3]>=0:
                continue
            score=lift_priority(prefix,cols,level)
            i=int(np.argmax(score))
            ranked.append((float(score[i]),prefix+tuple(int(c[i]) for c in cols)))
        return diverse(ranked,lambda p:p[0])
    best={}
    for p,_ in grid.support_grid(level,expanded=True):
        group=(p[3],p[4],p[6])
        score=bridge_priority(p,level)
        if group not in best or score>best[group][0]:
            best[group]=score,p
    return diverse(best.values(),lambda p:(p[3],p[6]))


def prepare_ordered(folder, key, proposals, seed=TRACKING, count=BUDGET, exclusions=None):
    """Persist exact selection order, original construction results and tracker metadata."""
    if not (folder/"plan.json").exists():
        campaign.plan(folder,[key],count,seed,"ranked",ARCHIVE,proposal_seed=PROPOSALS,
                      exclusions=exclusions,expanded=True,proposals=proposals)
    data=campaign.verified(folder)
    if (data["request"]["settings"]!=[key] or data["request"]["seed"]!=seed or
            data["request"]["proposals_sha256"]!=campaign.digest(proposals) or
            sum("skip" not in r for r in data["entries"])!=count):
        raise ValueError(f"Prepared plan mismatch for {folder}")
    print("READY",folder,flush=True)
    return data


def prepare(task, arm):
    key=task+"_hard"
    folder=ROOT/(task[0]+arm)
    exclude=STUDY/"exclude.json"
    if arm=="v":
        return prepare_ordered(folder,key,physical_choices(task),exclusions=exclude)
    if arm not in ("r","u"):
        raise ValueError(arm)
    policy = "uniform" if arm=="u" else "ranked"
    if not (folder/"plan.json").exists():
        campaign.plan(folder,[key],BUDGET,TRACKING,policy,ARCHIVE,
                      proposal_seed=PROPOSALS,exclusions=exclude,expanded=True)
    plan=campaign.verified(folder)
    if (sum("skip" not in r for r in plan["entries"])!=BUDGET or
            plan["request"]["policy"]!=policy or not plan["request"]["expanded"]):
        raise ValueError(f"Inconsistent expanded plan {folder}")
    print("READY", folder, flush=True)
    return plan


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks",nargs="+",choices=["support","lift"])
    parser.add_argument("--arms",nargs="+",default=["u","r","v"],choices=["u","r","v"])
    args=parser.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    frozen(ROOT/"protocol.json",dict(tracking=TRACKING,proposal=PROPOSALS,arms=dict(
        u="uniform",r="previous heuristic",v="physics-informed heuristic with the same grouping"),
        scope="development on expanded grids",budget=BUDGET,source=native.digest(__file__)))
    for task,arm in product(args.tasks,args.arms):
        native.ensure_not_stopped(ROOT)
        prepare(task,arm)
