"""Task assets, original compiler and bounded evidence for the Windows car pilot."""
from __future__ import annotations

import base64
import copy
import csv
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / 'baseline/BesiegeField'
MODEL = 'openai/gpt-6.1-sol'
STORE = ROOT / 'outputs/besiegefield'
SCHEMA = 'besiegefield-windows-car-v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def upstream():
    if str(UPSTREAM) not in sys.path:
        sys.path.insert(0, str(UPSTREAM))
    from AgenticCodes import config, data_processing, prompts
    return config, data_processing, prompts


def task_spec(task):
    config, _, _ = upstream()
    if task not in config.LEVELMENUS or not task.startswith('car/'):
        raise ValueError('This first adapter supports car tasks only; other families need their own verified telemetry/scoring.')
    spec = copy.deepcopy(config.LEVELMENUS[task])
    if spec.get('win_condition') != 'Car_distance':
        raise ValueError('Unexpected car metric.')
    # No hidden approximation of plugin key/control protocols in this pilot.
    instructions = spec['instructions']
    if any(not (s.startswith(('sleep ', 'WaitingStop ')) or s in ('LoadMachine:', 'ToggleSimulate:_')) for s in instructions):
        raise ValueError('This task requires a control adapter not present in the car pilot.')
    horizon = [float(s.split()[1]) for s in instructions if s.startswith('WaitingStop ')]
    if len(horizon) != 1 or not horizon[0].is_integer() or not 1 <= horizon[0] <= 120:
        raise ValueError('Unexpected simulation horizon.')
    spec['duration_seconds'] = int(horizon[0])
    spec['id'] = task
    spec['source_level'] = str(UPSTREAM / 'environments/env_files' / (task + '.blv'))
    spec['level_name'] = 'bf_' + task.replace('/', '_')
    spec['level_sha256'] = sha(spec['source_level'])
    return spec


def system_prompt(spec):
    _, _, prompts = upstream()
    original, _ = prompts.format_agentic_systemprompt('single', 'short', spec['block_limitations'])
    return original + '\n\nWINDOWS PILOT OUTPUT CONTRACT\n' + (
        'Return a concise design rationale followed by exactly one fenced json array containing the complete construction tree. '
        'Keep the original starting block at order_id 0. Use only the allowed block type IDs. '
        'Do not output global transforms or simulation scripts. Use no more than 80 blocks. '
        'The compiler computes placement, wheel polarity and automatic wheel settings. '
        'For repair return a complete replacement tree, retaining constraints and addressing the supplied measured failure. '
        'A requested distance target is our pilot stopping criterion, not an official binary benchmark label. '
        'Simulation images show Unity Y-up world coordinates; construction-tree attachment points follow the supplied library.'
    )


def fixture():
    result = [dict(id='0', order_id=0, parent=-1, bp_id=-1),
              dict(id='1', order_id=1, parent=0, bp_id=0),
              dict(id='1', order_id=2, parent=0, bp_id=1)]
    for parent in (1, 2):
        for point in (2, 4):
            result.append(dict(id='2', order_id=len(result), parent=parent, bp_id=point))
    return result


def parse_program(text):
    match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', text, re.S | re.I)
    return json.loads(match.group(1) if match else text.strip())


def validate_program(program, spec):
    if not isinstance(program, list) or not 2 <= len(program) <= 80:
        raise ValueError('Expected a complete construction-tree array of 2..80 blocks.')
    allowed = {str(x) for x in spec['block_limitations']}
    for i, block in enumerate(program):
        if not isinstance(block, dict) or str(block.get('id')) not in allowed:
            raise ValueError(f'Block {i}: invalid or forbidden part ID.')
        expected = {'id', 'order_id', 'parent_a', 'bp_id_a', 'parent_b', 'bp_id_b'} if str(block['id']) in {'7', '9', '45'} else {'id', 'order_id', 'parent', 'bp_id'}
        if set(block) != expected or type(block.get('order_id')) is not int or block['order_id'] != i:
            raise ValueError(f'Block {i}: unexpected keys or noncontiguous order_id.')
        if str(block['id']) == '0' and i != 0:
            raise ValueError('Only the initial starting block is allowed.')
        for parent_key, point_key in (('parent', 'bp_id'), ('parent_a', 'bp_id_a'), ('parent_b', 'bp_id_b')):
            if parent_key not in block:
                continue
            parent, point = block[parent_key], block[point_key]
            if type(parent) is not int or type(point) is not int:
                raise ValueError(f'Block {i}: parent/attachment indices must be integers.')
            if i and not (0 <= parent < i and point >= 0):
                raise ValueError(f'Block {i}: attachment must refer to an earlier block.')
    root = program[0]
    if str(root['id']) != '0' or root.get('parent') != -1 or root.get('bp_id') != -1:
        raise ValueError('Initial starting block differs from the required root.')
    _, compiler, _ = upstream()
    valid, reason = compiler.valid_check(copy.deepcopy(program), return_error_reason=True, level_menus=spec)
    # Upstream also returns the truthy STRING 'Reject' on exceptions.
    if valid is not True:
        raise ValueError('Original compiler rejected the design: ' + str(reason))


def logger(identifier, blocks, duration):
    if not re.fullmatch(r'[A-Za-z0-9_]+', identifier):
        raise ValueError('Invalid telemetry identifier.')
    track = '\n'.join(
        f'  sample({i}, {"0" if i == 0 else json.dumps("bf_" + str(i))})' for i in range(blocks))
    return '''local tick = 0
local done = false
local rows = {"time,block,alive,x,y,z"}
local info = nil
local function sample(id, ref)
  local ok, pos = pcall(function() return info.get_block_info(ref).position() end)
  if ok and pos ~= nil then
    table.insert(rows, string.format("%.2f,%d,1,%.6f,%.6f,%.6f", tick / 100, id, pos.x, pos.y, pos.z))
  else
    table.insert(rows, string.format("%.2f,%d,0,,,", tick / 100, id))
  end
end
local function sample_all()
  info = machine.get_machine_info()
''' + track + '''
end
local function play()
  tick = 0
  done = false
  rows = {"time,block,alive,x,y,z"}
  sample_all()
end
local function fixed_update()
  if done then return end
  tick = tick + 1
  if tick % 4 == 0 or tick == DURATION_TICKS then sample_all() end
  if tick >= DURATION_TICKS then
    done = true
    print("MATRIX_BEGIN TEST_ID\\n" .. table.concat(rows, "\\n") .. "\\nMATRIX_END TEST_ID")
    for pad = 1,22 do print(" ") end
  end
end
local function idle() end
return {play=play,update=idle,late_update=idle,fixed_update=fixed_update,on_gui=idle}
'''.replace('DURATION_TICKS', str(duration * 100)).replace('TEST_ID', identifier)


def compile_candidate(program, spec, directory, identifier, index):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    validate_program(program, spec)
    _, compiler, _ = upstream()
    path = directory / (identifier + '.bsg')
    xml = compiler.json_to_xml(copy.deepcopy(program), str(path), spec)
    tree = ET.fromstring(xml)
    tree.set('name', identifier)
    blocks = tree.findall('./Blocks/Block')
    if len(blocks) != len(program):
        raise ValueError('Compiler silently dropped blocks; candidate refused.')
    for i, block in enumerate(blocks):
        data = block.find('Data')
        ET.SubElement(data, 'String', key='bmt-lua_ref_key').text = 'bf_' + str(i)
    data = tree.find('Data')
    for key, text in [('lua_files', 'LuaRoot/main.lua'), ('lua_modules_paths', 'LuaRoot/main.lua'),
                      ('lua_data', logger(identifier, len(blocks), spec['duration_seconds']))]:
        ET.SubElement(data, 'StringArray', key=key).text = text
    ET.SubElement(data, 'Boolean', key='lua').text = 'True'
    ET.ElementTree(tree).write(path, encoding='utf-8', xml_declaration=True)
    return dict(id=identifier, index=index, status='ready', category='besiegefield_car',
                environment=spec['level_name'], duration_seconds=spec['duration_seconds'],
                machine_name=identifier, prepared_bsg=str(path), prepared_sha256=sha(path), parts=len(blocks))


def analyze_raw(text, identifier, duration, parts):
    begin, end = 'MATRIX_BEGIN ' + identifier, 'MATRIX_END ' + identifier
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError('Missing, duplicate or mismatched complete telemetry marker.')
    content = text.split(begin, 1)[1].split(end, 1)[0].strip()
    reader = csv.DictReader(io.StringIO(content))
    if reader.fieldnames != ['time', 'block', 'alive', 'x', 'y', 'z']:
        raise ValueError('Unexpected telemetry schema.')
    samples = {}
    for row in reader:
        t, block, alive = float(row['time']), int(row['block']), int(row['alive'])
        tick = round(t * 100)
        if not math.isfinite(t) or abs(t - tick / 100) > 1e-6 or not 0 <= tick <= duration * 100 or not 0 <= block < parts or alive not in (0, 1):
            raise ValueError('Invalid telemetry time/block/alive value.')
        key = tick, block
        if key in samples:
            raise ValueError('Duplicate telemetry sample.')
        pos = [float(row[c]) for c in ('x', 'y', 'z')] if alive else None
        if pos is not None and not all(math.isfinite(v) for v in pos):
            raise ValueError('Nonfinite telemetry position.')
        samples[key] = pos
    expected = list(range(0, duration * 100 + 1, 4))
    if expected[-1] != duration * 100:
        expected.append(duration * 100)
    if set(samples) != {(tick, block) for tick in expected for block in range(parts)}:
        raise ValueError('Incomplete scored horizon/part coverage; infrastructure error, not task failure.')
    start, final = samples[0, 0], samples[duration * 100, 0]
    if start is None:
        raise ValueError('Starting block unavailable at initial sample; cannot validate tracking.')
    delta = [final[i] - start[i] for i in range(3)] if final else None
    distance = math.sqrt(sum(v * v for v in delta)) if delta else 0.
    part_summary = []
    for block in range(parts):
        positions = [samples[tick, block] for tick in expected if samples[tick, block] is not None]
        first, last = samples[0, block], samples[duration * 100, block]
        part_summary.append(dict(block=block, initial_position=first, final_position=last,
                                 alive_at_end=last is not None,
                                 min_height=min(p[1] for p in positions) if positions else None,
                                 max_height=max(p[1] for p in positions) if positions else None,
                                 distance_from_root_initial=math.dist(first, start) if first else None,
                                 distance_from_root_final=math.dist(last, final) if last and final else None))
    return dict(metric='car_final_3d_displacement', score=round(distance, 1),
                final_distance=distance, signed_forward_distance=delta[2] if delta else None,
                max_distance=max(math.dist(start, samples[tick, 0]) for tick in expected if samples[tick, 0] is not None),
                initial_position=start, final_position=final, starting_block_survived=final is not None,
                missing_part_samples=sum(v is None for v in samples.values()),
                per_part=part_summary,
                root_trajectory_0_2s=[dict(time=tick/100, position=samples[tick, 0]) for tick in expected if tick % 20 == 0 or tick == duration*100],
                samples=len(samples), duration_seconds=duration,
                clock='100 Lua fixed callbacks/s; sampled every four callbacks, with initial and endpoint.',
                comparison_note='Windows-adapted metric: original car feedback uses rounded final 3D displacement; Linux/plugin equivalence not established.'), content + '\n'


def choose_images(revision):
    if not revision.get('capture_dir'):
        return []
    directory = Path(revision['capture_dir'])
    result = []
    for phase in ('before', 'after'):
        # The car corridor has side walls: the observer's right camera can sit
        # outside the wall. Favor front/top/interior oblique views for repair.
        for view in ('isometric', 'front', 'top'):
            path = directory / f'{phase}_{view}.png'
            if not path.is_file() or path.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n':
                raise ValueError('Expected repair evidence is missing or not PNG: ' + str(path))
            result.append(dict(path=str(path), phase=phase, view=view, sha256=sha(path),
                               reason='Corridor-aware front/top/oblique views avoid side-wall occlusion; all six-view originals remain archived.'))
    return result


def payload(system, prompt, images, max_tokens):
    content = [dict(type='text', text=prompt)]
    for item in images:
        if sha(item['path']) != item['sha256']:
            raise ValueError('Selected image changed before API submission.')
        content.append(dict(type='text', text=f"{item['phase']} view: {item['view']}"))
        content.append(dict(type='image_url', image_url=dict(url='data:image/png;base64,' + base64.b64encode(Path(item['path']).read_bytes()).decode('ascii'))))
    return dict(model=MODEL, stream=False, max_tokens=max_tokens,
                provider=dict(require_parameters=True),
                messages=[dict(role='system', content=system), dict(role='user', content=content if images else prompt)])


def allowance(system, prompt, images, max_tokens, prices, requests=1):
    # Conservative planning allowance, not a provider-guaranteed price/cost cap.
    input_allowance = len((system + prompt).encode('utf-8')) + len(images) * 8192
    value = (Decimal(input_allowance) * max(Decimal(prices['input']), Decimal(prices.get('cache_write') or prices['input'])) + Decimal(max_tokens) * Decimal(prices['output'])) * requests
    return dict(estimated_usd=str(value), requests=requests, image_count=len(images),
                input_token_allowance=input_allowance, output_cap_includes_reasoning=max_tokens,
                note='Planning allowance only; no automatic HTTP retries, no enforced dollar cap.')
