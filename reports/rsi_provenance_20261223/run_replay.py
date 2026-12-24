"""Entry point template. build_replay.py appends the original decision functions."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import random
from statistics import mean
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import recursive_policy as pol
from rsi_improver import digest


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def resource(name):
    root = Path(__file__).resolve().parent
    if root.is_dir():
        return read(root / name)
    with ZipFile(root) as archive:
        return json.loads(archive.read(name))


def frozen(path, value):
    with path.open("x", encoding="utf-8") as out:
        json.dump(value, out, allow_nan=False)


def top_ties(trace):
    ranking = trace["ranking"]
    return [name for name, score in ranking if score == ranking[0][1]]


def compute(inputs):
    decisions = {}
    for group in inputs["history"].values():
        for row in group:
            # The original split log requires a row ID. No local paths are distributed.
            row["receipt"] = row["geometry"]
    for seed in SEEDS:
        lineage(seed, inputs["history"])
        for step in (1, 2):
            event = read(HIST / str(seed) / f"edit{step}.json")
            decisions[f"{seed}/edit{step}"] = digest(event)
            print(seed, step, event["selected_cases"][0], event["outcome"], "leaders", top_ties(event))
    count = 0
    for family, groups in inputs["calibration"].items():
        learned = policies(groups)
        decisions[family + "/selection"] = digest(learned)
        for model, trace in learned["selection"][str(SEEDS[0])]["traces"].items():
            print(family, model, "leaders", top_ties(trace))
        for key, query in inputs["queries"][family].items():
            required = {"family", "level", "geometry", "params", "parts", "block"}
            if any(set(row) != required for row in query):
                raise ValueError("Unexpected field in deployment input")
            orders = order_block(groups, query, learned["selection"])
            count += sum(len(methods) for methods in orders.values())
            decisions[f"{family}/{key}"] = digest(orders)
            if "--show-orders" in sys.argv:
                print(family, key, json.dumps(orders))
    return decisions, count


def main():
    global HIST
    with TemporaryDirectory(prefix="rsi-decisions-") as folder:
        HIST = Path(folder)
        actual, count = compute(resource("inputs.json"))
    # No archived decisions or checksums are used to select an edit or order.
    reference = resource("checksums.json")
    wrong = sorted(k for k in actual.keys() | reference.keys() if actual.get(k) != reference.get(k))
    if wrong or count != 720:
        raise ValueError(f"Replay differed at {wrong} with {count} orders")
    print(f"Verified {2 * len(SEEDS)} edit traces, both calibration decisions and {count} orders.")
