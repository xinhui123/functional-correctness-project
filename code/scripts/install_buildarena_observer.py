"""Build the local observer against this Besiege installation. Never start or stop the game."""
import argparse
import csv
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT/'outputs/observer_build'
SOURCE = ROOT/'code/observer'
FILES = ('BuildArenaObserver.dll','Mod.xml')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(root):
    data = root/'Besiege_Data'
    managed = data/'Managed'
    if not (root/'Besiege.exe').is_file():
        raise FileNotFoundError('Set game_root in buildarena.local.json or pass --game-root.')
    compiler = Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    refs = [managed/(lib+'.dll') for lib in ('mscorlib','System','System.Core','UnityEngine',
                                           'Assembly-CSharp','Assembly-CSharp-firstpass')]
    refs.append(data/'Mods/LuaScripting/Main.dll')
    BUILD.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(compiler), '/nologo','/noconfig','/nostdlib+','/target:library','/optimize+',
                    '/out:'+str(BUILD/FILES[0]), *['/reference:'+str(lib) for lib in refs],
                    str(SOURCE/'BuildArenaObserver.cs')], check=True)
    shutil.copyfile(SOURCE/FILES[1],BUILD/FILES[1])
    print('Built', BUILD, digest(BUILD/FILES[0]))


def game_running():
    tasks = subprocess.check_output(['tasklist','/FI','IMAGENAME eq Besiege.exe','/FO','CSV','/NH'],
                                    text=True,errors='replace')
    return any(r and r[0].lower()=='besiege.exe' for r in csv.reader(tasks.splitlines()))


def install(root):
    # Always recheck just before touching game files, even after a startup preflight.
    if game_running():
        raise RuntimeError('Save your work and close Besiege before installing. No game files changed.')
    target = root/'Besiege_Data/Mods/BuildArenaObserver'
    target.mkdir(parents=True,exist_ok=True)
    backup = ROOT/'outputs/observer_backups'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    changed = [name for name in FILES if not (target/name).exists() or digest(target/name)!=digest(BUILD/name)]
    for name in changed:
        if (target/name).is_file():
            backup.mkdir(parents=True,exist_ok=True)
            shutil.copy2(target/name,backup/name)
    if backup.is_dir():
        print('Preserved previous observer in', backup)
    for name in changed:
        stage = target/(name+'.pending')
        with stage.open('xb') as stream:
            stream.write((BUILD/name).read_bytes())
        stage.replace(target/name)
        if digest(target/name)!=digest(BUILD/name):
            raise IOError('Observer copy verification failed.')
    print('Installed', target)
    print('Start Besiege with BuildArena Observer and Lua Scripting enabled.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-root',type=Path)
    parser.add_argument('--build-only',action='store_true')
    args = parser.parse_args()
    root = args.game_root or Path(json.loads((ROOT/'buildarena.local.json').read_text(encoding='utf-8-sig'))['game_root'])
    build(root)
    if not args.build_only:
        install(root)


if __name__=='__main__':
    main()
