"""Immutable contract for the six-level pilot. No remote services."""
from pathlib import Path
import json
import hashlib
import os

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FAST = ROOT / 'outputs/fast'
PLAN = ROOT / 'reports/field_autonomy_20261223/plan.json'
SCOPED = ('delivery/delivery_level9', 'fetch/fetch_level1', 'fly/fly_level1',
          'fly/fly_level2', 'cogplate/cogplate_level0', 'cogplate/cogplate_level1')
WAVES = ('A','B','C','D','E1','E2','audit')
KINDS = ('turn','extract','ascent','transmission')


def read(p):
    return Path(p).read_text(encoding='utf-8-sig')


def load(p):
    return json.loads(read(p))


def encode(v):
    return json.dumps(v, allow_nan=False, separators=(',',':'), sort_keys=True)


def digest(v):
    return hashlib.sha256(encode(v).encode()).hexdigest()


def seed(*args):
    return int(digest(args)[:12],16)


def filehash(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p, v):
    p = Path(p)
    p.parent.mkdir(exist_ok=True, parents=True)
    temp = p.with_suffix(p.suffix+'.pending')
    temp.write_text(encode(v)+'\n',encoding='utf8')
    os.replace(temp,p)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def snapshot(p, v):
    if p.exists():
        check(digest(load(p))==digest(v), 'Immutable artifact differs: '+str(p))
    else:
        write(p,v)


def configuration():
    cfg = load(PLAN)
    ids = load(ROOT / cfg['scope'])['settings']
    check(tuple(ids)==SCOPED and set(cfg['family_adapters'])==set(ids), 'Scope mismatch')
    check(tuple(t['id'] for t in cfg['waves'])==WAVES and
          [t['groups_per_setting'] for t in cfg['waves']]==[4,2,2,2,2,2,2], 'Wave mismatch')
    check(cfg['retire_on_first_verified_win'] and cfg['primary_outcome']=='native_scene_win' and
          cfg['max_starts_total']==384 and cfg['max_starts_per_setting']==64 and
          cfg['provider_calls']==cfg['operator_calls']==0 and not cfg['live_source_edits'],
          'Invalid budget or intervention')
    return dict(cfg,status='frozen-pilot-v1')


CFG = configuration()


def contract():
    sources = [*HERE.glob('*.py'), HERE.parent/'run_field_autonomy.py', PLAN, ROOT / CFG['scope']]
    sources.extend(HERE.parent / (n+'.py') for n in (
        'field_generation','machine_campaign','machine_estimator','besiegefield_tasks',
        'besiegefield_windows_tasks','besiegefield_suite','besiegefield_online','recheck_search',
        'besiege_machine_import','field_study','benchmark_scenes'))
    base = ROOT/'baseline/BesiegeField'
    sources.extend([base/'AgenticCodes/data_processing.py',base/'AgenticCodes/config.py',
                    base/'AgenticCodes/properties/besiege_blocks.json',
                    base/'environments/env_files/level_menus.json'])
    sources.extend(base/'environments/env_files'/(ident+'.blv') for ident in SCOPED)
    import platform, numpy
    return dict(config=CFG, python=platform.python_version(), numpy=numpy.__version__,
                files={p.relative_to(ROOT).as_posix():filehash(p) for p in sources})
