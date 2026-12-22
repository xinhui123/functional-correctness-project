"""Fail closed on unverified scenes in user-launched BuildArena measurements."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import time
from uuid import uuid4
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[2] / 'baseline/BuildArena'
BARREN = 'barren_expanse'
SUPPORT = ('support_soft', 'support_medium', 'support_hard')
SCENES = {BARREN: ('BARREN EXPANSE', False), 'editor': ('MasterSceneMultiplayer', True)}
FLAGS = ('gravity_off', 'invincible', 'infinite_ammo', 'infinite_fuel', 'explosive', 'fire_off')


def required_environment(category, level):
    if category not in ('support', 'lift', 'transport') or 'support_'+level not in SUPPORT:
        raise ValueError(f'Unknown BuildArena setting {category}/{level}')
    return 'support_'+level if category == 'support' else BARREN


def check_job(job):
    expected = required_environment(job['category'], job['level'])
    if job['environment'] != expected:
        raise ValueError(f"Stale or wrong scene {job['environment']} for {job['category']}. "
                         f"Prepare a fresh run in {expected}. Archived scores remain readable.")
    return expected


def target(environment):
    if environment in SUPPORT or environment == 'editor':
        return 'editor'
    if environment == BARREN:
        return BARREN
    raise ValueError('Invalid BuildArena scene '+str(environment))


def state(reply):
    scene = reply.get('scene')
    if not scene or 'editor' not in scene or 'name' not in scene:
        raise RuntimeError('Missing runtime scene evidence. Close Besiege, install the updated BuildArena '
                           'Observer and restart Besiege. No simulation started.')
    if str(reply.get('simulating')).lower() != 'false':
        raise RuntimeError('Stop Besiege before preparing a scene.')
    return scene


def matches(scene, dest):
    return (scene['name'],scene['editor']) == SCENES[dest] and scene.get('ready') is True


@contextmanager
def automatic(enabled=True):
    """Scope navigation to one batch, including nested drivers using the environment flag."""
    key = 'BUILDARENA_AUTO_SCENES'
    previous = os.environ.get(key)
    if enabled:
        os.environ[key] = '1'
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = previous


def ensure_scene(bridge, environment, *, allow_switch=None, timeout=60):
    dest = target(environment)
    reply = bridge.command('ping')
    scene = state(reply)
    if scene.get('dirty') is not False:
        raise RuntimeError('Save any open level edits before loading benchmark inputs.')
    if matches(scene,dest):
        return scene
    if allow_switch is None:
        allow_switch = os.environ.get('BUILDARENA_AUTO_SCENES') == '1'
    message = (f"Expected {SCENES[dest][0]} in stopped build mode. Found {scene['name']}. "
               "Open the required scene and resume this prepared run.")
    title = scene['name'] == 'TITLE SCREEN' and scene['editor'] is False and not scene.get('machine')
    if not allow_switch or not (title or any(matches(scene,d) for d in SCENES)):
        raise RuntimeError(message)
    print('Switching local benchmark scene to', SCENES[dest][0], flush=True)
    result = bridge.command('switch_scene', ticket=reply['id'], destination=dest)
    if result.get('status') != 'switching':
        raise RuntimeError(message)
    deadline = time.monotonic()+timeout
    consecutive = 0
    while time.monotonic()<deadline:
        time.sleep(.5)
        try:
            scene = state(bridge.command('ping'))
        except TimeoutError:
            # Unity can pause the ModIO reader while loading. Only retry read-only probes.
            consecutive = 0
            continue
        consecutive = consecutive+1 if matches(scene,dest) and scene.get('dirty') is False else 0
        if consecutive >= 3:
            return scene
    raise TimeoutError('Scene transition was not verified. '+message)


def asset(environment, game_root, *, install=False):
    if environment not in SUPPORT:
        raise ValueError('A built-in sandbox does not use a BLV.')
    name = environment+'.blv'
    src = BASE/'asset'/name
    dest = Path(game_root)/'Besiege_Data/CustomLevels'/name
    original = src.read_bytes()
    if install and not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as f:
            f.write(original)
    if not dest.is_file() or original.replace(b'\r\n',b'\n') != dest.read_bytes().replace(b'\r\n',b'\n'):
        raise ValueError('Missing or different Support file. Preserved existing installation at '+str(dest))
    return src


def check_entities(scene, source):
    """Require every BLV object. Besiege can add a default player BuildZone on load."""
    actual = {}
    for row in scene.get('entities','').split(';'):
        if row:
            key, prefab, *xyz = row.split('|')
            if key in actual or len(xyz)!=3:
                raise ValueError('Ambiguous editor entity '+key)
            actual[key] = prefab, tuple(map(float,xyz))
    expected = ET.parse(source).findall('./Objects/Object')
    if not expected:
        raise ValueError(f'No authored entities in {source.name}.')
    for obj in expected:
        key = obj.attrib['ID']
        pos = tuple(float(obj.find('Position').attrib[k]) for k in 'xyz')
        entity = actual.pop(key,None)
        if (entity is None or entity[0]!=obj.attrib['Prefab'] or
                not math.dist(pos,entity[1]) <= .02):
            raise ValueError(f'Missing or misplaced entity {key} in {source.name}.')
    inventory = dict(authored_count=len(expected), added_build_zone=None)
    if not actual:
        return inventory
    # A stopped monitor inventory identifies 9001 at (0, 5.072, 0) as BuildZone.
    # The editor assigns its ID at runtime. Never exempt an authored entity.
    if (source.stem in SUPPORT and len(actual)==1 and
            not any(obj.attrib['Prefab']=='9001' for obj in expected)):
        key, (prefab, pos) = next(iter(actual.items()))
        if prefab=='9001' and math.dist(pos,(0.,5.072,0.)) <= .02:
            inventory['added_build_zone'] = dict(id=key,prefab=prefab,position=list(pos))
            return inventory
    raise ValueError(f'Unexpected editor entities in {source.name} after matching all '
                     f'{len(expected)} authored objects. Extra IDs, prefabs and positions: {actual}')


def check_physics(scene):
    if not math.isclose(scene.get('fixed_delta',0), .01, abs_tol=1e-6):
        raise RuntimeError('Expected a 100 Hz physics clock.')
    if any(not math.isclose(scene.get(k,0),1,abs_tol=1e-4) for k in ('slider','time_scale')):
        raise RuntimeError('Set simulation speed to 100% before the run.')
    if any(scene.get(k) is not False for k in FLAGS):
        raise RuntimeError('Disable all physics modifiers before the run.')
    if os.environ.get('BUILDARENA_REQUIRE_PAPER_BUILD')=='1' and not paper_build(scene):
        raise RuntimeError('Paper build 1.75-23370 required. Observed '+str(scene.get('game_version')))


def paper_build(scene):
    version = scene.get('game_version') or ''
    return '1.75' in version and '23370' in version


def check_cannons(path, scene):
    cannons = ET.parse(path).findall("./Blocks/Block[@id='56']")
    desired = [float(o.findtext("./Data/Single[@key='bmt-strength']",default='1')) for o in cannons]
    actual = [float(v) for v in (scene.get('water_strengths') or '').split(',') if v]
    if sorted(actual)!=sorted(desired) or any(v!=4 for v in desired):
        raise ValueError(f'BuildArena requires water cannon strength 4. Export {desired}, runtime {actual}.')


def verify(reply, job, game_root, run):
    environment = check_job(job)
    scene = state(reply)
    if not matches(scene,target(environment)) or scene.get('machine') != job['machine_name']:
        raise RuntimeError(f"Expected {environment} and {job['machine_name']}. "
                           f"Observed {scene['name']} and {scene.get('machine')}.")
    check_physics(scene)
    if 'prepared_bsg' in job:
        check_cannons(job['prepared_bsg'],scene)
    proof = dict(environment=environment, observed=scene, request=reply['id'],
                 verified_utc=datetime.now(timezone.utc).isoformat(), historical_build_verified=paper_build(scene))
    if environment in SUPPORT:
        src = asset(environment,game_root)
        proof['editor_inventory'] = check_entities(scene,src)
        proof['blv_sha256'] = sha256(src.read_bytes()).hexdigest()
    directory = Path(run)/'physics_evaluation'/'scenes'
    directory.mkdir(parents=True,exist_ok=True)
    path = directory/(job['id']+'_'+uuid4().hex[:10]+'.json')
    path.write_text(json.dumps(proof,indent=2),encoding='utf-8')
    job['scene_proof'] = proof
    return proof


def legacy_support_setup(run):
    """Protect older Support-only drivers which delegate the full UI sequence upstream."""
    from adaptive_game import ObserverBridge
    from buildarena_game_profile import LOCAL_CONFIG, read
    root, _, _ = read(LOCAL_CONFIG)
    saved = root/'Besiege_Data/SavedMachines'
    bridge = ObserverBridge(directory=root/'Besiege_Data/Mods/BuildArenaObserver/bridge')
    reply = bridge.command('ping')
    scene = state(reply)
    if not matches(scene,'editor'):
        raise RuntimeError('Open support_hard.blv in the stopped local Level Editor.')
    check_physics(scene)
    source = asset('support_hard',root)
    inventory = check_entities(scene,source)
    directory = Path(run)/'physics_evaluation'/'scenes'
    directory.mkdir(parents=True,exist_ok=True)
    proof = dict(environment='support_hard',observed=scene,request=reply['id'],editor_inventory=inventory,
                 blv_sha256=sha256(source.read_bytes()).hexdigest(),stage='before upstream import')
    (directory/('legacy_'+uuid4().hex+'.json')).write_text(json.dumps(proof,indent=2),encoding='utf-8')
    return saved
