"""Primitive, grid-aligned BuildArena construction grammar. Coordinates are east, north, up."""
from dataclasses import dataclass
from math import ceil


TASKS = ("support", "lift", "transport")
LEVELS = ("soft", "medium", "hard")
WOOD, WHEEL, JET, HEAT = "Small Wooden Block", "Powered Wheel", "Water Cannon", "Torch"
ROOT = "Starting Block"
DIRECTIONS = {"east": (1, 0, 0), "west": (-1, 0, 0), "north": (0, 1, 0),
              "south": (0, -1, 0), "up": (0, 0, 1), "down": (0, 0, -1)}
GAPS = {"soft": 5, "medium": 10, "hard": 20}


@dataclass(frozen=True)
class Part:
    kind: str
    scope: str
    cell: tuple
    parent: int = -1
    face: str = ""
    twist: int = 0


@dataclass(frozen=True)
class Finish:
    option: int


@dataclass(frozen=True)
class Choice:
    action: Part | Finish
    features: tuple


def neighbor(cell, face):
    return tuple(v + step for v, step in zip(cell, DIRECTIONS[face]))


class TaskSpace:
    """All methods share the same ranges, eligible actions and native geometry validation."""
    def __init__(self, task, level):
        self.task, self.level = task, level
        tier = LEVELS.index(level)
        self.gap = GAPS[level]
        self.minimum, self.limit = {
            "support": ((7, 13, 23)[tier], (18, 29, 47)[tier]),
            "transport": ((7, 10, 12)[tier], (14, 20, 26)[tier]),
            "lift": ((3, 4, 6)[tier], (9, 12, 15)[tier]),
        }[task]
        self.modular = (task, level) == ("lift", "hard")
        self.root = (Part(ROOT, "engine" if self.modular else "body", (0, 0, 0)),)
        if self.modular:
            self.root += (Part(ROOT, "chassis", (0, 0, 0)),)

    def choices(self, parts):
        woods = [p for p in parts if p.kind in (WOOD, ROOT)]
        solid = {(p.scope, p.cell) for p in woods}
        occupied = {(p.scope, p.cell) for p in parts}
        wheels = [p for p in parts if p.kind == WHEEL]
        jets = [p for p in parts if p.kind == JET]
        heaters = [p for p in parts if p.kind == HEAT]
        has_chassis = any(p.scope == "chassis" and p.kind == WOOD for p in parts)
        can_finish = (len(parts) >= self.minimum
                      and (self.task != "transport" or (len(wheels) >= 4 and len({w.face for w in wheels}) == 2))
                      and (self.task != "lift" or (jets and (not self.modular or has_chassis))))
        result = []
        if can_finish:
            options = {"support": 2, "lift": 1, "transport": 6}[self.task]
            for opt in range(options):
                result.append(Choice(Finish(opt), (0.4, 0.45, 0.4, 1.0)))
        if len(parts) >= self.limit and can_finish:
            return result
        ys = [p.cell[1] for p in woods]
        low, high = min(ys), max(ys)
        for idx, parent in enumerate(parts):
            if parent.kind not in (WOOD, ROOT):
                continue
            for face in DIRECTIONS:
                x, y, z = cell = neighbor(parent.cell, face)
                if (parent.scope, cell) in occupied:
                    continue
                if self.task == "support":
                    if abs(x) > 2 or abs(y) > ceil(self.gap/2) + 2 or z not in (0, 1):
                        continue
                    extending = y > high or y < low
                    balanced = (y > high and high <= -low) or (y < low and -low <= high)
                    neighbors = sum((parent.scope, neighbor(cell, d)) in solid for d in DIRECTIONS)
                    features = (float(extending), float(balanced), min(1., neighbors / 3), float(z == 0))
                    result.append(Choice(Part(WOOD, parent.scope, cell, idx, face), features))
                elif self.task == "transport":
                    if z not in (0, 1) or abs(y) > (3 if self.level == "soft" else 5) or abs(x) > 3:
                        continue
                    # Reserve the neighboring cells swept by each exterior wheel.
                    if any(w.cell[0] == x and abs(w.cell[1] - y) <= 1 for w in wheels):
                        continue
                    side_face = z == 0 and face in ("east", "west") and abs(x) > abs(parent.cell[0])
                    if side_face and sum(w.face == face for w in wheels) < 3 and all(
                            (parent.scope, (x, y + dy, 0)) not in solid for dy in (-1, 1)):
                        opposite = any(w.cell[0] == -x and w.cell[1] == y for w in wheels)
                        f = (float(len(wheels) < 4), float(opposite), min(1., abs(y)/2), 0.65)
                        result.append(Choice(Part(WHEEL, parent.scope, cell, idx, face), f))
                    if len(parts) < self.limit or len(wheels) < 4:
                        f = (float(y < low or y > high), float((parent.scope, (-x, y, z)) in solid),
                             float(abs(x) <= 1 and abs(y) <= 3), 0.4)
                        result.append(Choice(Part(WOOD, parent.scope, cell, idx, face), f))
                else:
                    heights = (0, 1) if parent.scope == "engine" else (-1, 0) if parent.scope == "chassis" else (-1, 0, 1)
                    if z not in heights or max(abs(x), abs(y)) > 2:
                        continue
                    opposing = (parent.scope, (-x, -y, 0)) in occupied
                    if len(parts) < self.limit or (parent.scope == "chassis" and not has_chassis):
                        f = (0.35, float(opposing), float(not has_chassis and parent.scope == "chassis"), 0.45)
                        result.append(Choice(Part(WOOD, parent.scope, cell, idx, face), f))
                    if parent.scope == "chassis":
                        continue
                    for kind, existing in ((JET, jets), (HEAT, heaters)):
                        if len(existing) >= 3 or (len(parts) >= self.limit and (kind != JET or jets)):
                            continue
                        for twist in (0, 90, 180, 270):
                            other = heaters if kind == JET else jets
                            near = any(sum(abs(a-b) for a, b in zip(q.cell, cell)) <= 2 for q in other)
                            # Mounting twist is visible to the learner before the rollout is scored.
                            f = (float(not existing), float(opposing), float(near), (270-twist)/270)
                            result.append(Choice(Part(kind, parent.scope, cell, idx, face, twist), f))
        if self.task == "transport" and len(parts) >= self.limit - 2 and not can_finish:
            mounts = [c for c in result if c.action.kind == WHEEL]
            if mounts:
                return mounts
        return result

    def export(self, parts, option):
        """Local node IDs follow the actual attachment order, including in the two Lift trees."""
        components, ids = {}, {}
        for index, part in enumerate(parts):
            nodes = components.setdefault(part.scope, [])
            number = ids[index] = len(nodes) + 1
            node = {"id": number}
            if part.kind != ROOT:
                node.update(block=part.kind, parent=ids[part.parent], face=part.face)
                if part.twist:
                    node["twist"] = part.twist
            nodes.append(node)
        design = {"name": self.task, "summary": "Programmatic primitive attachment search", "checks": []}
        if self.modular:
            design.update(components=components,
                          placements={"engine": {"position": [0, 0, 0], "rotation": [0, 0, 0]},
                                      # Machine.shift replays its translated start in Unity axes (X, up, north).
                                      "chassis": {"position": [0, -3, 0], "rotation": [0, 0, 0]}},
                          joins=[{"engine_block": 1, "engine_face": "down", "chassis_block": 1,
                                  "chassis_face": "up", "connector": "Brace"}])
        else:
            design["nodes"] = components["body"]
        if self.task == "support" and option == 1:
            # Choose an exposed pair in the constructed graph. No stored truss or machine is used.
            solid = {p.cell for p in parts}
            tops = [i for i, p in enumerate(parts) if neighbor(p.cell, "up") not in solid]
            if len(tops) >= 2:
                a = min(tops, key=lambda i: parts[i].cell[1])
                b = max(tops, key=lambda i: parts[i].cell[1])
                if a != b:
                    design["nodes"].append({"id": len(parts)+1, "connector": "Brace",
                                            "ends": [{"block": ids[i], "face": "up"} for i in (a, b)]})
        if self.task == "transport":
            bindings, sequence = [], []
            groups = set()
            for i, p in enumerate(parts):
                if p.kind != WHEEL:
                    continue
                side = int(p.face == "east")
                groups.add(side)
                for reverse in (0, 1):
                    action = "spinning_backward" if side ^ reverse else "spinning_forward"
                    bindings.append({"block_id": ids[i], "action": action, "key": f"Alpha{1+side+2*reverse}"})
            for side in sorted(groups):
                delay = (option % 3 + 1) * 0.6 if side == option // 3 else 0
                sequence.append({"motion_action": "outbound", "time": 2 + delay,
                                 "hold_for": 11 - delay, "key": f"Alpha{1+side}"})
                if self.level == "hard":
                    sequence.append({"motion_action": "return", "time": 15,
                                     "hold_for": 11 - delay, "key": f"Alpha{3+side}"})
            design.update(control_config=bindings, control_sequence=sorted(sequence, key=lambda s: s["time"]))
        return design
