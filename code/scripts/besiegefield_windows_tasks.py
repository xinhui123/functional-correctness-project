"""Load the 30 complete BesiegeField tasks and score Windows monitor traces."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from decimal import Decimal
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np

import besiegefield_core as core
import besiegefield_tasks as native


UPSTREAM_COMMIT = '08af6eb2b3d6dc843e8589046c0052291c13d268'
MENU = core.UPSTREAM / 'environments/env_files/level_menus.json'
REQUIRED = {'instructions', 'win_condition', 'deafult_prompt', 'block_limitations'}
FAMILIES = ('car', 'catapult', 'delivery', 'fetch', 'jump', 'lift', 'fly', 'cogplate')
KEYS = {'L', 'UpArrow', 'V', 'M', 'N', 'H', 'O'}
VIEWS = ('front', 'right', 'back', 'left', 'top', 'isometric')
CAMERA_DIRECTIONS = (*VIEWS, 'rear_oblique')
CAPTURE_PROFILE = 'machine-visible-v1'
CAMERA_FIELDS = ('camera_mode', 'direction', 'frame', 'visible_machine_pixels', 'projected_machine_pixels')
MIN_CONTEXT_PIXELS = 625
SCORE_NAMES = {
    'Car_distance': 'root_endpoint_displacement',
    'Boulder_throw': 'fitted_boulder_range',
    'Boulder_throw_with_target': 'terminal_boulder_trigger_separation',
    'Target_deliver': 'payload_endpoint_displacement',
    'Target_lift': 'max_payload_height',
    'Jump': 'max_root_height',
    'Fly': 'max_root_height',
    'Trigger_Win': 'native_win',
}
SCORE_LEARNING = {'Car_distance', 'Boulder_throw', 'Target_deliver', 'Fly'}


def timeline(instructions):
    """Translate post-start sleeps and key commands to 100 Hz Lua callbacks."""
    if instructions.count('ToggleSimulate:_') != 1:
        raise ValueError('Expected exactly one simulation start.')
    active = instructions[instructions.index('ToggleSimulate:_') + 1:]
    if not active or not active[-1].startswith('WaitingStop '):
        raise ValueError('Expected a final WaitingStop instruction.')
    elapsed = Decimal(0)
    controls = []
    for instruction in active:
        if instruction.startswith(('sleep ', 'WaitingStop ')):
            seconds = Decimal(instruction.split()[1])
            if not seconds.is_finite() or seconds <= 0:
                raise ValueError(f'Invalid wait: {instruction}')
            elapsed += seconds
        elif instruction.startswith('SwitchKey:'):
            key, state = instruction.split(':', 1)[1].rsplit('_', 1)
            if key not in KEYS or state not in ('T', 'F'):
                raise ValueError(f'Unsupported control: {instruction}')
            previous_tick = controls[-1]['tick'] if controls else 0
            tick = max(1, round(elapsed * 100), previous_tick + 1)
            controls.append(dict(tick=tick, key=key, down=state == 'T'))
        else:
            raise ValueError(f'Unsupported active instruction: {instruction}')
    horizon = round(elapsed * 100)
    if not 400 <= horizon <= 12000 or any(control['tick'] >= horizon for control in controls):
        raise ValueError('Controls or horizon outside the supported monitor range.')
    return horizon, controls


def scene_signature(root):
    return ';'.join('|'.join((obj.attrib['ID'], obj.attrib['Prefab'],
                             *(obj.find('Position').attrib[k] for k in 'xyz')))
                    for obj in root.findall('./Objects/Object'))


def catalog():
    config, _, _ = core.upstream()
    settings = {}
    for key, original in config.LEVELMENUS.items():
        if not REQUIRED.issubset(original):
            continue
        family, level = key.split('/')
        setting = deepcopy(original)
        setting['id'] = key
        setting['family'] = family
        setting['level'] = int(level.split('_level')[-1])
        setting.setdefault('WHEEL_AUTO_ON', config.WHEEL_AUTO_ON)
        setting['duration_ticks'], setting['controls'] = timeline(setting['instructions'])
        setting['score_name'] = SCORE_NAMES[setting['win_condition']]
        setting['score_learning'] = setting['win_condition'] in SCORE_LEARNING
        setting['base_program'] = native.spec(key)['base_program'] if family == 'cogplate' else []
        level_path = MENU.parent / (key + '.blv')
        root = ET.parse(level_path).getroot()
        objects = root.findall('./Objects/Object')
        triggers = [obj.attrib['ID'] for obj in objects if obj.attrib['Prefab'] == '9003']
        payload_ids = []
        if setting.get('target_name') == 'IronOre':
            payload_ids = [obj.attrib['ID'] for obj in objects if obj.attrib['Prefab'] == '7014']
            if len(payload_ids) != 1:
                raise ValueError(f'Expected one original IronOre entity in {key}.')
        elif setting['win_condition'] == 'Target_lift':
            payload_ids = native.TARGETS[key]
        elif setting['win_condition'] == 'Boulder_throw_with_target':
            payload_ids = triggers
            if not payload_ids:
                raise ValueError(f'Missing original trigger entities in {key}.')
        known = set(obj.attrib['ID'] for obj in objects)
        target_ids = list(dict.fromkeys([*payload_ids, *native.TARGETS.get(key, ()), *triggers]))
        if not set(target_ids) <= known:
            raise ValueError(f'Scored target is absent from {key}.')
        # Distinct names avoid overwriting any earlier BesiegeField or BuildArena scenes.
        setting.update(source_level=str(level_path), level_sha256=core.sha(level_path),
                       level_name='bf30_' + key.replace('/', '_'), scene_signature=scene_signature(root),
                       target_ids=target_ids, score_targets=payload_ids)
        settings[key] = setting
    if len(settings) != 30 or {s['family'] for s in settings.values()} != set(FAMILIES):
        raise ValueError('Expected the pinned release’s 30 complete task definitions.')
    return dict(sorted(settings.items(), key=lambda entry: (FAMILIES.index(entry[1]['family']), entry[1]['level'])))


def system_prompt(setting):
    original = native.prompt(setting)
    return original.replace(
        'Native scene win events determine success within the supplied control timeline.',
        'Follow the objective and fixed control timeline. The evaluator reports the published task score '
        'and whether the original scene emits a native win. Maximize the objective stated in the task.'
    ) + (
        '\nWhen supplied with skill guidance, use only guidance applicable to this scene. '
        'Put a short line beginning "Skills used:" before the JSON, listing any selected IDs and how '
        'you applied them. This line is optional and must stay outside the construction JSON.'
    )


def fixture(setting):
    if setting['base_program']:
        return setting['base_program']
    root = dict(id='0', order_id=0, parent=-1, bp_id=-1)
    # A passive two-block fixture exercises projectile telemetry without attempting the task.
    block = '36' if setting['family'] == 'catapult' else '1'
    return [root, dict(id=block, order_id=1, parent=0, bp_id=0)]


def _trajectories(directory, setting):
    positions = defaultdict(dict)
    for row in native.jsonl(Path(directory) / 'samples.jsonl'):
        if not row['alive']:
            continue
        if row['kind'] == 'part':
            if row['index'] == 0:
                key = ('startingBlock', 0)
            elif row['block_type'] == 36:
                key = ('Boulder', row['index'])
            else:
                continue
        elif row['entity_id'] in setting['score_targets']:
            key = ('GOAL_' + setting['target_name'], row['entity_id'])
        else:
            continue
        # The terminal record can share a tick with the fixed sample.
        positions[key][row['tick']] = tuple(row[a] for a in 'xyz')
    return [dict(name=name, orderid=index, pos=np.asarray([ticks[t] for t in sorted(ticks)]))
            for (name, index), ticks in positions.items()]


def score(directory, setting, native_analysis):
    """Use the released feedback-score functions on the recorded Windows trajectories."""
    _, upstream, _ = core.upstream()
    rule = setting['win_condition']
    if rule == 'Trigger_Win':
        value = int(native_analysis['native_scene_win'])
    else:
        state = _trajectories(directory, setting)
        if rule == 'Boulder_throw_with_target':
            _, details = upstream.feedback_distance_between_objs(
                state, '', obj_b_name='GOAL_' + setting['target_name'],
                need_a_position=False, need_b_position=False)
            # The upstream routine emits zero when a required boulder is absent.
            # A null diagnostic keeps missing projectiles from ranking as a close shot.
            value = details['distance'] if details['orderid_a'] is not None else None
        else:
            target = ('Boulder' if rule == 'Boulder_throw' else
                      'GOAL_' + setting['target_name'] if rule in ('Target_deliver', 'Target_lift') else
                      'startingBlock')
            _, details = upstream.feedback_get_target(
                state, '', block_name=target, parabola=rule == 'Boulder_throw',
                need_position=False, need_avg_speed=False, need_max_speed=False)
            field = 'max_height' if rule in ('Target_lift', 'Jump', 'Fly') else 'distance'
            value = details.get(field)
    if value is not None and not math.isfinite(float(value)):
        raise ValueError('Task scorer returned a nonfinite value.')
    return dict(native_analysis, score=None if value is None else float(value),
                score_name=setting['score_name'])


def frame_receipt(directory, item, *, capture_profile=None):
    phase, view = item['phase'], item['view']
    path = directory / f'{phase}_{view}.png'
    with path.open('rb') as stream:
        if stream.read(8) != b'\x89PNG\r\n\x1a\n':
            raise ValueError(f'Invalid PNG evidence: {path}')
    receipt = dict(phase=phase, view=view, path=str(path), sha256=core.sha(path),
                   tick=item['tick'], t=item['t'])
    if capture_profile:
        mode = item.get('camera_mode')
        visible, projected = item.get('visible_machine_pixels'), item.get('projected_machine_pixels')
        if (item.get('capture_profile') != capture_profile or item.get('direction') not in CAMERA_DIRECTIONS
                or not item.get('frame') or type(visible) is not int or type(projected) is not int
                or not 0 <= visible <= projected <= 768 * 768):
            raise ValueError(f'Missing visibility evidence: {path}')
        if mode == 'world_context':
            valid = view == 'scene' and visible >= MIN_CONTEXT_PIXELS and visible * 5 >= projected * 4
        elif mode == 'isolated_machine':
            valid = visible == projected and visible > 0
        else:
            valid = mode == 'no_machine_renderers' and phase != 'before' and visible == projected == 0
        if not valid:
            raise ValueError(f'Unverified machine visibility: {path}')
        receipt.update((k, item[k]) for k in CAMERA_FIELDS)
        receipt['capture_profile'] = capture_profile
    return receipt


def repair_images(directory, *, count=16, capture_profile=None):
    """Select sixteen real images, including in-simulation evidence for failed runs."""
    directory = Path(directory)
    images = native.jsonl(directory / 'images.jsonl')
    records = {(item['phase'], item['view']): item for item in images}
    during = sorted({phase for (phase, view) in records
                     if re.fullmatch(r'during_[0-9]+', phase)
                     and (phase, 'scene') in records and (phase, 'isometric') in records})
    if not during:
        raise ValueError('No complete during-simulation image pair was captured.')
    if len(during) > 1:
        # Keep scene context at the endpoints without increasing the 16-image request.
        ends = ('front', 'right', 'left', 'top', 'isometric', 'scene') if capture_profile else VIEWS
        checkpoints = (during[0], during[-1])
    else:
        # Four-second Gearing horizons provide only one complete during checkpoint.
        ends = (*VIEWS, 'scene')
        checkpoints = tuple(during)
    keys = ([('before', view) for view in ends]
            + [(checkpoint, view) for checkpoint in checkpoints for view in ('isometric', 'scene')]
            + [('after', view) for view in ends])
    if len(keys) != count or any(key not in records for key in keys):
        raise ValueError('Missing images for the sixteen-view repair contract.')
    return [frame_receipt(directory, records[key], capture_profile=capture_profile) for key in keys]


def rank(revision, setting):
    analysis = revision.get('analysis')
    if analysis is None:
        return False, -math.inf
    value = analysis['score']
    preference = -math.inf if value is None else value
    if setting['win_condition'] == 'Boulder_throw_with_target' and value is not None:
        preference = -value
    return analysis['native_scene_win'], preference
