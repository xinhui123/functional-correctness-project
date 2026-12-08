"""Offline integration check of real upstream geometry, collision, BSG and DB code.

This hand-built diagnostic is not an LLM sample or a benchmark success.
"""
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "baseline" / "BuildArena"
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "outputs" / "buildarena" / "matplotlib"))
os.chdir(BASELINE)  # upstream loads blocks/configs relative to cwd
sys.path.insert(0, str(BASELINE))


def main():
    from spatial.build import Machine
    from scheduler.task_db import init_db
    from agents import model_clients
    from config import SavedMachines

    output = BASELINE / "datacache" / "offline_smoke"
    output.mkdir(parents=True, exist_ok=True)
    # Do not use the configured game path for this offline diagnostic.
    stage = output / "SavedMachines"
    stage.mkdir(exist_ok=True)
    machine = Machine(name="offline_smoke", save_dir=str(stage), db_path=str(output / "task_database.db"))
    machine.start(note="Offline installation diagnostic; not a benchmark sample")
    assert machine.num_blocks == 1
    machine.attach_block_to("1", "A", "Small Wooden Block")
    assert machine.num_blocks == 2, machine.prompt
    machine.to_file(str(output / "machine"))
    xml_path = output / "machine" / "offline_smoke.bsg"
    document = ET.parse(xml_path)
    assert document.getroot().tag == "Machine"
    assert xml_path.read_bytes() == (stage / xml_path.name).read_bytes()
    restored = Machine(name="roundtrip", save_dir=str(stage), db_path=str(output / "roundtrip.db"))
    restored.from_file(str(output / "machine" / "offline_smoke.json"))
    assert restored.num_blocks == machine.num_blocks
    init_db(str(output / "task_database.db"))
    result = {"status": "passed", "benchmark_result": False,
              "checks": ["model registry without credentials", "native FCL collision manager",
                         "two-block construction", "BSG XML export", "operation-history round trip", "SQLite initialization"],
              "blocks": machine.num_blocks, "registered_models": list(model_clients),
              "artifact": str(xml_path), "configured_saved_machines": SavedMachines}
    (output / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
