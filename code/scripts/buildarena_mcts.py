"""Seeded random search, UCT and evolutionary update rules. All operations run locally."""
import hashlib
import json
import math
import random
from dataclasses import dataclass, field

from buildarena_mcts_design import Finish


ARMS = ("random", "uct", "static_heuristic", "fixed_rule", "evolved_rule")
INITIAL = (0.9, 0.65, 0.55, 0.2)
OPERATORS = ("ema50", "ema85", "sign", "clip", "center", "scale2")


def seed_for(*items):
    digest = hashlib.sha256(json.dumps(items, separators=(",", ":")).encode()).digest()
    return int.from_bytes(digest[:8], "big")


def mutate(rule, rng):
    """Insert, replace or remove an instruction in a bounded unary expression tree."""
    variants = set()
    for i in range(len(rule) + 1):
        for op in OPERATORS:
            if len(rule) < 4:
                variants.add((*rule[:i], op, *rule[i:]))
            if i < len(rule):
                variants.add((*rule[:i], op, *rule[i+1:]))
        if i < len(rule):
            variants.add((*rule[:i], *rule[i+1:]))
    variants.discard(tuple(rule))
    return list(rng.choice(sorted(variants)))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def update(weights, memory, rule, features, reward):
    """Predict rollout reward from its mean attachment features, then transform the residual update."""
    prediction = 1 / (1 + math.exp(-dot(weights, features)))
    signal = [(reward - prediction) * feature for feature in features]
    for index, operation in enumerate(rule):
        if operation in ("ema50", "ema85"):
            decay = 0.5 if operation == "ema50" else 0.85
            previous = memory.get(index, (0.,) * len(signal))
            signal = [decay * old + (1 - decay) * new for old, new in zip(previous, signal)]
            memory[index] = signal.copy()
        elif operation == "clip":
            signal = [min(.12, max(-.12, x)) for x in signal]
        elif operation == "sign":
            signal = [(x > 0) - (x < 0) for x in signal]
        elif operation == "center":
            mean = sum(signal) / len(signal)
            signal = [x - mean for x in signal]
        elif operation == "scale2":
            signal = [2*x for x in signal]
        else:
            raise ValueError(f"Unknown rule instruction {operation!r}")
    return tuple(max(-3., min(3., w + .65 * d)) for w, d in zip(weights, signal))


@dataclass
class Node:
    visits: int = 0
    total: float = 0.
    children: dict = field(default_factory=dict)


@dataclass
class Proposal:
    design: dict | None
    key: str
    features: tuple
    path: list
    depth: int


def design_key(design):
    """Canonicalize attachment order while preserving graph edges, brace endpoints, poses and controls."""
    def graph(nodes):
        labels = {}
        for n in nodes:
            if "parent" in n:
                item = {**n, "parent": labels[n["parent"]]}
            elif "ends" in n:
                ends = sorted((labels[e["block"]], e["face"]) for e in n["ends"])
                item = {**n, "ends": ends}
            else:
                item = dict(n)
            del item["id"]
            labels[n["id"]] = hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()
        return sorted(labels.values()), labels
    if "components" in design:
        engine, e = graph(design["components"]["engine"])
        chassis, c = graph(design["components"]["chassis"])
        joins = [{**j, "engine_block": e[j["engine_block"]], "chassis_block": c[j["chassis_block"]]}
                 for j in design["joins"]]
        payload = [engine, chassis, design["placements"], joins]
    else:
        parts, ids = graph(design["nodes"])
        keys = sorted((ids[b["block_id"]], b["action"], b["key"]) for b in design.get("control_config", []))
        payload = [parts, keys, design.get("control_sequence", [])]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


class Search:
    def __init__(self, space, arm, seed, rule=()):
        self.space, self.arm, self.rule = space, arm, tuple(rule)
        self.rng = random.Random(seed)
        self.weights, self.memory, self.root = INITIAL, {}, Node()
        self.guided = arm not in ("random", "uct")

    def sample(self, choices):
        finish = [c for c in choices if isinstance(c.action, Finish)]
        if finish:
            growing = [c for c in choices if not isinstance(c.action, Finish)]
            if not growing or self.rng.random() < .16:
                return self.rng.choice(finish)
            choices = growing
        if not self.guided or self.rng.random() < .10:
            return self.rng.choice(choices)
        masses = [math.exp(2.4 * dot(self.weights, c.features)) for c in choices]
        return self.rng.choices(choices, weights=masses)[0]

    def propose(self):
        parts, node = self.space.root, self.root
        path, feature_rows = [node], []
        in_tree = self.arm != "random"
        for _ in range(self.space.limit + 8):
            choices = self.space.choices(parts)
            if not choices:
                break
            if in_tree:
                untried = [c for c in choices if c.action not in node.children]
                cap = max(1, math.floor(1.25 * math.sqrt(node.visits + 1)))
                if untried and len(node.children) < cap:
                    choice = self.sample(untried)
                    child = node.children[choice.action] = Node()
                    in_tree = False
                else:
                    def priority(c):
                        child = node.children[c.action]
                        if not child.visits:
                            return math.inf
                        bias = .2 * dot(self.weights, c.features) / (child.visits + 1) if self.guided else 0.
                        return (child.total / child.visits
                                + math.sqrt(2 * math.log(max(1, node.visits)) / child.visits) + bias)
                    choice = max((c for c in choices if c.action in node.children), key=priority)
                    child = node.children[choice.action]
                node = child
                path.append(node)
            else:
                choice = self.sample(choices)
            if isinstance(choice.action, Finish):
                design = self.space.export(parts, choice.action.option)
                features = tuple(sum(row[i] for row in feature_rows)/max(1, len(feature_rows))
                                 for i in range(len(INITIAL)))
                return Proposal(design, design_key(design), features, path, len(path)-1)
            feature_rows.append(tuple(2*x-1 for x in choice.features))
            parts += (choice.action,)
        return Proposal(None, "", (0.,)*len(INITIAL), path, len(path)-1)

    def observe(self, proposal, reward, learn=True):
        if not math.isfinite(reward) or not 0 <= reward <= 1:
            raise ValueError("Search reward must be finite and in [0, 1].")
        for node in proposal.path:
            node.visits += 1
            node.total += reward
        if learn and self.arm in ("fixed_rule", "evolved_rule", "parent", "challenger"):
            self.weights = update(self.weights, self.memory, self.rule, proposal.features, reward)


def transport_route(rows, target, level, tolerance=2.):
    # Native CSV columns are time, id, x, vertical z, horizontal y.
    path = sorted((float(r[0]), float(r[2]), float(r[4])) for r in rows if len(r) == 5 and r[1] == target)
    if not path:
        raise ValueError(f"No position samples for the native Transport target {target}.")
    closest = min(math.hypot(x-10, y-10) for _, x, y in path)
    arrival = next((t for t, x, y in path if math.hypot(x-10, y-10) <= tolerance), None)
    following = [(t, math.hypot(x, y)) for t, x, y in path if arrival is not None and t > arrival]
    returned = next((t for t, distance in following if distance <= tolerance), None)
    scale = math.sqrt(200)
    outward = max(0., 1 - closest/scale)
    home = max(0., 1 - min((d for _, d in following), default=scale)/scale)
    return dict(target=target, tolerance=tolerance, arrived_at=arrival, returned_at=returned,
                route_complete=arrival is not None and (level != "hard" or returned is not None),
                progress=(outward + home)/2 if level == "hard" else outward)


def objective(task, level, analysis, parts, limit, route=None):
    if task == "support":
        progress = analysis["hold_time_above_threshold"] / 2
    elif task == "transport":
        progress = route["progress"]
    elif level == "soft":
        progress = analysis["effective_propulsion_force"]
    else:
        progress = min(analysis["max_height"] / 30, analysis["elevation_change"] / 5)
    if not math.isfinite(progress):
        raise ValueError("Native scorer returned non-finite progress.")
    progress = max(0., min(1., progress))
    reward = .8 + .2 * max(0., 1-parts/limit) if analysis["pass"] else .7*progress
    return dict(passed=bool(analysis["pass"]), flagged=bool(analysis.get("hacked")),
                reward=reward, progress=progress, parts=parts, route=route)
