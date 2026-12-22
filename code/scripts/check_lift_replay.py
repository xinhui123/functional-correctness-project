"""Offline dry run. Replay historical CSV evidence in a temporary project, never a new result."""
import tempfile
import json
from types import SimpleNamespace
from pathlib import Path
import machine_campaign as search


def audit_pairs(source, prepared, report):
    reference, current = search.verified(source), search.verified(prepared)
    if search.native.digest(source/'plan.json')!=current['request']['parent_sha256']:
        raise ValueError('Archived plan fingerprint mismatch.')
    checks = []
    with tempfile.TemporaryDirectory(dir=search.ROOT/'outputs') as scratch:
        work = Path(scratch)/'check'
        search.retest(source,work)
        for row in current['entries']:
            slot = row['slot']
            old = search.native.read(source/slot/'receipt.json')['job']
            fresh = search.native.read(prepared/slot/'receipt.json')['job']
            job = search.native.read(work/slot/'receipt.json')['job']
            for field in ('category','level','parts','tracked_ids','mass_ids','boolean_ids','duration_seconds'):
                if not (old[field]==job[field]==fresh[field]):
                    raise ValueError(f'{slot} changed {field}')
            raw = Path(old['directory'])/'raw_telemetry.txt'
            if search.native.digest(raw)!=old['raw_sha256']:
                raise ValueError('Reference telemetry changed in '+slot)
            sandbox = work/slot/'archived.txt'
            sandbox.write_bytes(raw.read_bytes().replace(old['id'].encode(),job['id'].encode()))
            search.adapter.score(work,job,sandbox,SimpleNamespace(task='lift',level=job['level'],limit=400))
            if job['csv_sha256']!=old['csv_sha256']:
                raise ValueError('Scoring CSV changed for '+slot)
            for key in ('max_height','elevation_change','pass','hacked'):
                if job['analysis'].get(key)!=old['analysis'].get(key):
                    raise ValueError(f'Different {key} for {slot}')
            checks.append(dict(slot=slot,old_height_m=old['analysis']['max_height'],
                               old_id=old['id'],fresh_id=fresh['id'],tracked_ids=fresh['tracked_ids'],
                               same_csv_sha256=job['csv_sha256'],prepared_sha256=fresh['prepared_sha256']))
    result = dict(description='Historical inputs replayed offline. No new physical scores.',
                  seed=reference['request']['seed'],pairs=checks)
    report.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(len(checks),'archived CSV hashes, outcomes and measurements matched.')


if __name__=='__main__':
    root = search.ROOT
    audit_pairs(root/'outputs/fast/flight', root/'outputs/fast/sky1',
                root/'reports/environment_audit_20261221/replay_checks.json')
