"""Offline, geometry-only ranking checks against stored physical observations.

The training inputs come from pre-simulation machine exports or construction
programs. No capture, activation, measured action or file identifier is a feature.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from xml.etree import ElementTree as ET

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.stats import spearmanr

from buildarena_routing_archive import archived_path, read

ROOT = Path(__file__).resolve().parents[2]
OBSERVER = ROOT / "outputs/buildarena_observer"
BF = ROOT / "outputs/bf30/20261202_172036_647e6e/manifest.json"
WEIGHTS = {0: .25, 15: .3, 7: .5, 56: 1.5, 47: 1., 2: 1., 45: .4}
GAPS = {"soft": 5, "medium": 10, "hard": 20}


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def vec(element, axes="xyz"):
    return np.array([float(element.attrib[a]) for a in axes])


def geometry(path):
    """Unity Y is vertical. Quaternions q and -q give the same rotation."""
    parts = ET.parse(path).findall("./Blocks/Block")
    kind = np.array([int(b.get("id")) for b in parts])
    origins = np.array([vec(b.find("Transform/Position")) for b in parts])
    rot = Rotation.from_quat([vec(b.find("Transform/Rotation"), "xyzw") for b in parts])
    up = rot.apply([0., 1., 0.])
    normal = rot.apply([0., 0., 1.])
    centres = origins.copy()
    offset = np.isin(kind, [15, 47, 56])
    centres[offset] += .5 * normal[offset]
    connectors = np.isin(kind, [7, 45])
    ends = np.zeros_like(origins)
    for i in np.flatnonzero(connectors):
        end = parts[i].find("Data/Vector3[@key='end-position']")
        ends[i] = rot[i].apply([float(end.findtext(a)) for a in "XYZ"])
        centres[i] += .5 * ends[i]
    # Exclude names and GUIDs. This grouping deliberately merges identical poses
    # even when authored in a different order or translated as a whole.
    matrix = np.column_stack([kind, origins - origins.min(0), normal, up, ends])
    key = digest(sorted(map(tuple, np.rint(matrix * 10000).astype(int).tolist())))
    return key, kind, centres, up, ends


def build_features(path, task, level):
    key, kind, pos, up, ends = geometry(path)
    wood = np.isin(kind, [0, 15])
    brace = kind == 7
    mass = np.array([WEIGHTS[int(k)] for k in kind])
    x, y, z = np.ptp(pos[wood], axis=0)
    if task == "transport":
        wheels = kind == 2
        if wheels.sum() < 4:
            raise ValueError('Transport needs at least four powered wheels')
        span = np.ptp(pos[wheels],axis=0)
        features = [len(kind),wheels.sum(),mass.sum(),x,y,z,span[0],span[2]]
    elif task == "support":
        along = 2 if z > GAPS[level] or z > x else 0
        span, width = (z, x) if along == 2 else (x, z)
        support = pos[wood] - pos[wood].mean(0)
        left, right = np.sum(support[:, along] <= -GAPS[level]/2), np.sum(support[:, along] >= GAPS[level]/2)
        diagonals = np.abs(ends[brace])
        long = diagonals[:, along]
        vertical = diagonals[:, 1]
        angled = (vertical > .4) & (long > .4)
        pad = np.sum((np.abs(support[:, along]) < 1.6) & (np.abs(support[:, 2-along]) < 1.6))
        features = [span/GAPS[level], min(left, right), min(width, 4), y, pad,
                    len(kind), brace.sum(), angled.sum(), long.sum()/GAPS[level],
                    vertical[angled].sum(), np.sum(long >= GAPS[level]*.45)]
    elif task == "lift":
        jets, heaters = kind == 56, kind == 47
        # Local -Y is the cannon outlet. Local +Y is the torch flame direction.
        inlet = pos[jets] + .75 * up[jets]
        hot = pos[heaters] + up[heaters]
        proximity = np.zeros(len(inlet))
        if len(hot):
            distances = np.linalg.norm(inlet[:, None] - hot, axis=2)
            proximity = np.exp(-np.square(distances.min(1)/.6))
        force = (1.6 + (13.76 - 1.6)*proximity[:, None]) * up[jets]
        torque = np.cross(pos[jets] - np.average(pos, weights=mass, axis=0), force).sum(0)
        total = force.sum(0) / mass.sum()
        features = [len(kind), brace.sum(), jets.sum(), heaters.sum(), mass.sum(), y,
                    np.sum(up[jets, 1] > .95), proximity.sum(), total[1],
                    np.linalg.norm(total[[0, 2]]), np.linalg.norm(torque)/mass.sum()]
    else:
        raise ValueError(task)
    return key, len(kind), np.array(features, dtype=float)


def car_features(program):
    """Structure only. Index-free labels make sibling permutations one group."""
    labels, stacks = [], []
    kinds = Counter(str(b["id"]) for b in program)
    for b in program:
        k = str(b["id"])
        if "parent_a" in b:
            ends = [(labels[b["parent_"+s]], b["bp_id_"+s]) for s in "ab"]
            labels.append(digest([k, sorted(ends)]))
            stacks.append(0)
        else:
            p = b["parent"]
            labels.append(digest([k, labels[p] if p >= 0 else "", b["bp_id"]]))
            stacks.append(1 + stacks[p] if k == "2" and p >= 0 else 0)
    wheels, n = kinds["2"], len(program)
    features = [n, wheels, wheels/n, max(stacks), kinds["1"], kinds["15"], kinds["9"],
                kinds["35"], kinds["16"], sum(v == 1 for v in stacks)]
    return digest(sorted(labels)), n, np.array(features, dtype=float)


def load_observations():
    excluded = Counter()
    rows = []
    if shutil.which("rg"):
        names = subprocess.check_output(["rg", "--files", "-uu", "-g", "manifest.json", str(OBSERVER)])
        files = sorted(Path(s) for s in names.decode().splitlines())
    else:
        files = sorted(OBSERVER.rglob("manifest.json"))
    seen = set()
    for file in files:
        manifest = read(file)
        task, level = manifest.get("category"), manifest.get("level")
        if task not in ("support", "lift") or level not in GAPS or (task, level) == ("lift", "soft"):
            continue
        for r in manifest.get("revisions", []):
            a = r.get("analysis")
            if not a:
                continue
            if task == "lift" and r.get("scene_proof",{}).get("environment") != "barren_expanse":
                excluded["unverified_lift_scene"] += 1
                continue
            if (a.get("category"), a.get("level")) != (task, level):
                raise ValueError(f"Wrong archived setting at {file}")
            path = archived_path(ROOT, r.get("machine_bsg"))
            if not path or not path.is_file():
                excluded["missing_original_export"] += 1
                continue
            if a.get("hacked"):
                excluded["scorer_flag"] += 1
                continue
            ident = (task, level, r.get("raw_sha256") or path)
            if ident in seen:
                excluded["copied_capture"] += 1
                continue
            seen.add(ident)
            key, n, x = build_features(path, task, level)
            if n != a["num_blocks"]:
                raise ValueError(f"Part count mismatch at {file}")
            y = a["max_height" if task == "lift" else "ballast_max_weight_at_threshold"]
            rows.append(dict(task=task, level=level, parts=n, geometry=key, x=x.tolist(), y=y,
                             scene=r.get("scene_proof",{}).get("environment"),
                             lineage=file.parent.relative_to(ROOT).as_posix(), source=path.relative_to(ROOT).as_posix()))
    for job in read(BF)["jobs"]:
        if job["task"] not in [f"car/car_level{i}" for i in range(1, 5)]:
            continue
        for rev in job["revisions"]:
            if not rev.get("analysis"):
                continue
            key, n, x = car_features(rev["program"])
            rows.append(dict(task="movement", level=job["task"][-1], parts=n, geometry=key,
                             x=x.tolist(), y=rev["analysis"]["score"], lineage=job["id"], source=rev["id"]))
    return rows, dict(excluded)


def estimate(train, test):
    """Small log-linear ridge model. Clip extrapolation in standardized feature space."""
    X = np.array([r["x"] for r in train])
    y = np.log1p([max(0., r["y"]) for r in train])
    centre, scale = X.mean(0), X.std(0)
    scale[scale < 1e-8] = 1.
    A = (X - centre) / scale
    w = np.linalg.solve(A.T @ A + 5*np.eye(A.shape[1]), A.T @ (y - y.mean()))
    Z = (np.array([r["x"] for r in test]) - centre) / scale
    return np.clip(Z, -3, 3) @ w + y.mean()


def validate(rows):
    """Leave out entire connected groups of original starts and repeated geometries."""
    groups, parents = defaultdict(list), {}
    def find(x):
        parents.setdefault(x, x)
        while x != parents[x]:
            parents[x] = parents[parents[x]]
            x = parents[x]
        return x
    for row in rows:
        parents[find(row["lineage"])] = find(row["geometry"])
        groups[row["geometry"]].append(row)
    machines = [dict(g[0], y=float(np.mean([r["y"] for r in g])), group=find(k)) for k, g in groups.items()]
    folds = defaultdict(list)
    for m in machines:
        folds[m["group"]].append(m)
    info = dict(simulations=len(rows), geometries=len(machines), independent_groups=len(folds),
                parts_range=[min(r["parts"] for r in rows), max(r["parts"] for r in rows)],
                best_observed=max(r["y"] for r in rows), mean=float(np.mean([r["y"] for r in machines])))
    if len(folds) < 5 or len(machines) < 12 or len({m["y"] for m in machines}) < 3:
        return dict(info, status="insufficient independent data")
    bins = [[] for _ in range(5)]
    for members in sorted(folds.values(), key=lambda t: -len(t)):
        min(bins, key=len).extend(members)
    choices, random_means, largest, correlation, details = [], [], [], [], []
    for test in bins:
        train = [r for b in bins if b is not test for r in b]
        if {m["group"] for m in test} & {m["group"] for m in train}:
            raise AssertionError("Leaked geometry or revision lineage")
        pred = estimate(train, test)
        y = np.array([r["y"] for r in test])
        # Avoid rewarding a lucky tie-break among identical input vectors.
        picked = float(y[np.isclose(pred, max(pred))].mean())
        choices.append(picked)
        random_means.append(float(y.mean()))
        counts = np.array([r["parts"] for r in test])
        largest.append(float(y[counts == counts.max()].mean()))
        if len(y) >= 3 and np.ptp(y) and np.ptp(pred):
            correlation.append(float(spearmanr(y, pred).statistic))
        details.append(dict(n=len(test), selected=picked, largest=largest[-1],
                            uniform_mean=float(y.mean()), best=float(y.max())))
    return dict(info, status="retrospective", selected_mean=float(np.mean(choices)),
                uniform_mean=float(np.mean(random_means)), largest_mean=float(np.mean(largest)),
                wins=sum(a > b for a, b in zip(choices, random_means)),
                mean_within_fold_spearman=float(np.mean(correlation)) if correlation else None, folds=details)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    rows, excluded = load_observations()
    groups = defaultdict(list)
    for r in rows:
        groups[r["task"] + "_" + r["level"]].append(r)
    results = {k: validate(g) for k, g in sorted(groups.items())}
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in (("observations", rows), ("validation", dict(excluded=excluded, settings=results))):
        with (args.out/(name + ".json")).open("x", encoding="utf-8") as out:
            json.dump(data, out, indent=2, allow_nan=False)
    print(excluded)
    for name, info in results.items():
        print(name, {k:v for k,v in info.items() if k != "folds"})


if __name__ == "__main__":
    main()
