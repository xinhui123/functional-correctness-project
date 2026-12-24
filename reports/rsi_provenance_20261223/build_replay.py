"""Build a stand-alone replay from the local study commitments, without query receipts."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "outputs/fast/rsitest"
FEATURES = ("family", "level", "geometry", "params", "parts")
LABELS = ("ok", "quality")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Commitment mismatch for {path}")
    return raw.decode("utf-8-sig")


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def definitions(source, names):
    """Copy the exact top-level definitions. Omit game, filesystem and CLI dependencies."""
    lines = source.splitlines(keepends=True)
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            name = node.name
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        else:
            continue
        if name in names:
            found[name] = "".join(lines[node.lineno - 1:node.end_lineno])
    return "\n\n".join(found[name] for name in names)


def subset(rows, keys):
    return [{key: row[key] for key in keys} for row in rows]


def main():
    release = json.loads((LAB / "release.json").read_text(encoding="utf-8-sig"))
    contract = json.loads(checked(LAB / "contract.json", release["contract"]))

    def locked(path):
        return checked(path, contract["files"][path.relative_to(ROOT).as_posix()])

    def source(name):
        return locked(ROOT / "code/scripts" / name)

    hist = LAB / "development"
    raw = json.loads(locked(hist / "evidence.json"))
    history = {name: subset(rows, FEATURES + LABELS) for name, rows in raw.items()}
    inputs = dict(history=history, calibration={}, queries={})
    expected = {}
    rosters = {}
    for key in contract["files"]:
        if key.endswith("/roster.json"):
            pool = json.loads(locked(ROOT / key))
            rosters[digest(pool)] = pool
    for seed in contract["seeds"]:
        for step in (1, 2):
            path = hist / str(seed) / f"edit{step}.json"
            expected[f"{seed}/edit{step}"] = digest(json.loads(locked(path)))
    for family, commitment in release["decisions"].items():
        doc = json.loads(checked(LAB / f"{family}_locked.json", commitment))
        if doc["contract"] != release["contract"]:
            raise ValueError("Order file belongs to a different study")
        inputs["calibration"][family] = [subset(g, FEATURES + LABELS) for g in doc["calibration"]]
        expected[family + "/selection"] = digest(doc["learning"])
        queries = inputs["queries"][family] = {}
        for key, block in doc["blocks"].items():
            # Identify the sealed roster by digest, independently of the scored game directories.
            pool = rosters[block["roster"]]
            queries[key] = subset(pool, FEATURES + ("block",))
            expected[f"{family}/{key}"] = digest(block["orders"])

    bundle = {
        "__main__.py": (HERE / "run_replay.py").read_text(encoding="utf-8"),
        "recursive_policy.py": source("recursive_policy.py"),
        "rsi_improver.py": source("rsi_improver.py"),
        "inputs.json": json.dumps(inputs, allow_nan=False),
        "checksums.json": json.dumps(expected, indent=2),
        "requirements.txt": "numpy==2.5.4\nscipy==1.18.1\n",
        "README.txt": "Run python -B replay.zip with Python 3.12 and the listed dependencies.\n"
                      "The replay uses recorded training inputs and unlabeled candidate features.\n"
                      "It checks edit traces, learned choices and orders. It does not generate machines or run physics.\n",
    }
    modules = {
        "recursive_trials.py": ("WIDTH", "SEED", "stable_seed"),
        "recursive_lineage.py": ("SEEDS", "PROBES", "CHECKS", "split", "episodes", "apply", "probe", "judge", "lineage"),
        "recursive_experiment.py": ("policies", "order_block"),
    }
    for filename, names in modules.items():
        bundle["__main__.py"] += f"\n\n# Copied from {filename}\n" + definitions(source(filename), names)
    bundle["__main__.py"] += "\n\nif __name__ == '__main__':\n    main()\n"
    with ZipFile(HERE / "replay.zip", "w") as archive:
        for name, content in bundle.items():
            archive.writestr(ZipInfo(name), content.encode(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    main()
