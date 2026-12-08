"""Prepare a private research ZIP for manual Google Drive transfer.

Default: show the plan. --create: cold archive with ZIP64 and a SHA-256 sidecar.
External game/chat/meeting files appear inside research/_migration_external in
the ZIP, without copying them into the source project. No upload/model calls.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import time
import uuid
import zipfile


def native(path: Path) -> str:
    value = str(path.resolve())
    if os.name == 'nt' and not value.startswith('\\\\?\\'):
        return '\\\\?\\UNC\\' + value[2:] if value.startswith('\\\\') else '\\\\?\\' + value
    return value


def source_plan() -> list[tuple[Path, str]]:
    research = Path(__file__).resolve().parents[2]
    home = Path.home()
    extras = 'research/_migration_external/'
    sources = [
        (research, 'research'),
        (home / 'Downloads/Besiegev1.90-25333/Besiegev1.90-25333', extras + 'Besiege/installation'),
        (home / 'AppData/LocalLow/Spiderling Games', extras + 'Besiege/user_profile'),
        (home / '.codex', extras + 'Codex/home'),
        (home / 'AppData/Local/Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Roaming/Codex', extras + 'Codex/app_roaming'),
    ]
    for name in ('meeting_20261106.md', 'Transcript.md', '4 Fusionopolis Way.m4a', '4 Fusionopolis Way 2.m4a'):
        sources.append((home / 'Downloads' / name, extras + 'MeetingSources/' + name))
    for path in sorted(research.parent.iterdir()):
        if path.is_file():
            sources.append((path, extras + 'ProjectDocuments/' + path.name))
    return sources


def validate_destination(output: Path, sources: list[tuple[Path, str]]) -> None:
    if output.suffix.lower() != '.zip':
        raise ValueError('Output must end in .zip.')
    for source, _ in sources:
        if output == source.resolve() or output.is_relative_to(source.resolve()):
            raise ValueError('ZIP must be OUTSIDE every source folder; use Desktop/research_migration.zip.')
    if output.exists() or output.with_suffix('.zip.sha256').exists():
        raise FileExistsError('Destination ZIP or checksum already exists; choose a new name.')
    if not output.parent.is_dir():
        raise FileNotFoundError('Destination parent folder must already exist.')


def require_closed_apps() -> None:
    if os.name != 'nt':
        return
    result = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True,
                            text=True, check=True)
    busy = []
    for row in csv.reader(io.StringIO(result.stdout)):
        if len(row) < 2 or not row[1].isdigit() or int(row[1]) in {os.getpid(), os.getppid()}:
            continue
        if row[0].lower() in {'codex.exe', 'besiege.exe', 'python.exe', 'pythonw.exe'}:
            busy.append(f'{row[0]} PID {row[1]}')
    if busy:
        raise RuntimeError('Close Codex, Besiege and other Python runners first: ' + '; '.join(busy))


def archive_sources(output: Path, sources: list[tuple[Path, str]]) -> dict:
    """Write a new archive; leave a labelled partial on failure, never originals."""
    validate_destination(output, sources)
    missing = [str(p) for p, _ in sources if not p.exists()]
    if missing:
        raise FileNotFoundError('Expected source(s) missing; inspect before packaging: ' + '; '.join(missing))
    receipt = dict(started_utc=datetime.now(timezone.utc).isoformat(),
                   sources=[dict(source=str(p), archive_path=a) for p, a in sources],
                   files=0, uncompressed_bytes=0, skipped_links=[],
                   note='Cold private archive. Contains credentials. Native cross-host Codex import is not guaranteed.')
    partial = output.with_name(output.name + '.' + uuid.uuid4().hex[:8] + '.partial')
    seen = set()
    last_progress = time.monotonic()

    def add_file(z: zipfile.ZipFile, path: Path, name: str) -> None:
        nonlocal last_progress
        if path.is_symlink():
            receipt['skipped_links'].append(str(path))
            return
        if name in seen:
            raise ValueError('Archive entry collision: ' + name)
        seen.add(name)
        before = path.stat()
        z.write(native(path), name)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise RuntimeError('Source changed while copying; stop writers and retry with a NEW ZIP: ' + str(path))
        receipt['files'] += 1
        receipt['uncompressed_bytes'] += before.st_size
        if time.monotonic() - last_progress >= 10:
            print(f'Archived {receipt["files"]:,} files; {receipt["uncompressed_bytes"] / 2**30:.2f} GiB read', flush=True)
            last_progress = time.monotonic()

    def walk_error(error: OSError) -> None:
        raise error

    try:
        with zipfile.ZipFile(native(partial), mode='x', compression=zipfile.ZIP_DEFLATED,
                             compresslevel=1, allowZip64=True, strict_timestamps=False) as z:
            for source, archive_root in sources:
                print('Adding: ' + str(source), flush=True)
                if source.is_file():
                    add_file(z, source, archive_root)
                    continue
                reserved = source / '_migration_external'
                if archive_root == 'research' and reserved.exists():
                    raise ValueError('research/_migration_external already exists; inspect to avoid duplicate/stale extras.')
                for folder, dirs, files in os.walk(native(source), followlinks=False, onerror=walk_error):
                    for dirname in list(dirs):
                        p = Path(folder) / dirname
                        if p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()):
                            receipt['skipped_links'].append(str(p))
                            dirs.remove(dirname)
                    relative = os.path.relpath(folder, native(source))
                    prefix = PurePosixPath(archive_root)
                    if relative != '.':
                        prefix = prefix.joinpath(*Path(relative).parts)
                    z.writestr(str(prefix) + '/', b'')
                    for filename in files:
                        add_file(z, Path(folder) / filename, str(prefix / filename))
            receipt['finished_utc'] = datetime.now(timezone.utc).isoformat()
            z.writestr('research/_migration_external/MIGRATION_RECEIPT.json', json.dumps(receipt, indent=2))
        # Confirm the completed directory is readable. Full CRC verification is a
        # separate user command, especially useful after Drive download.
        with zipfile.ZipFile(native(partial)) as z:
            if sum(not item.is_dir() for item in z.infolist()) != receipt['files'] + 1:
                raise RuntimeError('Archive directory count mismatch.')
        if output.exists():
            raise FileExistsError('Destination appeared during packaging; preserving partial archive.')
        partial.rename(output)
        print('Computing SHA-256; this reads the completed ZIP once...', flush=True)
        digest = hashlib.sha256()
        with open(native(output), 'rb') as f:
            while chunk := f.read(8 * 1024 * 1024):
                digest.update(chunk)
        checksum = output.with_suffix('.zip.sha256')
        with checksum.open('x', encoding='utf-8') as f:
            f.write(digest.hexdigest() + '  ' + output.name + '\n')
        print('ZIP: ' + str(output), flush=True)
        print('SHA-256: ' + digest.hexdigest(), flush=True)
        print('Checksum file: ' + str(checksum), flush=True)
        print('No upload performed. Upload both files privately; retain originals until restore succeeds.', flush=True)
        return receipt
    except BaseException:
        if partial.exists():
            print('Incomplete archive retained: ' + str(partial) + '. Do not upload it as a completed backup.', flush=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--create', action='store_true', help='Create archive after closing writers; otherwise show plan only.')
    args = parser.parse_args()
    output = args.output.resolve()
    sources = source_plan()
    validate_destination(output, sources)
    for source, name in sources:
        print(('FOUND ' if source.exists() else 'MISSING ') + str(source) + ' -> ' + name, flush=True)
    print('Output: ' + str(output), flush=True)
    print('ZIP64 includes hidden/ignored files and archival environments. External game/chat files are nested under research/_migration_external.', flush=True)
    print('PRIVATE archive: includes API config and Codex credentials/history. ZIP is not encrypted. Do not share the Drive link publicly.', flush=True)
    if args.create:
        require_closed_apps()
        archive_sources(output, sources)
    else:
        print('PLAN ONLY: nothing copied, compressed or uploaded.', flush=True)


if __name__ == '__main__':
    main()
