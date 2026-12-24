"""Offline audit of historical input programs. No game launches or model calls."""
import hashlib
import json
import os
import platform
import sys
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

ROOT = Path(__file__).resolve().parents[2]
FAST = ROOT / "outputs" / "fast"
CODE = ROOT / "code" / "scripts"
sys.path.insert(0, str(CODE))
import numpy as np
import scipy
from machine_estimator import digest
from mechanism_search import program, shortlist
from flight_series import params


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate():
    # No archived machine, plan or score as input. n1 and n2 share an exclusion list.
    exclude = FAST / "n1" / "exclude.json"
    forbidden = set(read(exclude)["keys"])
    runs = {}
    for n in (1, 2):
        for task in ("lift", "support"):
            for arm, seed in (("r", None), ("u", 90337)):
                ranked = shortlist(task, "hard", 32, uniform_seed=seed, expanded=n == 2)
                pool = {}
                for c in ranked["candidates"]:
                    design = program(task, "hard", c["params"])
                    if task == "support" and len(design["nodes"]) > 400:
                        continue
                    pool.setdefault(digest(design), list(c["params"]))
                keys = [k for k in pool if k not in forbidden][:8]
                runs[f"n{n}/{task[0]}{arm}"] = (
                    task + "_hard", [(k, pool[k]) for k in keys], list(pool)[:8])
    # These specific families were defined during guided development.
    for family, level in (("radialm", "medium"), ("microh", "hard"), ("spacerh", "hard")):
        choices = [(digest(program("lift", level, x)), list(x)) for x in list(params(family))[:8]]
        runs["n7/" + family] = ("lift_" + level, choices, None)
    return runs, sha(exclude)


def main():
    runs, exclusion_sha = generate()
    report = dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                  code_sha256={f: sha(CODE / f) for f in
                               ("mechanism_search.py", "machine_estimator.py", "flight_series.py")},
                  exclusion_sha256=exclusion_sha, batches={})
    passed = True
    for name, (setting, choices, bare) in runs.items():
        path = FAST / name / "plan.json"
        archived = read(path)
        req = archived["request"]
        expected = [(e["design_key"], e["params"]) for e in archived["entries"]]
        if (req["settings"] != [setting] or len(expected) != 8 or
                any("skip" in e for e in archived["entries"])):
            raise ValueError(f"Unexpected plan scope or skipped builds in {name}")
        record = dict(matched_positions=sum(x == y for x, y in zip(choices, expected)),
                      ordered_programs_sha256=digest(choices), plan_sha256=sha(path))
        if bare is not None:
            if req["exclusion_sha256"] != exclusion_sha or req["proposal_seed"] != 90337:
                raise ValueError(f"Unexpected exclusions or proposal seed in {name}")
            record["same_positions_without_exclusions"] = sum(x == y[0] for x, y in zip(bare, expected))
            record["shared_programs_without_exclusions"] = len(set(bare) & {y[0] for y in expected})
        report["batches"][name] = record
        passed &= choices == expected
    report["ordered_batches_match"] = passed
    report["generated_order_sha256"] = digest({k: v[1] for k, v in runs.items()})
    print(json.dumps(report, indent=2, sort_keys=True))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
