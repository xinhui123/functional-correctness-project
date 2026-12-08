"""Export a diagnostic with upstream Lua tracking; no API call or benchmark claim."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "baseline" / "BuildArena"
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "outputs" / "buildarena" / "matplotlib"))
os.chdir(BASELINE)
sys.path.insert(0, str(BASELINE))

from spatial.build import Machine

output = ROOT / "outputs" / "buildarena" / "lua_probe"
output.mkdir(parents=True, exist_ok=True)
machine = Machine(name="buildarena_lua_check", save_dir=str(output), db_path=str(output / "probe.db"))
machine.start(note="Lua mod installation diagnostic; not a benchmark sample")
machine.attach_block_to("1", "A", "Small Wooden Block")
assert machine.num_blocks == 2
for block in machine.blocks.values():
    block.tracking = True
machine.to_file(str(output))
print(output / "buildarena_lua_check.bsg")
