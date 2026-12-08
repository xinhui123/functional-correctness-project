"""Executable evidence-selection policy shared by skill and self-edit proposals."""

from copy import deepcopy
from hashlib import sha256
import json


SEED = {
    'schema': 1,
    'output': 'shortlist',
    'nodes': {
        'rank': {'op': 'rank_support', 'input': 'cases'},
        'shortlist': {'op': 'take', 'input': 'rank', 'limit': 2},
    },
}


def digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return sha256(payload.encode('utf-8')).hexdigest()


def rank_support(cases):
    return sorted(cases, key=lambda c: (c['verdict'] != 'support', -c['effect'], c['id']))


def with_counterexample(cases):
    if not cases or cases[0]['verdict'] != 'support':
        return cases
    first = cases[0]
    for i, case in enumerate(cases[1:], 1):
        if (case['verdict'] == 'counterexample' and case['topic'] == first['topic']
                and case['stratum'] != first['stratum']):
            return [first, case, *cases[1:i], *cases[i+1:]]
    return cases


def distinct_strata(cases):
    first, rest, seen = [], [], set()
    for case in cases:
        key = (case['verdict'], case['stratum'])
        (rest if key in seen else first).append(case)
        seen.add(key)
    return first + rest


OPERATIONS = {
    'rank_support': rank_support,
    'with_counterexample': with_counterexample,
    'distinct_strata': distinct_strata,
}


def execution_order(program):
    nodes = program['nodes']
    if program['schema'] != 1 or not 1 <= len(nodes) <= 16 or 'cases' in nodes:
        raise ValueError('Invalid improver graph or node budget.')
    order, seen = [], {'cases'}
    node = program['output']
    while node != 'cases':
        if node in seen or node not in nodes:
            raise ValueError('Improver graph contains a cycle or missing input.')
        seen.add(node)
        step = nodes[node]
        op = step.get('op')
        if op == 'take':
            if (set(step) != {'op', 'input', 'limit'} or type(step['limit']) is not int
                    or not 1 <= step['limit'] <= 8):
                raise ValueError('Invalid evidence shortlist limit.')
        elif op not in OPERATIONS or set(step) != {'op', 'input'}:
            raise ValueError('Unknown improver operation or arguments.')
        order.append(node)
        node = step['input']
    if len(order) != len(nodes) or nodes[program['output']]['op'] != 'take':
        raise ValueError('Use reachable operations and a bounded output shortlist.')
    return list(reversed(order))


def propose(program, target, cases, emit):
    """Use the same active graph before emitting either kind of proposal."""
    ordered = list(cases)
    visited = execution_order(program)
    for name in visited:
        node = program['nodes'][name]
        if node['op'] == 'take':
            ordered = ordered[:node['limit']]
        else:
            ordered = OPERATIONS[node['op']](ordered)
    trace = dict(actor_sha256=digest(program), target_kind=target['kind'],
                 executed_nodes=visited, selected_cases=[case['id'] for case in ordered])
    return emit(target, ordered), trace


def self_edit(program, cases, emit, qualify):
    """Nominate a self-edit through the active graph and qualify it externally."""
    parent = digest(program)
    target = dict(kind='policy', base_sha256=parent, graph=deepcopy(program))
    edit, trace = propose(program, target, cases, emit)
    trace['target_sha256'] = parent
    if edit is None:
        return program, dict(trace, outcome='abstained')
    if edit['base_sha256'] != parent or not 1 <= len(edit['put_nodes']) <= 8:
        raise ValueError('Invalid or stale self-edit.')
    child = deepcopy(program)
    child['nodes'].update(edit['put_nodes'])
    execution_order(child)
    # Compare the executed operations so a renamed node cannot count as a change.
    def computation(graph):
        return [{k: v for k, v in graph['nodes'][name].items() if k != 'input'}
                for name in execution_order(graph)]
    if computation(child) == computation(program):
        raise ValueError('The edit did not change the proposal procedure.')
    accepted = qualify(program, child) is True
    return (child if accepted else program), dict(
        trace, candidate_sha256=digest(child), edit=deepcopy(edit),
        outcome='accepted' if accepted else 'rejected')
