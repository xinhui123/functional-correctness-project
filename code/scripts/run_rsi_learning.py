"""Discover, qualify and reuse an executable skill with the native BuildArena scorer."""

import argparse
import json
from pathlib import Path
import uuid

import buildarena_adaptive as a
import buildarena_adaptive_batch as batch
import rsi_improver
import rsi_learning as learning
import rsi_skills
import run_rsi_skills as legacy
import strategy_evidence
import strategy_workflow


STORE = legacy.STORE / 'learning'


def read_library(store):
    path = store/'library.json'
    return a.read(path) if path.is_file() else learning.new_library()


def lock(store):
    (store/'physics_evaluation').mkdir(parents=True, exist_ok=True)
    return a.console.exclusive_runner(store)


def scored(revision, directory):
    analysis = a.read(directory/'analysis.json')
    if (revision['status'] != 'evaluated' or analysis != revision['analysis']
            or type(analysis.get('pass')) is not bool):
        raise ValueError('The manifest must agree with its saved native score.')
    files = (legacy.archived_path(revision['csv_path']),
             legacy.archived_path(revision['capture_dir'])/'raw_telemetry.txt')
    if [a.digest(p) for p in files] != [revision['csv_sha256'], revision['raw_sha256']]:
        raise ValueError('Saved physics evidence differs from its recorded hashes.')
    return analysis


def lineage(manifest_path):
    initial = a.read(manifest_path.parent/'revisions/r00/design.json')
    return strategy_evidence.fingerprint(initial)


def check_sources(manifest):
    for filename, previous in manifest['source_hashes'].items():
        if a.digest(legacy.archived_path(filename)) != previous:
            raise ValueError('The saved failure used a different task, builder or scorer.')


def discover(store, path, before_index, after_index):
    if after_index <= before_index:
        raise ValueError('The passing revision must follow the failed revision.')
    model, before, base, program, _ = legacy.source_case(path, before_index)
    check_sources(model)
    scored(before, base)
    after = next((r for r in model['revisions'] if r['index'] == after_index), None)
    directory = path.parent/'revisions'/f'r{after_index:02}'
    if after is None or scored(after, directory)['pass'] is not True:
        raise ValueError('The selected later revision has no native pass.')
    repaired = a.read(directory/'design.json')
    skill = learning.extract_skill(program, repaired)
    patched, _ = learning.apply_skill(program, before['analysis'], skill, model['category'], model['level'])
    if learning.operational(patched['operations']) != learning.operational(repaired['operations']):
        raise ValueError('The learned program does not reproduce the recorded edit.')
    geometry = rsi_skills.verify_export(legacy.archived_path(before['machine_bsg']),
                                       legacy.archived_path(after['machine_bsg']),
                                       len(skill['edges']), skill['connector_type'])
    proof = dict(manifest=str(path), before_revision=before_index, after_revision=after_index,
                 before_sha256=a.digest(base/'design.json'), after_sha256=a.digest(directory/'design.json'),
                 export=geometry)
    observation = dict(id=rsi_improver.digest(proof), origin=lineage(path), program=skill,
                       effect=1, topic='added_braces', stratum=model['level'], verdict='support')
    with lock(store):
        library = read_library(store)
        chosen, trace = learning.nominate(library, [observation])
        key = learning.remember(library, chosen, trace)
        evidence = store/'evidence'/f"{observation['id']}.json"
        a.write(evidence, proof)
        a.write(store/'library.json', library)
    return dict(candidate=key, status='active' if key in library['active'] else 'pending',
                retained_poses=geometry['retained_poses'], inferred_braces=geometry['added_braces'],
                program=skill, evidence=str(evidence))


def prepare(store, path, index, mode, key=None):
    source, revision, directory, design, prompt = legacy.source_case(path, index)
    check_sources(source)
    analysis = scored(revision, directory)
    origin = lineage(path)
    library = read_library(store)
    if mode == 'reuse':
        selection = learning.select_active(library, design, analysis, source['category'], source['level'])
        if selection is None:
            raise ValueError('The release has no qualified skill that applies to this failure.')
        key, patched, roles = selection
    else:
        if key is None and len(library['candidates']) == 1:
            key = next(iter(library['candidates']))
        if key not in library['candidates']:
            raise ValueError('Select a candidate ID from the discovery result.')
        record = library['candidates'][key]
        if origin in record['sources'] or origin in record['tests']:
            raise ValueError('Use a distinct failed starting design for this qualification.')
        patched, roles = learning.apply_skill(design, analysis, record['program'],
                                              source['category'], source['level'])
    skill = library['candidates'][key]['program']
    run = store/'trials'/uuid.uuid4().hex[:10]
    (run/'physics_evaluation').mkdir(parents=True)
    scripts = [__file__, learning.__file__, rsi_improver.__file__, rsi_skills.__file__,
               legacy.__file__, a.__file__, a.generation.__file__, a.generation.single.__file__,
               a.original_physics.__file__, a.console.__file__, strategy_workflow.__file__]
    pinned = {str(Path(p).resolve()): a.digest(p) for p in scripts}
    arm, manifest = legacy.new_arm(run, 'trial', source, prompt, patched, 1, pinned)
    built = legacy.build_variant(arm, manifest, 0, patched, legacy.archived_path(revision['machine_bsg']),
                                 len(skill['edges']), skill)
    if built['status'] != 'prepared':
        raise ValueError(f'The edit did not produce a valid native export. Inspect {arm}.')
    plan = dict(mode=mode, candidate=key, roles=roles, origin=origin, release=library['release'],
                source=str(path), source_revision=index, source_sha256=a.digest(path),
                design_sha256=a.digest(built['design_path']),
                export_sha256=a.digest(built['machine_bsg']))
    a.write(run/'trial.json', plan)
    return dict(run=str(run), model_calls=0, physics_trials=1, **plan)


def run_trial(store, run):
    if run.parent != store/'trials':
        raise ValueError('Select a trial prepared in this library store.')
    with a.console.exclusive_runner(run):
        plan = a.read(run/'trial.json')
        if a.digest(plan['source']) != plan['source_sha256']:
            raise ValueError('The saved starting evidence changed after preparation.')
        arm = run/'trial'
        manifest = a.read(arm/'manifest.json')
        a.verify(arm, manifest)
        revision = manifest['revisions'][0]
        if (a.digest(revision['machine_bsg']) != plan['export_sha256']
                or a.digest(revision['design_path']) != plan['design_sha256']):
            raise ValueError('The prepared edit changed after export verification.')
        if revision['status'] != 'evaluated':
            if plan['mode'] == 'qualify':
                record = read_library(store)['candidates'][plan['candidate']]
                if plan['origin'] in record['sources'] or plan['origin'] in record['tests']:
                    raise ValueError('The planned lineage is no longer independent of this candidate.')
            batch.check_observer()
            strategy_workflow.run_strategy(arm, game_ready=True, physics_only=True)
            revision = a.read(arm/'manifest.json')['revisions'][0]
        analysis = scored(revision, Path(revision['directory']))
        receipt = dict(run=str(run), candidate=plan['candidate'], mode=plan['mode'],
                       passed=analysis['pass'], analysis_sha256=a.digest(Path(revision['directory'])/'analysis.json'))
        if plan['mode'] == 'qualify':
            with lock(store):
                library = read_library(store)
                active = learning.record_result(library, plan['candidate'], plan['origin'],
                                                str(run/'result.json'), analysis['pass'])
                receipt.update(active=active, release=library['release'])
                a.write(run/'result.json', receipt)
                a.write(store/'library.json', library)
        else:
            a.write(run/'result.json', receipt)
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('discover', 'prepare', 'run', 'status'))
    parser.add_argument('--store', type=Path, default=STORE)
    parser.add_argument('--source-manifest', type=Path, default=legacy.DEFAULT_SOURCE)
    parser.add_argument('--revision', type=int)
    parser.add_argument('--after-revision', type=int)
    parser.add_argument('--mode', choices=('qualify', 'reuse'), default='qualify')
    parser.add_argument('--candidate')
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--game-ready', action='store_true')
    args = parser.parse_args()
    store = args.store.resolve()
    path = args.source_manifest.resolve()
    if args.stage == 'discover':
        before, after = args.revision, args.after_revision
        if before is None and after is None:
            revisions = a.read(path)['revisions']
            pair = next(((left['index'], right['index']) for left, right in zip(revisions, revisions[1:])
                         if left.get('analysis', {}).get('pass') is False
                         and right.get('analysis', {}).get('pass') is True), None)
            if pair is None:
                raise ValueError('This design has no scored fail-to-pass repair.')
            before, after = pair
        elif before is None:
            before = after-1
        elif after is None:
            after = before+1
        result = discover(store, path, before, after)
    elif args.stage == 'prepare':
        result = prepare(store, path, 0 if args.revision is None else args.revision, args.mode, args.candidate)
    elif args.stage == 'run':
        if args.run_dir is None or not args.game_ready:
            parser.error('Supply --run-dir and confirm stopped calibrated Besiege with --game-ready.')
        result = run_trial(store, args.run_dir.resolve())
    else:
        result = read_library(store)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
