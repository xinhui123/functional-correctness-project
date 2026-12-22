"""Replay each selected bare Lift blueprint once. Only 'run' can open the game."""
import argparse
from contextlib import chdir, redirect_stdout
import csv
import hashlib
import io
import json
from pathlib import Path
import random
import re
from uuid import uuid4
from xml.etree import ElementTree as ET

import numpy as np

import buildarena_adaptive as native
import buildarena_game_profile as profile
from besiege_machine_import import keep_desktop_awake
from buildarena_mcts_physics import PhysicsGame

ROOT = native.ROOT
RUN = ROOT / "outputs/fast/chiral"
SOURCE = Path.home() / "Downloads/l5r2_chiral_8c_h0.bsg"
SHA = "b9d4f5cfe34b87e6a5bbe0436a7214ccd66f4a8bfff31ea5671b5f8062f41851"
NAMES = {0: "Starting Block", 15: "Small Wooden Block", 7: "Brace", 56: "Water Cannon", 47: "Torch"}
TARGET = 9004.7
XBRACE_SOURCE = Path.home() / "Downloads/lift_hard_9444m_l6r3.bsg"
XBRACE_SHA = "1249aadeb2242d6546e77daf5bf2ad3f9a9683189ac3584caa5aad06acaf71fe"
DESIGNS = {
    "chiral": (RUN, SOURCE, SHA),
    "xbrace": (ROOT / "outputs/fast/xbrace", XBRACE_SOURCE, XBRACE_SHA),
}
# These are comparison values, never measurements from our replay.
TARGETS = {SHA: TARGET, XBRACE_SHA: 9444.0}
EDITOR = "matrix_flat"
BARREN = "barren_expanse"
SCENES = {"editor": EDITOR, "barren": BARREN}
SEEDS = (63, 17)
SECONDS = 30
HZ = 25


def reference_height(digest, scene):
    # Older receipts used the rounded value in the filename. Preserve them.
    if scene not in SCENES.values():
        raise ValueError("Unknown replay scene.")
    return 9444.3 if scene == BARREN and digest == XBRACE_SHA else TARGETS[digest]


def editor_panel_visible(screen):
    """Recognize the open English LEVEL EDITOR panel. Absence cannot identify a sandbox."""
    from PIL import Image

    with Image.open(screen) as image:
        width, height = image.size
        # The two December 21 pre-import captures show eleven bright letter
        # groups above the editor toolbar. Compare spacing at the local UI scale.
        left, right = round(110 * width / 1920), round(308 * width / 1920)
        top, bottom = round(132 * height / 1080), round(178 * height / 1080)
        text = np.asarray(image.convert("L"))[top:bottom, left:right] > 180
    edges = np.flatnonzero(np.diff(text.any(axis=0), prepend=False, append=False))
    if len(edges) != 22:
        return False
    widths = (edges[1::2] - edges[::2]) * 1920 / width
    return bool(abs(text.any(axis=1).sum() * 1080 / height - 16) <= 3
                and np.allclose(widths, [8, 8, 11, 8, 8, 8, 9, 1, 9, 9, 9], atol=2))


class BarrenGame(PhysicsGame):
    """Keep a visual audit record in addition to the runtime preflight."""

    def level(self, environment):
        if environment != BARREN:
            raise ValueError("The sandbox replay cannot load a custom level.")
        from benchmark_scenes import ensure_scene
        ensure_scene(self.bridge, environment)
        self.game.check()
        evidence = self.run / "physics_evaluation" / ("selected_scene_" + uuid4().hex + ".png")
        self.game.screenshot(evidence)
        if editor_panel_visible(evidence):
            raise RuntimeError(
                "LEVEL EDITOR detected before import. Leave the editor, open Playground > "
                "Barren Expanse, stop simulation and retry. No flight started. Screen: " + str(evidence)
            )
        self.loaded_environment = environment
        print("Confirmed Barren Expanse. Screen saved to", evidence, flush=True)


def logger(mid, types):
    """Use BuildArena timing. All reference keys are generated from ordinal numbers."""
    jets = ", ".join(f"[{i}]=true" for i, k in types.items() if k == 56)
    source = f"""local frame_count = 0
local alpha1 = machine.new_key_emulator('Alpha1')
local jets = {{{jets}}}
local function play() end
local function update() end
local function late_update() end
local function fixed_update()
  frame_count = frame_count + 1
  current_time = frame_count / 100
  if current_time >= 2.0 then alpha1.start() end
  if current_time >= 32.0 then alpha1.stop() end
  if frame_count % 4 == 0 then
    local info = machine.get_machine_info()
    for i = 1, {len(types)} do
      local block
      if i == 1 then
        block = info.get_block_info(0)
      else
        block = info.get_block_info("bp_" .. tostring(i))
      end
      local p = block.position()
      local label = "ID_" .. tostring(i)
      if jets[i] then
        print(string.format("%.2f, %s, %s", current_time, label, tostring(block.burning())))
      end
      print(string.format("%.2f, %s, %.2f, %.2f, %.2f", current_time, label, p.x, p.y, p.z))
    end
  end
  end
local function on_gui() end
return {{play=play, update=update, late_update=late_update, fixed_update=fixed_update, on_gui=on_gui}}"""
    script = native.original_physics.buffered_lua(source, mid, SECONDS)
    if not all(f"MATRIX_{mark} {mid}" in script for mark in ("BEGIN", "END")):
        raise ValueError("Missing end-of-run logger.")
    return script


def render(original, mid):
    # Only the two inspected bare exports are accepted. Neither contains scripts.
    if hashlib.sha256(original).hexdigest() not in TARGETS or not re.fullmatch(r"bp[0-9a-f]{12}", mid):
        raise ValueError("Source or trial ID differs from the inspected blueprint.")
    root = ET.fromstring(original)
    root.set("name", mid+"_sim")
    types = {}
    for idx, block in enumerate(root.findall("Blocks/Block"), 1):
        types[str(idx)] = kind = int(block.get("id"))
        data = block.find("Data")
        if kind == 56:
            shoot = ET.SubElement(data, "StringArray", key="bmt-shoot")
            ET.SubElement(shoot, "String").text = "Alpha1"
            ET.SubElement(data, "Boolean", key="bmt-hold-to-fire").text = "True"
            ET.SubElement(data, "Single", key="bmt-strength").text = "4"
        ET.SubElement(data, "String", key="bmt-lua_module").text = "default"
        ET.SubElement(data, "String", key="bmt-lua_ref_key").text = f"bp_{idx}"
    for name, value in (("lua_files", "LuaRoot/main.lua"), ("lua_data", logger(mid, types)),
                        ("lua_modules_names", "default"), ("lua_modules_paths", "LuaRoot/main.lua")):
        ET.SubElement(root.find("Data"), "StringArray", key=name).text = value
    ET.SubElement(root.find("Data"), "Boolean", key="lua").text = "True"
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), types


def prepare(run, source, scene=EDITOR):
    original = source.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    if (run/"receipt.json").exists():
        r = verified(run, scene)
        if digest != r["source_sha256"]:
            raise ValueError("Source differs from existing trial.")
        return r
    mid = "bp"+uuid4().hex[:12]
    export, types = render(original, mid)
    reference = reference_height(digest, scene)
    run.mkdir(parents=True, exist_ok=False)
    (run/"source.bsg").write_bytes(original)
    prepared = run/(mid+"_sim.bsg")
    prepared.write_bytes(export)
    pool = [i for i, k in types.items() if k != 0]
    samples = {str(seed): random.Random(seed).sample(pool, 4) for seed in SEEDS}
    job = dict(id=mid, machine_name=mid+"_sim", prepared_bsg=str(prepared), parts=len(types),
               environment=scene, category="lift", level="hard", duration_seconds=SECONDS,
               prepared_sha256=native.digest(prepared), tracked_ids=list(types), mass_ids=[],
               boolean_ids=[i for i, k in types.items() if k == 56])
    receipt = dict(status="prepared", source_sha256=digest, job=job, types=types, samples=samples,
                   declared_target_m=reference, sources=native.sources(), created=native.now())
    if scene == BARREN:
        receipt["scene_selection"] = "requires runtime observer and screenshot"
    native.write(run/"receipt.json", receipt)
    return verified(run, scene)


def verified(run, scene=EDITOR):
    r = native.read(run/"receipt.json")
    job = r["job"]
    original = (run/"source.bsg").read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    expected, types = render(original, job["id"])
    name = job["id"]+"_sim"
    path = run/(name+".bsg")
    pool = [i for i, k in types.items() if k != 0]
    if (r["sources"] != native.sources() or r["types"] != types or r["source_sha256"] != digest
            or r["declared_target_m"] != reference_height(digest, scene)
            or (job["category"], job["level"]) != ("lift", "hard")
            or path.read_bytes() != expected or native.digest(path) != job["prepared_sha256"]
            or str(path) != job["prepared_bsg"] or job["machine_name"] != name
            or job["duration_seconds"] != SECONDS or job["environment"] != scene
            or job["tracked_ids"] != list(types) or job["parts"] != len(types)
            or job["boolean_ids"] != [i for i, k in types.items() if k == 56] or job["mass_ids"]
            or r["samples"] != {str(s): random.Random(s).sample(pool, 4) for s in SEEDS}):
        raise ValueError("Prepared machine, scoring inputs or instrumentation changed.")
    return r


def validate(raw, job):
    rows, _ = native.original_physics.validate_and_extract(raw, job)
    streams = {(i, 5): 0 for i in job["tracked_ids"]}
    streams.update({(i, 3): 0 for i in job["boolean_ids"]})
    for row in rows:
        key = (row[1][3:], len(row))
        if key not in streams or (len(row) == 3 and row[2] not in ("true", "false")):
            raise ValueError("Unexpected block or stream in telemetry.")
        streams[key] += 1
        if abs(float(row[0])-streams[key]/HZ) > .00001:
            raise ValueError(f"Missing or duplicate sample for {key}")
    if set(streams.values()) != {HZ*SECONDS}:
        raise ValueError("Incomplete trace.")
    return rows


def diagnostics(rows, types):
    """Separate flying debris from the central block and the non-brace assembly."""
    blocks = {i: [] for i in types}
    for row in rows:
        if len(row) == 5:
            blocks[row[1][3:]].append(list(map(float, row[2:])))
    pos = np.array(list(blocks.values())).transpose(1, 0, 2)
    y = pos[:, :, 1]
    t, b = np.unravel_index(y.argmax(), y.shape)
    peak_id = list(types)[b]
    body = np.array([k != 7 for k in types.values()])
    radii = np.linalg.norm(pos[:, body]-pos[:, :1], axis=2)
    changed = np.flatnonzero(abs(radii-radii[0]).max(axis=1) > .5)
    stop = int(changed[0]) if changed.size else len(y)
    return dict(peak_m=float(y[t, b]), peak_block=peak_id, peak_part=NAMES[types[peak_id]],
                peak_time_s=(int(t)+1)/HZ, root_at_peak_m=float(y[t, 0]), root_peak_m=float(y[:, 0].max()),
                body_median_peak_m=float(np.median(y[:, body], axis=1).max()),
                body_peak_before_radial_change_m=float(y[:stop, body].max()),
                first_radial_change_over_half_m_s=(stop+1)/HZ if changed.size else None,
                highest_by_part_m={NAMES[k]: float(y[:, np.array(list(types.values())) == k].max())
                                   for k in NAMES})


def analyze(run, r, rows):
    """Score two fixed samples and the complete trace from the same physical launch."""
    mid = r["job"]["id"]
    native.bootstrap_core()
    result = {"diagnostic": diagnostics(rows, r["types"]), "scores": {}}
    for label, ids in {**r["samples"], "all": list(r["types"])}.items():
        folder = run/f"lift_hard_{label}_bsg_0_sim"/"simulation"/mid
        folder.mkdir(parents=True, exist_ok=True)
        stem = mid + "_sim"
        native.write(folder/("block_id_"+stem+".json"), [{i: NAMES[k]} for i, k in r["types"].items()])
        (folder/(stem+".bsg")).write_bytes(Path(r["job"]["prepared_bsg"]).read_bytes())
        keep = {"ID_"+i for i in ids}
        path = folder/("simulation_log_"+stem+".csv")
        text = io.StringIO(newline="")
        csv.writer(text).writerows(row for row in rows if row[1] in keep)
        if path.exists() and path.read_bytes() != text.getvalue().encode():
            raise ValueError("Preserving a different existing CSV.")
        if not path.exists():
            path.write_bytes(text.getvalue().encode())
        with chdir(native.BASE), (folder/"scoring.log").open("w", encoding="utf-8") as log, redirect_stdout(log):
            from analyze.sim_lift import analyze_simulation_lift
            a = analyze_simulation_lift(machine_dir=str(folder), verbose=True)
        if a["num_blocks"] != len(r["types"]) or (a["category"], a["level"]) != ("lift", "hard"):
            raise ValueError("Incorrect block list or task metadata.")
        peak = max(float(v[3]) for v in rows if v[1] in keep and len(v) == 5)
        if abs(peak-a["max_height"]) > 1e-6:
            raise ValueError("Scorer did not read the full height stream.")
        result["scores"][label] = dict(peak_m=peak, passed=bool(a["pass"]), flagged=bool(a["hacked"]),
                                       active_cannons=int(a["water_cannon_active"]), selected_ids=ids,
                                       gain_m=round(float(a["elevation_change"]), 3), csv_sha256=native.digest(path))
    return result


def execute(run, scene=EDITOR):
    (run/"physics_evaluation").mkdir(exist_ok=True)
    with native.console.exclusive_runner(run):
        r = verified(run, scene)
        if r["status"] == "scored":
            return r
        if r["status"] == "prepared":
            native.ensure_not_stopped(run)
            def commit(path):
                r.update(status="launched", native_raw=path, launched_at=native.now())
                native.write(run/"receipt.json", r)
            print("One 30 s Lift L3 diagnostic flight. No API calls.", flush=True)
            game_type = BarrenGame if scene == BARREN else PhysicsGame
            if scene == BARREN:
                print("Requires Playground > Barren Expanse in stopped build mode.", flush=True)
            with profile.use(profile.LOCAL_CONFIG), keep_desktop_awake(), game_type(run) as game:
                game.measure(r["job"], commit)
        if r["status"] != "launched":
            raise ValueError("Unrecognized launch status.")
        raw = run/"raw_telemetry.txt"
        if not raw.exists():
            captured = Path(r["native_raw"])
            if not captured.is_file():
                raise RuntimeError("Launch already recorded. No completed trace yet. Will not relaunch.")
            pending = run/"raw.pending"
            pending.write_bytes(captured.read_bytes())
            pending.replace(raw)
        rows = validate(raw.read_text(encoding="utf-8-sig"), r["job"])
        result = analyze(run, r, rows)
        r.update(status="scored", result=result, raw_sha256=native.digest(raw), rows=len(rows), scored_at=native.now())
        native.write(run/"summary.json", result)
        native.write(run/"receipt.json", r)
        return r


def report(run, r):
    print("Lift L3 blueprint replay |", r["status"], "|", run)
    print("Requested scene", r["job"]["environment"], r.get("scene_selection", ""))
    if r["job"]["environment"] == BARREN and r["status"] == "scored":
        screens = list((run / "physics_evaluation").glob("selected_scene_*.png"))
        if screens and editor_panel_visible(max(screens, key=lambda f: f.stat().st_mtime_ns)):
            print("WARNING: LEVEL EDITOR visible before import. Treat this as an editor repeat.")
    print(r["job"]["parts"], "parts | reference only", r["declared_target_m"], "m")
    print("Two 4-block projections in source order. All-block trace is diagnostic.")
    for seed, selected in r["samples"].items():
        print("Seed", seed, [(i, NAMES[r["types"][i]]) for i in selected])
        if not any(r["types"][i] == 56 for i in selected):
            print("  No cannon sampled. A passing height will trigger the propulsion flag.")
    if r["status"] == "scored":
        for label, s in r["result"]["scores"].items():
            print(label, "max_height", s["peak_m"], "m | elevation_change", s["gain_m"],
                  "m | pass", s["passed"], "| flagged", s["flagged"],
                  "| active cannons observed", s["active_cannons"])
        print(json.dumps(r["result"]["diagnostic"], indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "status", "run"))
    parser.add_argument("--design", choices=(*DESIGNS, "both"), default="chiral")
    parser.add_argument("--scene", choices=SCENES, default="barren",
                        help="barren requires Playground > Barren Expanse. editor is for archived status only.")
    parser.add_argument("--directory", type=Path,
                        help="Trial folder. With both designs, use separate chiral and xbrace subfolders.")
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    scene = SCENES[args.scene]
    if scene == EDITOR and args.action != "status":
        parser.error("Editor flights are archived diagnostics. Use --scene barren for new flights.")
    if args.design == "both" and args.source:
        parser.error("Use the two distinct default sources when selecting both designs.")
    if args.source and args.action != "prepare":
        parser.error("--source only applies to prepare.")
    trials = []
    for name in (DESIGNS if args.design == "both" else [args.design]):
        directory, default_source, digest = DESIGNS[name]
        if scene == BARREN:
            default_source = directory / "source.bsg" if (directory / "source.bsg").is_file() else default_source
            directory = directory.parent / "verified_sky" / name
        if args.directory:
            directory = args.directory / name if args.design == "both" else args.directory
        run = directory.resolve()
        if args.action == "prepare":
            source = args.source or default_source
            if native.digest(source) != digest:
                raise ValueError(f"Source does not match {name}.")
            r = prepare(run, source, scene)
        else:
            r = verified(run, scene)
        if r["source_sha256"] != digest:
            raise ValueError(f"Prepared trial does not match {name}.")
        trials.append((name, run, r))
    for name, run, r in trials:
        print("Selected design", name, flush=True)
        if args.action == "run":
            r = execute(run, scene)
        report(run, r)


if __name__ == "__main__":
    main()
