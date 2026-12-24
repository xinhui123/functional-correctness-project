"""Offline, reproducible candidate preparation for the matched L3 comparison."""
from pathlib import Path

import machine_campaign as campaign
from machine_campaign import native, ROOT

BASE = ROOT/"outputs/fast"
STUDY = BASE/"n1"
TRACKING = 20261222
PROPOSALS = 90337
BUDGET = 8
TASKS = ("lift_hard","support_hard")
ARMS = ("uniform","ranked")


def frozen(path, value):
    if path.exists():
        if native.read(path) != value:
            raise ValueError("Changed inputs. Use a new study directory: "+str(path))
    else:
        native.write(path, value)


def prepare():
    STUDY.mkdir(parents=True, exist_ok=True)
    prior = [entry for folder in ("flight","r1","sky1","sky17")
             for entry in native.read(BASE/folder/"plan.json")["entries"]
             if entry["setting"] in TASKS and "skip" not in entry]
    archive = BASE/"fit1/observations.json"
    old = native.read(archive)
    excluded = STUDY/"exclude.json"
    frozen(excluded,dict(keys=sorted({r["design_key"] for r in prior}),
                         geometries=sorted({r["geometry"] for r in prior} |
                         {r["geometry"] for r in old if r["task"]+"_"+r["level"] in TASKS})))
    frozen(STUDY/"protocol.json",dict(settings=list(TASKS),budget=BUDGET,tracking_seed=TRACKING,
        proposal_seed=PROPOSALS,enabled=list(ARMS),checkpoints=[1,2,4,8],exclusions=native.digest(excluded),
        objective="best passing unflagged native score, separately per setting",
        purpose="development, original grid, no mixed or hand-inserted candidates",
        stop="eight charged launches per setting and arm, missing telemetry stays missing"))
    for task in TASKS:
        for policy in ARMS:
            folder = STUDY/(task[0]+policy[0])
            if not (folder/"plan.json").exists():
                campaign.plan(folder,[task],BUDGET,TRACKING,policy,archive,
                              proposal_seed=PROPOSALS,exclusions=excluded)
            plan = campaign.verified(folder)
            rows = [e for e in plan["entries"] if "skip" not in e]
            if (len(rows)!=BUDGET or len({e["geometry"] for e in rows})!=BUDGET or
                    any(e["setting"]!=task or e["arm"]!=policy for e in rows) or
                    plan["request"].get("exclusion_sha256")!=native.digest(excluded) or
                    plan["request"].get("proposal_seed")!=PROPOSALS or plan["request"]["seed"]!=TRACKING):
                raise ValueError("Unmatched comparison at "+str(folder))
            print("READY",folder.name,task,policy,len(rows),"builds",flush=True)


if __name__=="__main__":
    prepare()
