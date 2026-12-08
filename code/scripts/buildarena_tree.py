"""Compile a BesiegeField-style attachment tree to the BuildArena builder API."""
import json
import math
from pathlib import Path

VERSION = 'construction_tree_v1'
SUPPORTED_SETTINGS = frozenset((task, level) for task in ('lift', 'support', 'transport')
                               for level in ('soft', 'medium', 'hard'))
PROMPT = Path(__file__).resolve().parents[1] / 'prompts/buildarena_construction_tree.md'
FACES = frozenset(('A','B','C','D','E','F','east','west','north','south','up','down'))


def render_prompt(original, category, level):
    engineering, separator, tools = original.partition('\n\nORIGINAL MACHINE API\n')
    if not separator:
        raise ValueError('Cannot locate the original output API section.')
    # The original engineering guidance is shared. Replace the sections that
    # teach the model to emit builder calls, including the old output contract.
    engineering, _, old_construction_guidance = engineering.partition('\n\n## Construction operations and tool semantics')
    engineering = engineering.replace('Use operation note arguments for useful block annotations. ', '')
    engineering = engineering.replace('Represent the complete build with ordered operation arrays.',
                                      'Represent the complete build with the ordered construction tree.')
    engineering = engineering.replace('actual operation sequence', 'actual tree and attachments')
    contract = PROMPT.read_text(encoding='utf-8')
    common, modular_lift, single_lift, support, transport = contract.split('\n<!-- task -->\n')
    lift = modular_lift if level == 'hard' else single_lift
    prompt = common + '\n' + {'lift': lift, 'support': support, 'transport': transport}[category]
    if category == 'transport':
        _, heading, control_guidance = old_construction_guidance.partition('## Transport control design and schedule\n')
        if not heading:
            raise ValueError('Cannot locate the original transport control guidance.')
        engineering += '\n\n' + heading + control_guidance
        _, marker, control = tools.partition('AVAILABLE POWERED BLOCK ACTIONS AND DEFAULT KEYS\n')
        if not marker:
            raise ValueError('Cannot locate the original powered block action list.')
        prompt += '\n' + marker + control.split('\n\nFINAL ONE-SHOT OUTPUT CONTRACT', 1)[0]
    return prompt + '\n\nORIGINAL TASK AND ENGINEERING GUIDANCE\n' + engineering + '\n\nReturn the construction-tree JSON defined above.'


def fields(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys() or value.keys() - set(required) - set(optional):
        raise ValueError('Invalid construction tree fields. Expected ' + ', '.join(sorted(required))
                         + '; optional ' + ', '.join(sorted(optional)))


def finite(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def vector(value, *, limit=None):
    if not isinstance(value, list) or len(value) != 3 or not all(finite(x) for x in value):
        raise ValueError('A placement vector requires three finite numbers.')
    if limit is not None and any(abs(x) > limit for x in value):
        raise ValueError(f'Each local offset must be within [-{limit}, {limit}].')
    return value


def earlier(block, index):
    if type(block) is not int or not 1 <= block < index:
        raise ValueError(f'Node {index}: attachment must reference an earlier node ID.')
    return block


def face(value):
    if not isinstance(value, str) or value not in FACES:
        raise ValueError('Invalid attachment face.')
    return value


def material(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 100:
        raise ValueError('Expected a BuildArena material or connector name.')
    return value


def operation(name, **params):
    return {'op': name, 'params': params}


def compile_tree(nodes):
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 1998:
        raise ValueError('Expected a nonempty ordered node list.')
    operations = []
    for index, node in enumerate(nodes, 1):
        if not isinstance(node, dict) or type(node.get('id')) is not int or node['id'] != index:
            raise ValueError('Node IDs must be consecutive integers starting at 1.')
        if index == 1:
            fields(node, ('id',), ('position', 'rotation'))
            operations.append(operation('start', init_shift=vector(node.get('position', [0,0,0])),
                                        init_rotation=vector(node.get('rotation', [0,0,0]))))
        elif 'connector' in node:
            fields(node, ('id','connector','ends'))
            if not isinstance(node['ends'], list) or len(node['ends']) != 2:
                raise ValueError('A connector requires exactly two endpoints.')
            a, b = node['ends']
            for end in (a,b):
                fields(end, ('block','face'))
            if a['block'] == b['block']:
                raise ValueError('A connector must join distinct blocks.')
            operations.append(operation('connect_blocks', block_a=earlier(a['block'], index), face_a=face(a['face']),
                                        block_b=earlier(b['block'], index), face_b=face(b['face']),
                                        connector=material(node['connector'])))
        else:
            fields(node, ('id','block','parent','face'), ('twist','offset','reverse_spin'))
            operations.append(operation('attach_block_to', base_block=earlier(node['parent'], index),
                                        face=face(node['face']), new_block=material(node['block'])))
            if 'twist' in node:
                if not finite(node['twist']):
                    raise ValueError('Twist must be a finite angle in degrees.')
                operations.append(operation('twist_block', block_id=index, angle=node['twist']))
            if 'offset' in node:
                operations.append(operation('shift_block', block_id=index, shift_real=vector(node['offset'], limit=0.5)))
            if 'reverse_spin' in node and type(node['reverse_spin']) is not bool:
                raise ValueError('reverse_spin must be boolean.')
            if node.get('reverse_spin'):
                operations.append(operation('flip_spin', block_id=index))
    return operations + [operation('get_machine_summary')]


def compile_assembly(placements, joins, counts):
    fields(placements, ('engine','chassis'))
    operations = []
    for name in ('engine','chassis'):
        pose = placements[name]
        fields(pose, ('position','rotation'))
        operations.append(operation('add_machine', machine_id=name, init_shift=vector(pose['position']),
                                    init_rotation=vector(pose['rotation'])))
    if not isinstance(joins, list) or not joins:
        raise ValueError('Lift L3 needs at least one assembly connector.')
    for joint in joins:
        fields(joint, ('engine_block','engine_face','chassis_block','chassis_face','connector'))
        operations.append(operation(
            'connect_blocks', block_a='A_'+str(earlier(joint['engine_block'], counts['engine']+1)),
            face_a=face(joint['engine_face']), block_b='B_'+str(earlier(joint['chassis_block'], counts['chassis']+1)),
            face_b=face(joint['chassis_face']), connector=material(joint['connector'])))
    return operations + [operation('get_machine_summary')]


def parse_response(text, category, level):
    from buildarena_one_shot_matrix import parse_response as parse_operations
    if (category, level) not in SUPPORTED_SETTINGS:
        raise ValueError('Unknown BuildArena task or level for the construction-tree protocol.')
    text = text.strip()
    if text.startswith('```') and text.endswith('```'):
        _, _, contents = text.partition('\n')
        text = contents.rsplit('```',1)[0].strip()
    tree = json.loads(text)
    shared = ('name','summary','checks')
    repair = ('repair_notes','repair_contract')
    if (category, level) == ('lift', 'hard'):
        fields(tree, shared + ('components','placements','joins'), repair)
        fields(tree['components'], ('engine','chassis'))
        components = []
        for name in ('engine','chassis'):
            nodes = tree['components'][name]
            components.append(dict(name=name, summary=name, operations=compile_tree(nodes), expected_parts=len(nodes)))
        counts = {component['name']: component['expected_parts'] for component in components}
        assembly = compile_assembly(tree['placements'], tree['joins'], counts)
        design = dict(components=components, assembly_operations=assembly,
                      expected_parts=sum(counts.values())+len(tree['joins']))
    else:
        controls = ('control_config','control_sequence') if category == 'transport' else ()
        fields(tree, shared + ('nodes',) + controls, repair + (('control_design',) if controls else ()))
        design = dict(operations=compile_tree(tree['nodes']), expected_parts=len(tree['nodes']))
        if len(design['operations']) > 2000:
            raise ValueError('Compiled tree exceeds the original 2000-operation limit.')
        design.update({key: tree[key] for key in (*controls,'control_design') if key in tree})
        bindings = tree.get('control_config', [])
        if not isinstance(bindings, list) or any(
                not isinstance(binding, dict) or type(binding.get('block_id')) is not int
                or not 1 <= binding['block_id'] <= design['expected_parts'] for binding in bindings):
            raise ValueError('Control binding refers to an invalid node ID.')
    design.update({field: tree[field] for field in (*shared,*repair) if field in tree})
    design['construction_tree'] = tree
    try:
        return parse_operations(json.dumps(design), category, level)
    except OverflowError:
        raise ValueError('Construction tree contains an out-of-range number.') from None
