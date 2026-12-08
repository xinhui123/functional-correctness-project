"""Read-only readiness report; never prints credentials or drives the game UI."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "baseline" / "BuildArena"
DEFAULT_GAME = Path(r"C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=DEFAULT_GAME)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = args.game / "Besiege_Data"
    mod_files = list((data / "Mods").rglob("*")) if (data / "Mods").exists() else []
    lua_candidates = [str(p) for p in mod_files if p.is_file() and "lua" in str(p).lower()]
    version = None
    version_file = data / "Mods" / "Config" / "Modding.xml"
    if version_file.exists():
        for item in ET.parse(version_file).getroot():
            if item.get("key") == "maintenance-lastGameVersion":
                version = item.text
    modules = ["yaml", "numpy", "pandas", "quaternion", "fcl", "trimesh",
               "autogen_core", "autogen_agentchat", "autogen_ext", "sqlmodel",
               "win32api", "pyautogui", "pynput", "keyboard", "pyperclip"]
    dependencies = {name: importlib.util.find_spec(name) is not None for name in modules}
    verification_path = ROOT / "outputs" / "buildarena" / "lua_probe" / "verification.json"
    verification = json.loads(verification_path.read_text(encoding="utf-8")) if verification_path.exists() else {}
    main_dll = data / "Mods" / "LuaScripting" / "Main.dll"
    main_hash = hashlib.sha256(main_dll.read_bytes()).hexdigest().upper() if main_dll.is_file() else None
    verified_same_install = (verification.get("mod_runtime_verified", False)
                            and verification.get("game_version") == version
                            and verification.get("main_dll_sha256") == main_hash
                            and args.game.resolve() == DEFAULT_GAME.resolve())
    report = {
        "python": sys.version, "platform": platform.platform(),
        "upstream_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=BASELINE, text=True).strip(),
        "distribution": "standalone archive (user reported); no Steam dependency assumed",
        "game_root": str(args.game), "executable_exists": (args.game / "Besiege.exe").is_file(),
        "version_from_mod_config": version,
        "saved_machines_exists": (data / "SavedMachines").is_dir(),
        "custom_levels_exists": (data / "CustomLevels").is_dir(),
        "lua_mod_candidates": lua_candidates,
        "lua_main_dll_sha256": main_hash,
        "lua_mod_runtime_verified": verified_same_install,
        "lua_verification_report": str(verification_path) if verified_same_install else None,
        "openai_key_present": bool(os.environ.get("OPENAI_API_KEY")),
        "dependencies": dependencies,
        "simulation_ready": False,
        "note": "Mod file discovery does not prove runtime compatibility. UI calibration still required.",
    }
    if dependencies["yaml"]:
        import yaml
        with (BASELINE / "levels.yaml").open(encoding="utf-8") as stream:
            report["tasks"] = [{"category": d["category"], "level": d["level"]} for d in yaml.safe_load_all(stream) if d]
    result = json.dumps(report, indent=2)
    print(result)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
