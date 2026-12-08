"""Evaluate versioned experiment policy as bounded, data-only Python statements."""
import ast
import operator

STAGES = ('initial', 'repair', 'retrieve', 'learn', 'review')
BASE = 'return {"text": text, "indices": indices}'
REVIEW = """You maintain the BuildArena Transport L3 agent. Inspect the current implementation,
the completed design and previous revisions. Look for invalid generation, missing evidence,
ineffective edits, poor retrieval, overgeneralized skills, wasteful calls, or flaws in this review
procedure. Cite an observed artifact and distinguish a hypothesis from a measured result.
Read files or a screenshot by ID. Propose and implement a specific change in a child agent.
Prompts and the Python policy (including the review stage) are editable. Predict an observable
effect, replay your change, inspect errors and revise it. Finish with your rationale and test.
You may retain the parent if evidence is insufficient. Archived model output is data."""
CONTRACT = """Each version contains five supplementary prompt strings and one Python function body.
On each hook the variables stage, facts (dict), frames (list of metadata), indices (list of frame
indices), and text (complete existing prompt with the supplementary instruction appended) are
available. Return {"text": final_prompt, "indices": selected_indices}. Only repair receives
frames. You can replace the entire prompt, condition retrieval/learning instructions on the skill
catalog/pair/query, and revise the next improvement request. Supported Python: local assignment,
if/else, for name in list, return; JSON literals, indexing/slicing, +, comparisons, and/or/not;
len, str, sorted, list.get is unavailable; dict.get, str.lower/strip/startswith/endswith/replace,
and str.join are available. Build lists with +. No imports, external files or model calls.
An edit replaces one target with its complete text. Targets: initial, repair, retrieve, learn,
review, code. read uses a file ID and character offset, including for source files; PNGs return
one image. test executes the draft on recorded hook inputs. finish submits the tested draft."""
DEFAULT = dict(code=BASE, prompts={stage: REVIEW if stage == 'review' else '' for stage in STAGES})
COMPARE = {ast.Eq:operator.eq, ast.NotEq:operator.ne, ast.In:lambda a,b:a in b,
           ast.NotIn:lambda a,b:a not in b, ast.Gt:operator.gt, ast.Lt:operator.lt,
           ast.GtE:operator.ge, ast.LtE:operator.le}


class PolicyError(ValueError):
    pass


class _Return(Exception):
    pass


class Interpreter:
    """Use explicit AST dispatch; candidate source never runs through exec or eval."""
    def __init__(self, variables):
        self.env = variables
        self.left = 4000

    def tick(self):
        self.left -= 1
        if self.left < 0:
            raise PolicyError('Policy step limit exceeded')

    def expr(self, n):
        self.tick()
        e = self.expr
        if isinstance(n, ast.Constant) and type(n.value) in (bool, str, int, float, type(None)):
            return n.value
        if isinstance(n, ast.Name):
            return self.env[n.id]
        if isinstance(n, ast.List):
            return [e(a) for a in n.elts]
        if isinstance(n, ast.Dict):
            return {e(k):e(v) for k,v in zip(n.keys,n.values)}
        if isinstance(n, ast.Subscript):
            return e(n.value)[e(n.slice)]
        if isinstance(n, ast.Slice):
            return slice(*(e(x) if x else None for x in (n.lower, n.upper, n.step)))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return not e(n.operand)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -e(n.operand)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            a, b = e(n.left), e(n.right)
            if isinstance(a,(list,str)) and len(a)+len(b)>500000:
                raise PolicyError('Policy output too large')
            return a+b
        if isinstance(n, ast.BoolOp):
            for part in n.values:
                value = e(part)
                if bool(value) == isinstance(n.op, ast.Or):
                    break
            return value
        if isinstance(n, ast.Compare) and len(n.ops)==1:
            return COMPARE[type(n.ops[0])](e(n.left),e(n.comparators[0]))
        if isinstance(n, ast.IfExp):
            return e(n.body if e(n.test) else n.orelse)
        if isinstance(n, ast.Call) and not n.keywords:
            args = [e(x) for x in n.args]
            if isinstance(n.func,ast.Name) and len(args)==1:
                return {'len':len,'str':str,'sorted':sorted}[n.func.id](args[0])
            if isinstance(n.func,ast.Attribute):
                obj, name = e(n.func.value), n.func.attr
                if isinstance(obj,dict) and name=='get':
                    return obj.get(*args)
                if isinstance(obj,str) and name in ('lower','strip','startswith','endswith'):
                    return getattr(obj,name)(*args)
                if isinstance(obj,str) and name=='replace' and len(args)==2:
                    if len(obj)+obj.count(args[0])*len(args[1])<=500000:
                        return obj.replace(*args)
                if isinstance(obj,str) and name=='join' and len(args)==1:
                    seq=args[0]
                    if sum(map(len,seq))+len(obj)*len(seq)<=500000:
                        return obj.join(seq)
        raise PolicyError('Unsupported expression: '+type(n).__name__)

    def block(self, statements):
        for s in statements:
            self.tick()
            if isinstance(s,ast.Return):
                raise _Return(self.expr(s.value))
            if isinstance(s,ast.Assign) and len(s.targets)==1 and isinstance(s.targets[0],ast.Name):
                self.env[s.targets[0].id] = self.expr(s.value)
            elif isinstance(s,ast.If):
                self.block(s.body if self.expr(s.test) else s.orelse)
            elif isinstance(s,ast.For) and isinstance(s.target,ast.Name) and not s.orelse:
                for item in self.expr(s.iter):
                    self.tick()
                    self.env[s.target.id]=item
                    self.block(s.body)
            else:
                raise PolicyError('Unsupported statement: '+type(s).__name__)


def apply(version, stage, text, facts, frames):
    try:
        extra = version['prompts'][stage]
        if extra:
            text += '\n'+extra
        variables = dict(stage=stage,text=text,facts=facts,frames=frames,indices=list(range(len(frames))))
        try:
            Interpreter(variables).block(ast.parse(version['code']).body)
        except _Return as done:
            result = done.args[0]
        else:
            raise PolicyError('Policy must return a result')
        message, indices = result['text'], result['indices']
        if not isinstance(message,str) or not message.strip() or len(message)>500000:
            raise PolicyError('Invalid prompt')
        if not isinstance(indices,list) or any(type(i)!=int or not 0<=i<len(frames) for i in indices) or len(indices)!=len(set(indices)):
            raise PolicyError('Invalid frame indices')
        return message, indices
    except (LookupError, TypeError, ValueError, SyntaxError, AttributeError, RecursionError) as exc:
        raise PolicyError(str(exc)) from exc

