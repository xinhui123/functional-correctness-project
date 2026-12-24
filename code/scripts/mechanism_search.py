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


def lift_grid(level, *, expanded=False):
    # For each pair of opposite jets on a station, add a mirrored pair of torches.
    # Enumerate spacing, rail length, tilt and torch offset without building XML.
    hard = level == "hard"
    for pairs in range(1, 7):
        for stride in ((2, 3, 4) if expanded and pairs > 1 and pairs % 2
                       else (2, 4) if pairs > 1 else (2,)):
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
                        shifts = np.arange(-12, 13, 1 if expanded else 3)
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


def support_grid(level, *, expanded=False):
    gap = GAPS[level]
    for radius in range(gap//2+1, gap//2+7):
        for height in range(2, 10):
            # An axial member contributes a vertical term proportional to h²/L³.
            # Weight by squared distance from midspan to favour ties near bearings.
            for count, pattern in product(range(1 if expanded else 2, radius+1), (0, 1)):
                members = stays(radius, height, count, pattern)
                k = sum(h*h / hypot(y, h)**3 * (y/radius)**2 for y, h in members)
                for width in range(1, 8 if expanded else 6):
                    for lanes in range(1, width+(2 if expanded else 1)):
                        for top in (0, 1):
                            if (top and width-lanes < 1) or (not top and height > (7 if expanded else 3)):
                                continue  # Leave a three-wide opening for the cargo.
                            for spacing in range(1, min(radius, 6)+1):
                                for chord in (0, 1):
                                    # The extra lane setting reaches x=0. Count the centre only once.
                                    rows = min(2*lanes, 2*width+1)
                                    wood = (2*width+1)*(2*radius+1) + rows*height
                                    braces = rows*(2*count+chord) + 1 + 2*(radius//spacing)
                                    parts = wood + braces
                                    if parts > 400:
                                        continue
                                    stiffness = 2*rows*k + (2*width+1)/gap**3
                                    bearing = min(1., (radius-gap/2+.5)/2)
                                    share = 1/(1+.025*(spacing-1)**2 + .04*(width-lanes)**2)
                                    proxy = stiffness*bearing*share*(1+.08*chord) / (1+.004*parts)
                                    yield (radius, height, count, pattern, width, lanes, top, spacing, chord), proxy


def tied_deck(params):
    """Trussed deck with posts beneath the load and a transverse lower tie."""
    radius,h,count,pattern,width,lanes,station,spacing,chord=params
    if not (pattern in (3,4) and 1<=lanes<=width and 1<=station<radius and 1<=count<=radius):
        raise ValueError("Unsupported bearing pattern")
    tree=Tree()
    deck={0:tree.rail(1,radius)}
    for sign,face in ((1,'east'),(-1,'west')):
        root=1
        for col in range(1,width+1):
            root=tree.add(root,face)
            deck[sign*col]=tree.rail(root,radius)
    lower={}
    for x in range(-lanes,lanes+1):
        row=deck[x]
        side="west" if x<0 else "east"
        posts={}
        for y in ([0] if pattern==3 else [0,-station,station]):
            post=row[y]
            for _ in range(h if y==0 else max(1,h-1)):
                post=tree.add(post,'down')
            posts[y]=post
        lower[x]=posts
        for sign in (-1,1):
            for s in sorted({radius-j for j in range(count)}|{station}):
                tree.brace(posts[0],row[sign*s],side)
            if pattern==4:
                outer=posts[sign*station]
                tree.brace(outer,posts[0],"down")
                tree.brace(outer,row[0],side)
                for j in range(count):
                    tree.brace(outer,row[sign*(radius-j)],side)
            if chord:
                tree.brace(row[0],row[sign*radius],"up")
    for y in lower[0]:
        tree.brace(lower[-lanes][y],lower[lanes][y],"down")
        tree.brace(lower[-lanes][y],deck[lanes][y],"north")
        tree.brace(lower[lanes][y],deck[-lanes][y],"south")
    for s in range(-(radius//spacing),radius//spacing+1):
        tree.brace(deck[-width][s*spacing],deck[width][s*spacing],"up")
    return dict(name="support",summary="Central under-deck trusses with direct bearing stays",
                checks=[],nodes=tree.nodes)


def support_program(params):
    radius, height, count, pattern, width, lanes, top, spacing, chord, *options = params
    if pattern in (3,4):
        return tied_deck(params)
    if pattern in (5,6,7,8):
        from bridge_structures import box, suspension
        return (box if pattern in (5,6) else suspension)(params)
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
    front, rear, nf, nr, a, b, f, r, *options = params
    if len(options) not in (0,2):
        raise ValueError("Specify both middle wheel layers and chassis attachment")
    middle,attachment=options or (0,0)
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
    if middle:
        for socket in (2,3):
            p=add(2,0,socket)
            for _ in range(middle-1):
                p=add(2,p,0)
    if attachment:
        if attachment not in (15,16):
            raise ValueError("Unsupported vertical attachment")
        add(attachment,0,4)
    return tree


def shortlist(task, level, pool=12, *, uniform_seed=None, expanded=False):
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
        for prefix, columns, scores in lift_grid(level, expanded=expanded):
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
        for p, score in support_grid(level, expanded=expanded):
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


def engine_program(params):
    """An integral mast with one or two heated jets on a single rigid frame."""
    jets,height,offset,cant,base,*orientation=params
    adjust=orientation[0] if orientation else 0
    mast=orientation[1] if len(orientation)>1 else 2
    if mast not in (1,2):
        raise ValueError('Invalid mast')
    tree=Tree()
    if jets not in (1,2) or base not in (0,1):
        raise ValueError('Unknown engine frame')
    root=tree.add(1,'up') if base else 1
    post=tree.add(root,'up')
    if mast==2:
        post=tree.add(post,'up')
    for side,sign in [('east',1),('west',-1)][:jets]:
        displacement=round((height/100-mast)/2,4) if mast==1 else 0.
        tree.add(root,side,'Water Cannon',twist=cant+base*sign*adjust,
                 offset=[0,0,-displacement] if displacement else None)
        # Keep the legacy five-field geometry byte-identical on replay.
        dz=displacement if mast==1 else height/100-2
        tree.add(post,side,'Torch',twist=180+sign*adjust,
                 offset=[0,sign*offset/100,round(dz,4) if orientation else dz])
    return dict(name='lift',summary='Single rigid heated engine',checks=[],nodes=tree.nodes)


def transport_program(level,params):
    """Symmetric wheel mounts, cargo stops and a differential steering schedule."""
    radius,width,axles,stops,turn,drive,reverse=params
    if (axles not in (2,3,4) or radius<1 or width<1 or (axles==4 and radius<3)
            or not 1<=abs(turn)<=30 or not 10<=drive<=115 or reverse not in (0,1)):
        raise ValueError('Invalid transport layout or schedule')
    t=Tree()
    rail=t.rail(1,radius)
    wheels=[]
    for y in sorted({-radius,radius}|({0} if axles==3 else {-1,1} if axles==4 else set())):
        for face in ('west','east'):
            end=rail[y]
            for _ in range(width-1):
                end=t.add(end,face)
            wheel=t.add(end,face,'Powered Wheel')
            wheels.append((wheel,face=='west'))
    if level!='soft':
        # Cargo is supplied by the benchmark. Leave the whole drop footprint open.
        halfw,halfl=(1,1) if level=='medium' else (2,4)
        top=t.rail(t.add(1,'up'),halfl+1)
        for y in (0,-halfl,halfl):
            for face in ('east','west'):
                end=top[y]
                for _ in range(halfw):
                    end=t.add(end,face)
                if stops and (y==0 or stops==2):
                    t.add(t.add(end,face),'up')
        if stops:
            for y in (-halfl-1,halfl+1):
                t.add(top[y],'up')
    configs=[]
    for wheel,left in wheels:
        for back in (False,True):
            forward=left ^ bool(reverse) ^ back
            configs.append(dict(block_id=wheel,action='spinning_forward' if forward else 'spinning_backward',
                                key='Alpha'+str((1 if left else 2)+2*back)))
    delay=abs(turn)/10
    duration=drive/10
    actions=[]
    for i in (1,2):
        lag=delay if i==(2 if turn>0 else 1) else 0
        actions.append(dict(motion_action='outbound',time=2+lag,hold_for=round(duration+delay-lag,2),key=f'Alpha{i}'))
    if level=='hard':
        for i in (1,2):
            actions.append(dict(motion_action='return',time=16,hold_for=actions[i-1]['hold_for'],key=f'Alpha{i+2}'))
    return dict(name='transport',summary='Differential drive with symmetric axles',checks=[],nodes=t.nodes,
                control_config=configs,control_sequence=sorted(actions,key=lambda row:row['time']))


def aligned_transport(level, params):
    """Articulated layout using independent tray and axle orientations.

    The native exporter can give all Powered Wheels the union of each action's keys.
    Use flip_spin for polarity and a common drive key. Do not rewrite the export.
    """
    radius,width,axles,stops,yaw,drive,back,reverse,steer=params
    if (radius<1 or width<1 or axles not in (2,3,4) or axles==4 and radius<3 or
        not 0<drive<=1200 or not 0<=back<=1200 or abs(yaw)>90 or abs(steer)>25 or
        reverse not in (0,1) or (level=='hard')!=(back>0) or steer and axles!=2):
        raise ValueError("Invalid fixed steering or drive schedule")
    tree=Tree()
    centre=tree.add(1,'down',twist=-yaw)
    rail={0:centre}
    for sign,initial in ((1,'C'),(-1,'D')):
        end=centre
        for i in range(1,radius+1):
            end=tree.add(end,initial if i==1 else 'E')
            rail[sign*i]=end
    bindings=[]
    for y in sorted({-radius,radius}|({0} if axles==3 else {-1,1} if axles==4 else set())):
        stub=rail[y]
        if steer:
            # A fixed steering angle on the front axle curves the path while driving.
            stub=tree.add(stub,'D' if y>0 else 'C',twist=-steer if y>0 else 0)
        for face in ('A','B'):
            end=stub
            for i in range(width-1):
                end=tree.add(end,face if i==0 else 'E')
            wheel=tree.add(end,face if width==1 else 'E','Powered Wheel')
            if (face=='B')^bool(reverse):
                tree.nodes[-1]['reverse_spin']=True
            bindings.append(dict(block_id=wheel,action='spinning_forward',key='Alpha1'))
            if back:
                bindings.append(dict(block_id=wheel,action='spinning_backward',key='Alpha2'))
    if level!='soft':
        w,h=(1,1) if level=='medium' else (2,4)
        top=tree.rail(tree.add(1,'up'),h+1)
        sections=(0,-h,h) if stops<3 else range(-h,h+1)
        for y in sections:
            for face in ('east','west'):
                end=top[y]
                for _ in range(w):
                    end=tree.add(end,face)
                if (stops and y==0) or (stops>=2 and abs(y)==h):
                    tree.add(tree.add(end,face),'up')
        if stops:
            for y in (-h-1,h+1):
                tree.add(top[y],'up')
    actions=[dict(motion_action='drive to target',time=2,hold_for=drive/100,key='Alpha1')]
    if back:
        actions.append(dict(motion_action='bring cargo back',time=16,hold_for=back/100,key='Alpha2'))
    return dict(name='transport',summary='Mirrored wheel polarity and separate chassis and tray axes',
                checks=[],nodes=tree.nodes,control_config=bindings,control_sequence=actions)


def radial_engine(level,params):
    """Four cardinal propulsion faces with a central heater bank."""
    _,mast,spread,ties,sep,trim,cant=params
    if level not in ('hard','medium','soft') or mast not in (1,2) or ties!=1 or abs(spread)>.5:
        raise ValueError('Invalid mount')
    separate=level=='hard'
    body=Tree()
    heat=Tree() if separate else body
    post=1
    if not separate:
        for _ in range(mast):
            post=body.add(post,'up')
    for side,x,y,twist,adjust in [('east',1,0,0,90),('west',-1,0,0,-90),
                                  ('north',0,1,0,0),('south',0,-1,180,-180)]:
        gap=0. if separate else round((sep/100-mast)/2,4)
        body.add(1,side,'Water Cannon',twist=twist+cant,offset=[spread*x,spread*y,-gap])
        heat.add(post,side,'Torch',twist=(twist+180 if separate else 180+adjust),
                 offset=[round(x*spread-y*trim/100,4),round(y*spread+x*trim/100,4),gap])
    info=dict(name='lift',summary='Four vertical jets around a central column',checks=[])
    if not separate:
        return dict(info,nodes=body.nodes)
    return dict(info,components=dict(engine=body.nodes,chassis=heat.nodes),
                placements=dict(engine=dict(position=[0,1,0],rotation=[0,0,0]),
                                chassis=dict(position=[0,1+sep/100,0],rotation=[0,0,0])),
                joins=[dict(engine_block=1,chassis_block=1,engine_face='up',
                            chassis_face='down',connector='Brace')])


def program(task, level, params):
    if task=="transport":
        if len(params)==9:
            return aligned_transport(level,params)
        return transport_program(level,params)
    if task=='lift' and params[0]==0:
        return radial_engine(level,params)
    if task=="lift" and (level=="soft" or level=="medium" and params[3]==-3):
        if level=="medium":
            # Negative tie code -3 denotes an integral mast, with its engine encoded
            # separately from the seven-field rail layouts used by the original grid.
            jets,mast,base,_,height,offset,cant=params
            return engine_program((jets,height,offset,cant,base,90,mast))
        return engine_program(params)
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
