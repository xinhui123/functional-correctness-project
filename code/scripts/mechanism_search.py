"""Finite mechanical design spaces with cheap, dimensionless ordering functions.

The grids are independent proposals, not reconstructions of the colleague's code.
The search never attaches a height, load or distance to an untested machine.
"""
from functools import lru_cache
from heapq import heappush, heapreplace
from itertools import product
from math import ceil, hypot
import random
import time

import numpy as np

from machine_estimator import GAPS


WOOD = "Small Wooden Block"


class Tree:
    def __init__(self):
        self.nodes = [{"id": 1}]

    def add(self, parent, face, block=WOOD, *, twist=0, offset=None):
        number = len(self.nodes) + 1
        node = dict(id=number, parent=parent, face=face, block=block)
        if twist:
            node["twist"] = twist % 360
        if offset is not None:
            node["offset"] = offset
        self.nodes.append(node)
        return number

    def brace(self, a, b, face="up"):
        self.nodes.append(dict(id=len(self.nodes)+1, connector="Brace",
                               ends=[dict(block=i, face=face) for i in (a, b)]))

    def rail(self, centre, radius):
        rail = {0: centre}
        for sign, face in ((1, "north"), (-1, "south")):
            p = centre
            for j in range(1, radius+1):
                p = self.add(p, face)
                rail[sign*j] = p
        return rail


def lift_grid(level):
    # For each pair of opposite jets on a station, add a mirrored pair of torches.
    # Enumerate spacing, rail length, tilt and torch offset without building XML.
    hard = level == "hard"
    for pairs in range(1, 7):
        for stride in ((2, 4) if pairs > 1 else (2,)):
            for extension in range(3):
                radius = (pairs-1)*stride//2 + extension + (0 if hard else 1)
                for ties in ([1, 2, 3, 5] if hard else [0, -1, -2]):
                    if ties == 2 and radius == 0:
                        continue
                    if ties == 5 and radius == 0:
                        continue
                    stacked = hard or ties < 0
                    mass = .25 + .6*radius + 5*pairs
                    if hard:
                        mass += .25 + .6*radius + .5*ties
                    if ties < 0:
                        mass += .6*(radius+1) + (radius+1 if ties == -2 else 0)
                    # Torch tip and inlet coincide at separation 1.75 in the stacked
                    # approximation. Offset in the single rail is measured laterally.
                    if stacked:
                        heights = np.arange(165, 211)
                        shifts = np.arange(-12, 13, 3)
                    else:
                        heights = np.arange(30, 51)
                        shifts = np.arange(10, 36)
                    h, s, cant = np.meshgrid(heights, shifts, np.arange(-8, 9), indexing="ij")
                    h, s, cant = h.ravel(), s.ravel(), cant.ravel()
                    tilt = np.radians(cant)
                    if stacked:
                        miss2 = (h/100 - 1 - .75*np.cos(tilt))**2 + (s/100 - .75*np.sin(tilt))**2
                    else:
                        # Neighbouring torches sit one station away along the rail.
                        miss2 = (1-s/100 - .75*np.sin(tilt))**2 + (1-h/100-.75*np.cos(tilt))**2
                    heat = np.exp(-miss2/.3**2)
                    thrust = 2*pairs*(1.6 + 12.16*heat)*np.cos(tilt)
                    # Additional ties improve the ordering for long unsupported rails.
                    risk = (radius / (1 + ties))**2 if hard else (radius/5)**2
                    score = thrust / mass / (1 + .025*risk)
                    yield (pairs, stride, radius, ties), (h, s, cant), score


def lift_program(level, params):
    pairs, stride, radius, ties, height, shift, cant = params
    hard = level == "hard"
    stacked = hard or ties < 0
    body = Tree()
    heat = Tree() if hard else body
    rail = body.rail(1, radius)
    if hard:
        heater_rail = heat.rail(1, radius)
    elif stacked:
        heater_rail = body.rail(body.add(body.add(1, "up"), "up"), radius)
    else:
        heater_rail = rail
    for station in range(pairs):
        y = stride*station - (pairs-1)*stride//2
        for sign, side in ((1, "east"), (-1, "west")):
            body.add(rail[y], side, "Water Cannon", twist=(180 if y < 0 else 0) + cant)
            target = y if stacked else y+sign
            twist = (0 if target < 0 else 180) if stacked else (180 if target < 0 else 0)
            offset = ([0, sign*shift/100, 0 if hard else height/100-2] if stacked
                      else [0, -sign*shift/100, -height/100])
            heat.add(heater_rail[target], side, "Torch", twist=twist, offset=offset if any(offset) else None)
    design = dict(name="lift", summary="Paired water cannons with mirrored heater mounts", checks=[])
    if not hard:
        if ties == -2:
            for y in range(-radius, radius+1):
                body.brace(rail[y], heater_rail[y], "east" if y >= 0 else "west")
            body.brace(rail[0], heater_rail[0], "west")
        return dict(design, nodes=body.nodes)
    joins = []
    points = [(0, "up", "down")]
    if ties == 2:
        points = [(j, "up", "down") for j in (-radius, radius)]
    if ties >= 3:
        points += [(0, side, side) for side in ("east", "west")]
    if ties == 5:
        points += [(y, "up", "down") for y in (-radius, radius)]
    for y, lower, upper in points:
        joins.append(dict(engine_block=rail[y], chassis_block=heater_rail[y],
                          engine_face=lower, chassis_face=upper, connector="Brace"))
    return dict(design, components=dict(engine=body.nodes, chassis=heat.nodes),
                placements=dict(engine=dict(position=[0, 1, 0], rotation=[0, 0, 0]),
                                chassis=dict(position=[0, 1+height/100, 0], rotation=[0, 0, 0])),
                joins=joins)


@lru_cache(maxsize=None)
def stays(radius, height, count, pattern):
    """One side of a stayed bridge, reused across widths, ties and truss locations."""
    result = []
    for j in range(1, count+1):
        y = ceil(j*radius/count)
        level = height if pattern == 0 else ceil(j*height/count)
        result.append((y, level))
    return tuple(result)


def support_grid(level):
    gap = GAPS[level]
    for radius in range(gap//2+1, gap//2+7):
        for height in range(2, 10):
            # An axial member contributes a vertical term proportional to h²/L³.
            # Weight by squared distance from midspan to favour ties near bearings.
            for count, pattern in product(range(2, radius+1), (0, 1)):
                members = stays(radius, height, count, pattern)
                k = sum(h*h / hypot(y, h)**3 * (y/radius)**2 for y, h in members)
                for width in range(1, 6):
                    for lanes in range(1, width+1):
                        for top in (0, 1):
                            if (top and width-lanes < 1) or (not top and height > 3):
                                continue  # Leave a three-wide opening for the cargo.
                            for spacing in range(1, min(radius, 6)+1):
                                for chord in (0, 1):
                                    wood = (2*width+1)*(2*radius+1) + 2*lanes*height
                                    braces = 2*lanes*(2*count+chord) + 1 + 2*(radius//spacing)
                                    parts = wood + braces
                                    if parts > 400:
                                        continue
                                    stiffness = 4*lanes*k + (2*width+1)/gap**3
                                    bearing = min(1., (radius-gap/2+.5)/2)
                                    share = 1/(1+.025*(spacing-1)**2 + .04*(width-lanes)**2)
                                    proxy = stiffness*bearing*share*(1+.08*chord) / (1+.004*parts)
                                    yield (radius, height, count, pattern, width, lanes, top, spacing, chord), proxy


def support_program(params):
    radius, height, count, pattern, width, lanes, top, spacing, chord, *options = params
    central = not options or options[0]
    tree = Tree()
    deck = {0: tree.rail(1, radius)}
    for sign, side in ((1, "east"), (-1, "west")):
        p = 1
        for i in range(1, width+1):
            p = tree.add(p, side)
            deck[sign*i] = tree.rail(p, radius)
    for x, row in deck.items():
        selected = {ceil((j+1)*width/(lanes+1)) for j in range(lanes)} if pattern == 2 else set()
        if (abs(x) not in selected if pattern == 2 else abs(x) <= width-lanes):
            continue
        tower = [row[0]]
        for i in range(height):
            tower.append(tree.add(tower[-1], "up" if top else "down"))
        side = "east" if x > 0 else "west"
        if pattern == 2:
            upper = tree.rail(tower[-1], radius)
            for y in range(-radius, radius):
                a, b = (y, y+1) if (y+radius) % 2 == 0 else (y+1, y)
                tree.brace(row[a], upper[b], side)
            for y in range(-radius, radius+1):
                if y:
                    tree.brace(row[y], upper[y], side)
            if chord:
                tree.brace(upper[-radius], upper[radius], "up")
        else:
            for y, h in stays(radius, height, count, pattern):
                for sy in (-y, y):
                    tree.brace(tower[h], row[sy], side)
        if chord and pattern != 2:
            tree.brace(row[-radius], row[radius], "down" if top else "up")
    for j in range(-(radius//spacing), radius//spacing+1):
        if j or central:
            tree.brace(deck[-width][j*spacing], deck[width][j*spacing], "down" if top else "up")
    return dict(name="support", summary="Unanchored deck with paired stays and transverse ties",
                checks=[], nodes=tree.nodes)


def movement_grid():
    # Type 1 and 41 span two units, 63 spans three. Use the original auto wheel controls.
    for front, rear, nf, nr in product((1, 41, 63), (1, 41, 63), range(1, 4), range(1, 4)):
        lf, lr = 2 + (front == 63), 2 + (rear == 63)
        for a, b, f, r in product(range(1, lf+1), range(1, lr+1), range(1, 8), range(1, 8)):
            zf, zr = (nf-1)*lf+a, (nr-1)*lr+b
            wheels = 2*(f+r)
            power = wheels/(1+nf+nr+wheels)
            balance = 1/(1+abs(f-r)+.25*abs(zf-zr))
            wheelbase = 1/(1+.06*abs(zf+zr-4))
            yield (front, rear, nf, nr, a, b, f, r), power*balance*wheelbase


def movement_program(params):
    front, rear, nf, nr, a, b, f, r = params
    tree = [dict(id="0", order_id=0, parent=-1, bp_id=-1)]
    def add(kind, parent, socket):
        tree.append(dict(id=str(kind), order_id=len(tree), parent=parent, bp_id=socket))
        return len(tree)-1
    axles = []
    for side, kind, n in ((0, front, nf), (1, rear, nr)):
        p = add(kind, 0, side)
        for _ in range(n-1):
            p = add(kind, p, 0)
        axles.append(p)
    for axle, kind, mount, layers in zip(axles, (front, rear), (a, b), (f, r)):
        for socket in (mount, mount+2+(kind == 63)):
            p = add(2, axle, socket)
            for _ in range(layers-1):
                p = add(2, p, 0)
    return tree


def shortlist(task, level, pool=12, *, uniform_seed=None):
    """Exhaust the stated grid. A control arm samples the very same parameter tuples."""
    if pool <= 0:
        raise ValueError("Provide a positive shortlist size.")
    start = time.perf_counter()
    choices, size = {}, 0
    control, sample = uniform_seed is not None, []
    rng, nrng = random.Random(uniform_seed), np.random.default_rng(uniform_seed)

    def draw(p, score, value):
        if len(sample) < pool:
            heappush(sample, (value, score, p))
        elif value > sample[0][0]:
            heapreplace(sample, (value, score, p))

    if task == "lift":
        for prefix, columns, scores in lift_grid(level):
            size += len(scores)
            if control:
                priorities = nrng.random(len(scores))
                n = min(pool, len(scores))
                for i in np.argpartition(priorities, -n)[-n:]:
                    draw(prefix + tuple(int(c[i]) for c in columns), float(scores[i]), float(priorities[i]))
                continue
            # Preserve the best member for each discrete construction skeleton.
            i = int(np.argmax(scores))
            params = prefix + tuple(int(c[i]) for c in columns)
            choices[prefix] = float(scores[i]), params
        family = lambda p: p[0]
    elif task == "support":
        for p, score in support_grid(level):
            size += 1
            if control:
                draw(p, score, rng.random())
                continue
            group = (p[3], p[4], p[6])
            if group not in choices or score > choices[group][0]:
                choices[group] = score, p
        family = lambda p: (p[3], p[6])
    elif task == "movement":
        for p, score in movement_grid():
            size += 1
            if control:
                draw(p, score, rng.random())
                continue
            group = (p[0], p[1], p[-2]+p[-1])
            if group not in choices or score > choices[group][0]:
                choices[group] = score, p
        family = lambda p: p[-2]+p[-1]
    else:
        raise ValueError(task)
    if control:
        result = [dict(priority=v, params=p) for _, v, p in sorted(sample, reverse=True)]
        return dict(configurations=size, seconds=time.perf_counter()-start, candidates=result)
    order = sorted(choices.values(), key=lambda t: -t[0])
    unique, rest, used = [], [], set()
    for entry in order:
        key = family(entry[1])
        (rest if key in used else unique).append(entry)
        used.add(key)
    result = [dict(priority=v, params=p) for v, p in (unique+rest)[:pool]]
    return dict(configurations=size, seconds=time.perf_counter()-start, candidates=result)


def program(task, level, params):
    if task == "lift":
        return lift_program(level, params)
    if task == "support":
        return support_program(params)
    if task == "movement":
        return movement_program(params)
    raise ValueError(task)


# Independent hypotheses from the names and part counts in the screenshot.
# Negative ties denote an integral upper rail on L2. Pattern 2 is a Warren truss.
TARGETS = {
    "lift_hard": (9004.7, 44, (4, 4, 6, 2, 175, 0, 0)),
    "lift_medium": (4529.3, 57, (4, 4, 6, -2, 175, 0, 0)),
    "support_hard": (639.6, 375, (11, 8, 9, 1, 4, 3, 1, 3, 1, 0)),
    "support_medium": (849.8, 370, (7, 6, 5, 1, 6, 5, 1, 1, 0)),
    "support_soft": (979.5, 350, (7, 2, 7, 2, 5, 2, 1, 3, 1)),
}
