"""Local check of seeded parameter streams, followed by descriptive scoring of old records."""
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code/scripts"))
import recursive_trials as t


def main():
    contract = t.read(t.LAB / "contract.json")
    coverage = {}
    members = {}
    for family in t.ALLOWED:
        exact_prefix = 0
        for block in range(12):
            path = t.folder(family, block) / "roster.json"
            if t.sha(path) != contract["files"][path.relative_to(ROOT).as_posix()]:
                raise ValueError(f"Changed roster {path}")
            rows = t.read(path)
            stream = ([v["params"] for v in t.proposals(block)] if family == "lift"
                      else [params for params, _ in t.vehicles(block)])
            positions = [stream.index(r["params"]) for r in rows]
            exact_prefix += int(positions == list(range(t.WIDTH)))
            for r, pos in zip(rows, positions):
                members[r["receipt"]] = (r["params"], pos)
        coverage[family] = exact_prefix
    if len(members) != 192:
        raise ValueError("Missing or repeated roster entry")
    print("All 192 parameter vectors occur in their seeded streams.")
    print("Pools equal to the first eight raw proposals", coverage)

    # Only this retrospective section reads test outcomes. Never packaged with the replay.
    with (t.DOC / "trials.csv").open(encoding="utf-8-sig", newline="") as f:
        trials = list(csv.DictReader(f))
    if len(trials) != len(members) or {r["receipt"] for r in trials} != set(members):
        raise ValueError("Trial list changed")
    for r in trials:
        if json.loads(r["params"]) != members[r["receipt"]][0]:
            raise ValueError("Result does not refer to the roster parameters")
    test = [r for r in trials if r["stage"] == "deployment"]
    if len(test) != 128:
        raise ValueError("Unexpected deployment size")
    for method in ("mechanical", "M0", "M1", "M2", "disabled"):
        picks = [r for r in test if int(r["rank_" + method]) <= 2]
        wins = {(r["family"], r["block"]) for r in picks if int(r["ok"])}
        radial = [r for r in picks if r["family"] == "lift" and json.loads(r["params"])[0] == 0]
        print(method, "pools solved", len(wins), "radial Lift picks", len(radial))
    for level in ("hard", "medium"):
        best = max((r for r in test if r["family"] == "lift" and r["level"] == level and int(r["ok"])),
                   key=lambda r: float(r["raw"]))
        print(level, "block", best["block"], "zero-based proposal index", members[best["receipt"]][1],
              "height", best["raw"], "M0 and M2 ranks", best["rank_M0"], best["rank_M2"])


if __name__ == "__main__":
    main()
