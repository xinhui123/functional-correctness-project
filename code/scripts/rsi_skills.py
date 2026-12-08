"""Role-based construction skills for the BuildArena repair pilot."""

from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import buildarena_tree


LIBRARY = Path(__file__).resolve().parents[1] / 'skills/buildarena_brace_v1.json'
VARIANTS = ('original', 'ties', 'diagonals', 'full')


class Inapplicable(ValueError):
    """The current geometry or measured failure does not match the candidate."""


def load_library(path=LIBRARY):
    skill = json.loads(Path(path).read_text(encoding='utf-8'))
    if (skill['schema'], skill['id'], skill['revision'], skill['status']) != (
            1, 'brace_four_corner_frame', 1, 'candidate'):
        raise ValueError('Expected the Lift L2 brace candidate library v1.')
    return skill


def bind_roles(design, skill):
    operations = design.get('operations', [])
    if not operations or operations[0]['op'] != 'start' or operations[-1]['op'] != 'get_machine_summary':
        raise Inapplicable('Expected a single structure with its final machine summary.')
    if operations[0]['params'].get('init_rotation', [0, 0, 0]) != [0, 0, 0]:
        raise Inapplicable('The brace candidate expects an axis-aligned root.')
    attachments, connections, transformed = {}, [], set()
    block_id = 1
    for step in operations[1:]:
        op, params = step['op'], step['params']
        if op == 'attach_block_to':
            block_id += 1
            attachments[block_id] = params
        elif op == 'connect_blocks':
            block_id += 1
            connections.append({params['block_a'], params['block_b']})
        elif op in ('shift_block', 'twist_block', 'flip_spin'):
            transformed.add(params['block_id'])
        elif op not in ('get_machine_summary', 'get_block_details', 'get_machine_details'):
            raise Inapplicable('Unsupported operation in the parent topology: ' + op)
    if block_id != design['expected_parts']:
        raise Inapplicable('The operation count does not resolve the declared block IDs.')

    roles = {'root': 1}
    for role, rule in skill['roles'].items():
        matches = [i for i, p in attachments.items()
                   if p['base_block'] == roles[rule['parent']] and p['face'] == rule['face']
                   and p['new_block'] == skill['material']]
        if len(matches) != 1:
            raise Inapplicable(f'Role {role} has {len(matches)} matching blocks.')
        roles[role] = matches[0]
    if transformed.intersection(roles.values()):
        raise Inapplicable('The root or a frame anchor was transformed after attachment.')
    corners = set(roles.values()) - {roles['root']}
    if any(pair <= corners for pair in connections):
        raise Inapplicable('The frame already contains connections between its corners.')
    return roles


def select(design, analysis, skill, category, level):
    if (category, level) != (skill['category'], skill['level']):
        raise Inapplicable('The candidate targets BuildArena Lift L2.')
    peak, elevation = analysis.get('max_height'), analysis.get('elevation_change')
    if (analysis.get('pass') is not False or type(peak) not in (int, float)
            or type(elevation) not in (int, float) or not math.isfinite(peak)
            or not math.isfinite(elevation) or peak <= skill['minimum_peak_height']
            or elevation > skill['maximum_elevation_change']):
        raise Inapplicable('The saved failure did not match the ascent and lost-elevation condition.')
    return bind_roles(design, skill)


def make_variant(design, skill, roles, variant):
    if variant not in VARIANTS:
        raise ValueError('Unknown brace variant: ' + variant)
    result = deepcopy(design)
    if variant == 'original':
        return result
    groups = ('ties', 'diagonals') if variant == 'full' else (variant,)
    edges = [edge for group in groups for edge in skill['groups'][group]]
    ops = [dict(op='connect_blocks', params=dict(
        block_a=roles[a], face_a=face_a, block_b=roles[b], face_b=face_b, connector='Brace'))
        for a, face_a, b, face_b in edges]
    result['operations'][-1:-1] = ops
    result['expected_parts'] += len(ops)
    result.pop('repair_contract', None)
    result['repair_notes'] = {'changed_components': [f'Applied the {variant} frame brace candidate.']}
    if 'construction_tree' in result:
        tree = result['construction_tree']
        nodes = tree['nodes']
        for p in (op['params'] for op in ops):
            nodes.append(dict(id=len(nodes) + 1, connector='Brace', ends=[
                dict(block=p['block_a'], face=p['face_a']),
                dict(block=p['block_b'], face=p['face_b'])]))
        tree.pop('repair_contract', None)
        tree['repair_notes'] = result['repair_notes']
        if buildarena_tree.compile_tree(nodes) != result['operations']:
            raise ValueError('Skill patch diverged from the compiled native tree.')
    return result


def export_poses(path):
    root = ET.parse(path).getroot()

    def values(element, attrs):
        return tuple(round(float(element.attrib[key]), 3) for key in attrs)

    global_transform = (values(root.find('./Global/Position'), 'xyz'),
                        values(root.find('./Global/Rotation'), 'xyzw'))
    blocks = Counter()
    for block in root.findall('./Blocks/Block'):
        transform = block.find('Transform')
        rotation = values(transform.find('Rotation'), 'xyzw')
        if next((axis for axis in reversed(rotation) if axis), 0) < 0:
            rotation = tuple(-axis for axis in rotation)
        blocks[block.attrib['id'], values(transform.find('Position'), 'xyz'),
               rotation, values(transform.find('Scale'), 'xyz')] += 1
    if not blocks:
        raise ValueError('The native machine export has no block poses.')
    return global_transform, blocks


def verify_export(parent, candidate, expected_added, connector_type):
    parent_transform, original = export_poses(parent)
    candidate_transform, modified = export_poses(candidate)
    added = modified - original
    if (parent_transform != candidate_transform or original - modified
            or added.total() != expected_added or any(key[0] != connector_type for key in added)):
        raise ValueError('Native export did not preserve the parent poses and add only the expected braces.')
    return {'retained_poses': original.total(), 'added_braces': added.total()}
