"""Learn and qualify role-relative Brace programs from BuildArena evidence."""

from copy import deepcopy

import buildarena_tree
import rsi_improver as improver
import rsi_skills


MIN_VALIDATION_PASSES = 2


def new_library():
    return dict(schema=1, release=0, policy=deepcopy(improver.SEED),
                candidates={}, active=[], policy_attempts=[])


def operational(steps):
    return [(s['op'], {k: v for k, v in s['params'].items() if k != 'note'}) for s in steps]


def extract_skill(before, after):
    """Recover the submitted edit, preserving indices and operation order."""
    parent = operational(before['operations'])
    child = operational(after['operations'])
    if (parent[0][0] != 'start' or parent[-1][0] != 'get_machine_summary'
            or child[-1] != parent[-1] or child[:len(parent)-1] != parent[:-1]):
        raise rsi_skills.Inapplicable('The archived change is not an appended edit to the original build.')
    additions = child[len(parent)-1:-1]
    if (not 1 <= len(additions) <= 8 or after['expected_parts'] != before['expected_parts']+len(additions)
            or any(op != 'connect_blocks' or p['connector'] != 'Brace' for op, p in additions)):
        raise rsi_skills.Inapplicable('This extractor supports a bounded set of added Brace operations.')

    parents = {}
    block_id = 1
    for op, p in parent[1:]:
        if op in ('attach_block_to', 'connect_blocks'):
            block_id += 1
            if op == 'attach_block_to':
                parents[block_id] = p
    roles, paths = {}, {1: 'root'}

    def role(block):
        if block in paths:
            return paths[block]
        p = parents.get(block)
        if not p or p['new_block'] != 'Small Wooden Block' or p['base_block'] >= block:
            raise rsi_skills.Inapplicable('An endpoint cannot be resolved through wooden attachments.')
        base = role(p['base_block'])
        name = base + '/' + p['face']
        if name in roles:
            raise rsi_skills.Inapplicable('Multiple blocks have the same attachment role.')
        paths[block] = name
        roles[name] = dict(parent=base, face=p['face'])
        return name

    edges = [[role(p['block_a']), p['face_a'], role(p['block_b']), p['face_b']]
             for _, p in additions]
    return dict(category='lift', level='medium', material='Small Wooden Block',
                minimum_peak_height=30, maximum_elevation_change=0, connector_type='7',
                roles=roles, edges=edges)


def apply_skill(design, analysis, skill, category, level):
    bound = rsi_skills.select(design, analysis, skill, category, level)
    result = deepcopy(design)
    edges = [dict(block_a=bound[a], face_a=fa, block_b=bound[b], face_b=fb, connector='Brace')
             for a, fa, b, fb in skill['edges']]
    result['operations'][-1:-1] = [dict(op='connect_blocks', params=edge) for edge in edges]
    result['expected_parts'] += len(edges)
    result['repair_notes'] = {'changed_components': ['Applied the learned Brace program.']}
    result.pop('repair_contract', None)
    if 'construction_tree' in result:
        tree = result['construction_tree']
        nodes = tree['nodes']
        for edge in edges:
            nodes.append(dict(id=len(nodes)+1, connector='Brace', ends=[
                dict(block=edge['block_a'], face=edge['face_a']),
                dict(block=edge['block_b'], face=edge['face_b'])]))
        tree.pop('repair_contract', None)
        tree['repair_notes'] = result['repair_notes']
        if buildarena_tree.compile_tree(nodes) != result['operations']:
            raise ValueError('The learned edit does not match the compiled tree.')
    return result, bound


def nominate(library, cases):
    def emit(target, selected):
        return next((case for case in selected if case['verdict'] == 'support'), None)
    return improver.propose(library['policy'], {'kind': 'skill'}, cases, emit)


def remember(library, observation, trace):
    program = observation['program']
    key = improver.digest(program)
    record = library['candidates'].setdefault(key, dict(program=program, sources={}, tests={}))
    origin = observation['origin']
    if origin in record['tests']:
        raise ValueError('This validation lineage is already reserved for testing the candidate.')
    record['sources'].setdefault(origin, dict(evidence=observation['id'], proposal=trace))
    return key


def record_result(library, key, origin, evidence, passed):
    """Admit only after independent scored physical tests of the exact candidate."""
    record = library['candidates'][key]
    if origin in record['sources']:
        raise ValueError('The discovery lineage cannot qualify its own skill.')
    if type(passed) is not bool:
        raise ValueError('Qualification requires an observed native pass or fail.')
    result = dict(evidence=evidence, passed=passed)
    if origin in record['tests'] and record['tests'][origin] != result:
        raise ValueError('This lineage already contributed a result.')
    record['tests'][origin] = result
    tests = record['tests'].values()
    deploy = len(tests) >= MIN_VALIDATION_PASSES and all(t['passed'] for t in tests)
    active = set(library['active'])
    if deploy != (key in active):
        if deploy:
            active.add(key)
        else:
            active.remove(key)
        library['active'] = sorted(active)
        library['release'] += 1
    return deploy


def select_active(library, design, analysis, category, level):
    for key in library['active']:
        skill = library['candidates'][key]['program']
        try:
            patched, roles = apply_skill(design, analysis, skill, category, level)
        except rsi_skills.Inapplicable:
            continue
        return key, patched, roles
    return None


def revise_policy(library, cases, emit, qualify):
    parent = library['policy']
    policy, trace = improver.self_edit(parent, cases, emit, qualify)
    library['policy'] = policy
    library['policy_attempts'].append(dict(trace, parent_program=deepcopy(parent)))
    return trace
