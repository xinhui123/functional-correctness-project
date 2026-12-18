"""Paired text-only Sol repairs using the existing 45-case Jev experiment."""

import argparse
from decimal import Decimal
import math
from pathlib import Path
from unittest.mock import patch

import besiegefield_jev_repair as images_arm


RUN = images_arm.ROOT / 'outputs/bf_jev45_text'
PROTOCOL = 'besiegefield-jev-repair-text-v1'
read, write, save = images_arm.read, images_arm.write, images_arm.save
read_source_evidence = images_arm.evidence
score_shared_jev = images_arm.score_case


def text_evidence(case, setting):
    # Read the same archived telemetry without opening any archived camera frames.
    with patch.object(images_arm.tasks, 'repair_images', return_value=[]):
        return read_source_evidence(case, setting)


def paired_inputs():
    path = images_arm.RUN / 'manifest.json'
    image_run = read(path)
    cases = [{key: value for key, value in case.items() if key not in ('status', 'repair')}
             for case in image_run['jobs']]
    if (image_run['schema'] != images_arm.PROTOCOL or len(cases) != 45
            or image_run['cohort_sha256'] != images_arm.signature(cases)):
        raise ValueError(f'The image-enabled run does not contain the original 45-case cohort: {path}')
    for name, digest in image_run['source_hashes'].items():
        if images_arm.core.sha(name) != digest:
            raise ValueError(f'The image-enabled run pinned a different evaluator input: {name}')
    return image_run, cases


def validate_ranking(case, setting, ranking):
    scored = ranking['ranked']
    fixed = max(1, len(setting['base_program']))
    expected = set(range(fixed, len(case['program'])))
    if (len(scored) != len(expected) or {part['index'] for part in scored} != expected
            or any(type(part['index']) is not int or type(part['probability']) not in (int, float)
                   or not math.isfinite(part['probability']) or not 0 <= part['probability'] <= 1 for part in scored)):
        raise ValueError(f"Invalid cached Jev probabilities for case {case['id']}.")
    ordered = sorted(scored, key=lambda part: (-part['probability'], part['index']))
    if scored != ordered or ranking['selected'] != [part['index'] for part in ordered[:images_arm.TOP_TARGETS]]:
        raise ValueError(f"Cached Jev selection differs from its ranking for case {case['id']}.")


def ranking_path(case):
    return images_arm.RUN / 'designs' / case['id'] / 'jev_ranking.json'


def shared_ranking(run, case, image_run, payloads, key):
    shared = ranking_path(case)
    if shared.is_file():
        ranking = read(shared)
    else:
        # Both arms subsequently read the same paid Jev receipts. The caller holds the image run lock.
        ranking = score_shared_jev(images_arm.RUN, image_run, case, payloads, key)
    validate_ranking(case, image_run['settings'][case['task']], ranking)
    folder = run / 'designs' / case['id']
    local = folder / 'jev_ranking.json'
    if local.is_file() and read(local) != ranking:
        raise ValueError(f'The shared Jev ranking changed after this text-only case started: {shared}')
    write(local, ranking)
    write(folder / 'jev_source.json', dict(path=str(shared), sha256=images_arm.core.sha(shared)))
    return ranking


def estimate(cases, image_run):
    with patch.object(images_arm, 'evidence', text_evidence):
        budget = images_arm.estimate(cases, image_run['settings'], image_run['prices'])
    available = sum(ranking_path(case).is_file() for case in cases)
    return dict(sol_requests=budget['sol_requests'], sol_planning_usd=str(budget['sol_planning_usd']),
                max_physics_replays=budget['max_physics_replays'], shared_jev_rankings_available=available,
                shared_jev_full_cohort_usd=str(budget['jev_planning_usd']) if available < len(cases) else '0.00')


def run_case(run, manifest, case, setting, game, image_run, jev_key, sol_key):
    def score(target_run, _manifest, candidate, payloads, key):
        return shared_ranking(target_run, candidate, image_run, payloads, key)

    # Reuse the same Sol prompt builder, importer, evaluator and restart behaviour.
    with patch.multiple(images_arm, evidence=text_evidence, score_case=score):
        images_arm.run_case(run, manifest, case, setting, game, jev_key, sol_key)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate the paired text-only plan offline.')
    args = parser.parse_args(argv)
    image_run, cases = paired_inputs()
    images_arm.online.verify_installation(image_run)
    if args.check:
        budget = estimate(cases, image_run)
        for case in cases:
            if ranking_path(case).is_file():
                validate_ranking(case, image_run['settings'][case['task']], read(ranking_path(case)))
        print('Verified all 45 cases with zero Sol images and shared Jev inputs.')
        print(images_arm.canonical(budget))
        return

    (RUN / 'physics_evaluation').mkdir(parents=True, exist_ok=True)
    lock = images_arm.suite.console.exclusive_runner
    with lock(RUN), lock(images_arm.RUN):
        # Refresh the image checkpoint after taking its lock.
        image_run, cases = paired_inputs()
        fields = ('game_root', 'ui_calibration', 'settings', 'capture_profile', 'api_provider',
                  'model', 'jev_provider', 'jev_model', 'prices', 'cohort_sha256')
        contract = {key: image_run[key] for key in fields}
        source_hashes = dict(image_run['source_hashes'])
        launcher = Path(__file__).with_name('run_besiegefield_jev_text_only.ps1')
        source_hashes.update({str(p): images_arm.core.sha(p) for p in (Path(__file__), launcher)})
        contract.update(schema=PROTOCOL, repair_images=0, source_hashes=source_hashes,
                        paired_image_run=str(images_arm.RUN))
        path = RUN / 'manifest.json'
        if path.is_file():
            manifest = read(path)
            saved_cases = [{key: value for key, value in case.items() if key not in ('status', 'repair')}
                           for case in manifest['jobs']]
            if saved_cases != cases or any(manifest.get(key) != value for key, value in contract.items()):
                raise ValueError(f'Text-only cohort or evaluator inputs changed: {path}')
        else:
            print('Validating the paired text-only campaign.', flush=True)
            manifest = dict(contract, status='planned', jobs=[dict(case, status='pending') for case in cases],
                            requests=[], budget=estimate(cases, image_run), created_utc=images_arm.suite.now())
            save(RUN, manifest)

        print(f'Run directory: {RUN}\nAPI planning estimates in USD: {images_arm.canonical(manifest["budget"])}', flush=True)
        pending = [case for case in manifest['jobs'] if case['status'] == 'pending']
        if pending:
            images_arm.online.stop_check(RUN)
            with images_arm.online.Game(RUN, manifest) as game:
                need_sol = [case for case in pending if 'repair' not in case]
                sol_key = images_arm.online.check_api_access(manifest) if need_sol else None
                jev_key = images_arm.suite.api_key('openrouter') if any(not ranking_path(c).is_file() for c in need_sol) else None
                manifest['status'] = 'running'
                manifest.setdefault('started_utc', images_arm.suite.now())
                save(RUN, manifest)
                for case in pending:
                    images_arm.online.stop_check(RUN)
                    print(f"TEXT-ONLY CASE {case['id']}/45 {case['task']}", flush=True)
                    run_case(RUN, manifest, case, manifest['settings'][case['task']], game,
                             image_run, jev_key, sol_key)
                    images_arm.report(RUN, manifest)
            manifest.update(status='completed', finished_utc=images_arm.suite.now())
            save(RUN, manifest)
        images_arm.report(RUN, manifest)
        print(f'Finished. Results: {RUN / "summary.json"}', flush=True)


if __name__ == '__main__':
    main()
