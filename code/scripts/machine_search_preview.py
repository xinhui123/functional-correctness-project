"""Offline beam search over mechanism edits. Only native construction runs here."""
import argparse
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from buildarena_mcts_design import TaskSpace, WOOD, Part, neighbor


def beam(root, *, depth, width):
    """Expand each configuration once, keeping the shortest edit path and all finalists."""
    if min(depth, width) < 1:
        raise ValueError("Depth and width must be positive.")
    paths = {root: ()}
    frontier = [root]
    trace = []
    for ply in range(1, depth + 1):
        layer = []
        duplicates = 0
        for parent in frontier:
            for action, child in parent.moves():
                if child in paths:
                    duplicates += 1
                    continue
                paths[child] = paths[parent] + (action,)
                layer.append(child)
        frontier = sorted(layer, key=lambda state: state.priority(), reverse=True)[:width]
        trace.append(dict(depth=ply, new=len(layer), duplicates=duplicates, kept=len(frontier)))
        if not frontier:
            break
    ordered = sorted((s for s in paths if s.complete()), key=lambda s: s.priority(), reverse=True)
    return [(state, paths[state]) for state in ordered], trace


@dataclass(frozen=True)
class Bridge:
    """Support L3. A centre beam grows symmetrically, with an optional load pad and brace."""
    reach: int = 0
    pad: bool = False
    brace: bool = False

    def moves(self):
        for length in (3, 4, 6):
            if self.reach + length <= 12:
                yield f"extend each end by {length}", replace(self, reach=self.reach + length)
        if self.reach and not self.pad:
            yield "widen centre to 3 x 3", replace(self, pad=True)
        if self.reach and not self.brace:
            yield "brace the two ends", replace(self, brace=True)

    def complete(self):
        # The existing Support grammar requires 23 wooden/root blocks before Finish.
        return self.reach >= 10 and 1 + 2 * self.reach + 6 * self.pad >= 23

    def priority(self):
        # Both banks start at |y|=10. Prefer a block beyond each edge, then cargo coverage.
        return min(self.reach, 11), self.pad, self.brace, -self.reach

    def family(self):
        return self.brace

    def program(self):
        space = TaskSpace("support", "hard")
        parts = list(space.root)

        def extend(start, face, count):
            for _ in range(count):
                parts.append(Part(WOOD, "body", neighbor(parts[start].cell, face), start, face))
                start = len(parts) - 1
            return start

        for direction in ("north", "south"):
            extend(0, direction, self.reach)
        if self.pad:
            for side in ("east", "west"):
                centre = extend(0, side, 1)
                for direction in ("north", "south"):
                    extend(centre, direction, 1)
        return space.export(tuple(parts), int(self.brace))


@dataclass(frozen=True)
class Car:
    """Movement L1. Each axle has equal left and right stacks of auto-powered wheels."""
    front: int = 1
    rear: int = 1
    outer: bool = True

    def moves(self):
        for f, r, label in ((1, 1, "both axles"), (1, 0, "front axle"), (0, 1, "rear axle")):
            if max(self.front + f, self.rear + r) <= 5:
                yield f"add a wheel pair to {label}", replace(self, front=self.front + f, rear=self.rear + r)
        if self.outer:
            yield "use inner axle sockets", replace(self, outer=False)

    def complete(self):
        return True

    def priority(self):
        # A deliberately simple ordering hypothesis. Only the game measures displacement.
        return -abs(self.front - self.rear), min(self.front, self.rear), self.outer

    def family(self):
        return self.front + self.rear

    def program(self):
        from besiegefield_core import fixture

        tree = fixture()[:3]
        for axle, layers in enumerate((self.front, self.rear), start=1):
            for socket in ((2, 4) if self.outer else (1, 3)):
                parent = axle
                for _ in range(layers):
                    tree.append(dict(id="2", order_id=len(tree), parent=parent,
                                     bp_id=socket if parent == axle else 0))
                    parent = len(tree) - 1
        return tree


def compile_offline(root, directory, program):
    """Use the real exporters in disposable folders. Never enter a Game context."""
    if isinstance(root, Bridge):
        from buildarena_mcts_physics import prepare

        job = prepare(directory, directory / "candidate", TaskSpace("support", "hard"), program, 0)
        if job["status"] == "invalid":
            return None
        if job["status"] != "prepared":
            raise RuntimeError(f"Unexpected BuildArena status {job['status']}")
        # Support preprocessing adds the benchmark ballast to prepared_bsg.
        # Count the original machine before that load is added.
        machine_file = job["machine_bsg"]
    elif isinstance(root, Car):
        from besiegefield_tasks import compile_candidate
        from besiegefield_windows_tasks import catalog

        try:
            job = compile_candidate(program, catalog()["car/car_level1"], directory, "preview")
        except ValueError as error:
            if str(error).startswith("Original geometric validator:"):
                return None
            raise
        machine_file = job["prepared_bsg"]
    else:
        raise TypeError(f"No compiler for {type(root).__name__}")
    blocks = ElementTree.parse(machine_file).findall("./Blocks/Block")
    if len(blocks) != job["parts"]:
        raise RuntimeError("Exported block count differs from native construction.")
    return len(blocks)


def preview(root, *, width, depth, limit, compiler=compile_offline):
    if limit < 1:
        raise ValueError("Shortlist length must be positive.")
    ordered, trace = beam(root, width=width, depth=depth)
    selected, families = [], set()
    rejected = 0
    # Take one per family first. Fill unused slots from the remaining ranked designs.
    first, deferred = [], []
    for state, path in ordered:
        if state.family() in families:
            deferred.append((state, path))
            continue
        families.add(state.family())
        first.append((state, path))
    for state, path in first + deferred:
        program = state.program()
        with TemporaryDirectory() as tmp:
            parts = compiler(root, Path(tmp), program)
        if parts is None:
            rejected += 1
            continue
        payload = json.dumps(program, sort_keys=True, separators=(",", ":")).encode()
        selected.append(dict(parameters=asdict(state), moves=path, parts=parts,
                             program_sha256=hashlib.sha256(payload).hexdigest(), program=program))
        if len(selected) == limit:
            break
    return dict(layers=trace, complete_configurations=len(ordered), native_rejections=rejected,
                shortlist=selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=6)
    parser.add_argument("--depth", type=int, default=5)
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--output", type=Path, help="Optional new JSON file. Defaults to stdout.")
    args = parser.parse_args()
    results = dict(stage="offline construction only", width=args.width, depth=args.depth,
                   limit=args.limit, physics_trials=0, model_calls=0)
    for name, root in (("support_l3", Bridge()), ("movement_l1", Car())):
        results[name] = preview(root, width=args.width, depth=args.depth, limit=args.limit)
    data = json.dumps(results, indent=2)
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(data + "\n")
        print(args.output)
    else:
        print(data)


if __name__ == "__main__":
    main()
