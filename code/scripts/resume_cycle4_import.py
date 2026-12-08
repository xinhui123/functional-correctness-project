"""Resume t3xfer with verified machine filename entry and its existing campaign ledger."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import time
from unittest.mock import patch

import adaptive_game
import buildarena_game_profile as profile
import run_transport_agent as campaign

a = campaign.a
ROOT = campaign.DEFAULT_ROOT.with_name('t3xfer')
MACHINE = 'addd1783r2'
PREPARED_SHA = '92bf239d02b99767c4558731b384fcb9b6fbe3b14de04c07b596fd1edc01190e'


def enter_filename(window, name):
    """Unity can miss or duplicate typed characters. Read back what it actually received."""
    previous = window.paste()
    try:
        window.keys('ctrl', 'a')
        window.clipboard.copy(name)
        window.keys('ctrl', 'v')
        window.keys('ctrl', 'a')
        window.clipboard.copy('')
        window.keys('ctrl', 'c')
        # Unity's input control includes a trailing zero-width caret marker on copy.
        if window.paste().removesuffix('\u200b') != name:
            raise RuntimeError(f'Besiege filename field did not echo {name!r}. Import stopped.')
    finally:
        window.clipboard.copy(previous)


class VerifiedImportGame(adaptive_game.AdaptiveGame):
    def load(self, revision):
        original_text = self.game.text
        original_verify = self.game.verify_loaded_machine
        name = revision['machine_name']
        lua = Path(self.game.config.GAME_ROOT) / 'Besiege_Data/Mods/LuaScripting/LuaRoot/main.lua'
        stamp = None

        def enter(value):
            nonlocal stamp
            if value == name:
                enter_filename(self.game, name)
                stamp = lua.stat().st_mtime_ns if lua.exists() else None
            else:
                original_text(value)  # Level loader uses the same window.

        def verify(record):
            # A previous import-only check can leave the same Lua installed.
            # Require a new write before accepting the existing embedded-Lua check.
            deadline = time.monotonic() + 10
            while not lua.exists() or lua.stat().st_mtime_ns == stamp:
                self.game.check()
                if time.monotonic() >= deadline:
                    self.game.screenshot(self.run / 'physics_evaluation' / (record['id'] + '_import.png'))
                    raise RuntimeError('Besiege did not confirm a fresh machine import. Physics was not started.')
                time.sleep(.2)
            original_verify(record)

        with patch.object(self.game, 'text', enter), patch.object(self.game, 'verify_loaded_machine', verify):
            super().load(revision)


def checkpoint(root, ledger):
    run = Path(a.read(root / 'child04.json')['run'])
    if run.resolve().parent != root:
        raise ValueError('Candidate stage is outside this campaign.')
    child = run / 'design_01'
    manifest = a.read(child / 'manifest.json')
    receipt = root / 'import_recovery' / 'checkpoint.json'
    adapter_hash = a.digest(__file__)
    if receipt.exists() and a.read(receipt)['adapter_sha256'] != adapter_hash:
        raise ValueError('Import adapter changed since recovery.')
    if receipt.exists() and any(r.get('import_recovery') == str(receipt) for r in manifest['revisions']):
        return child  # Already prepared or evaluated. Never reset it a second time.
    stage = a.read(run / 'batch.json')
    campaign.batch.verify(run, stage)
    a.verify(child, manifest)
    revisions = manifest['revisions']
    if (len(ledger['history']) != 3 or len(revisions) != 3 or
            Path(stage['jobs'][0]['run']).resolve() != child.resolve() or
            [r['status'] for r in revisions] != ['evaluated', 'evaluated', 'infrastructure_error'] or
            any(req['status'] != 'returned' for req in manifest['requests'])):
        raise ValueError('Unexpected cycle, pending request, or revision history.')
    revision = revisions[-1]
    error = revision.get('error', '')
    if (revision['index'] != 2 or revision['id'] != MACHINE or
            revision['prepared_sha256'] != PREPARED_SHA or a.digest(revision['prepared_bsg']) != PREPARED_SHA or
            'game.verify_loaded_machine(revision)' not in error or
            f'LuaRoot does not match {MACHINE}. Physics was NOT started.' not in error):
        raise ValueError('Saved repair or import failure differs from the identified checkpoint.')
    game_root, _, _ = profile.read(profile.LOCAL_CONFIG)
    observer = game_root / 'Besiege_Data/Mods/BuildArenaObserver'
    if (any(revision.get(k) is not None for k in ('capture_dir', 'physics_wall_seconds', 'during_capture')) or
            any(p.exists() for p in (child / 'captures' / MACHINE, observer / 'captures' / MACHINE,
                                     Path(revision['csv_path'])))):
        raise ValueError('Found physics evidence for repair 2. Refusing to repeat the test.')
    receipt.parent.mkdir(parents=True, exist_ok=True)
    backup = receipt.parent / 'manifest_before_recovery.json'
    if not backup.exists():
        with backup.open('xb') as stream:
            stream.write((child / 'manifest.json').read_bytes())
    if a.digest(backup) != a.digest(child / 'manifest.json'):
        raise ValueError('Recovery backup differs from the interrupted checkpoint.')
    a.write(receipt, dict(at=a.now(), child=str(child), machine=MACHINE, prepared_sha256=PREPARED_SHA,
                          previous_manifest_sha256=a.digest(backup), adapter_sha256=adapter_hash))
    revision.update(status='prepared', import_recovery=str(receipt))
    revision.setdefault('recovered_errors', []).append(dict(at=a.now(), error=revision.pop('error')))
    manifest['status'] = 'planned'
    a.save(child, manifest)
    print(f'Prepared existing repair 2 for first physics evaluation: {MACHINE}', flush=True)
    return child


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--game-ready', action='store_true')
    mode.add_argument('--check-import', action='store_true', help='Verify the import in stopped Besiege, then exit.')
    args = parser.parse_args()
    root = ROOT.resolve(strict=True)
    with a.console.exclusive_runner(root):
        ledger = a.read(root / 'campaign.json')
        if ledger['status'] == 'finished':
            print('Campaign already finished.')
            return
        with ExitStack() as locks:
            for shared in (a.STORE / 'batch_runner', a.STORE):
                locks.enter_context(a.console.exclusive_runner(shared))
            child = checkpoint(root, ledger)
        if args.check_import:
            revision = a.read(child / 'manifest.json')['revisions'][-1]
            if revision['id'] != MACHINE or revision['status'] != 'prepared':
                raise ValueError('Import-only check requires the pending repair.')
            with profile.use(profile.LOCAL_CONFIG), VerifiedImportGame(child) as game:
                game.load(revision)
                if game.bridge.command('ping').get('simulating', '').lower() != 'false':
                    raise RuntimeError('Expected stopped physics after import.')
                print('Repair 2 import verified. Besiege is stopped and ready for its first physics test.')
            return
        with patch.object(adaptive_game, 'AdaptiveGame', VerifiedImportGame):
            campaign.run_campaign(root, ledger)


if __name__ == '__main__':
    main()
