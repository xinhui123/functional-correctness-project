"""Validate captured game output and run upstream CSV conversion/cleanup."""
from collections import Counter
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "baseline" / "BuildArena"
os.chdir(BASELINE)
sys.path.insert(0, str(BASELINE))
from simulation.operations import save_to_csv, clean_simulation_csv

probe = ROOT / "outputs" / "buildarena" / "lua_probe"
raw = (probe / "game_log_raw.txt").read_text(encoding="utf-8-sig")
rows = [list(map(str.strip, line.split(","))) for line in raw.splitlines() if line.strip()]
assert rows and all(len(row) == 5 for row in rows)
assert {row[1] for row in rows} == {"ID_1", "ID_2"}
for row in rows:
    for index in (0, 2, 3, 4):
        float(row[index])
csv_path = probe / "simulation_log_buildarena_lua_check.csv"
csv_path.write_text("", encoding="utf-8")
save_to_csv(raw, str(csv_path))
clean_simulation_csv(str(csv_path))
by_id = {}
for ident in sorted({row[1] for row in rows}):
    times = sorted({float(row[0]) for row in rows if row[1] == ident})
    differences = [round(b-a, 6) for a, b in zip(times, times[1:])]
    assert differences and set(differences) == {0.04}, (ident, set(differences))
    by_id[ident] = {"rows": sum(row[1] == ident for row in rows),
                    "first_time": times[0], "last_time": times[-1],
                    "sample_interval_seconds": 0.04, "sample_rate_hz": 25}
result = {
    "status": "passed", "benchmark_result": False,
    "mod_runtime_verified": True,
    "checks": ["game recognizes mod as ON", "Ctrl+L panel opens", "upstream BSG imports",
               "embedded Lua runs", "two block references resolve", "25 Hz position logging",
               "log text selectable and copyable", "upstream CSV save and cleanup"],
    "raw_rows": len(rows), "by_id": by_id,
    "game_version": "1.90-25333", "distribution": "standalone archive",
    "mod_version": "1.1.9", "mod_author_commit": "4ad0b42f053c69faf9f453405a2df83ed53c4cb7",
    "main_dll_sha256": "B472AFF0469B102F707CDB23B9575D03214160CCD26C2FD2A376989F70F0D307",
    "scene": "empty level editor", "csv": str(csv_path),
    "remaining": ["powered-block key emulation and ballast/heating paths not exercised",
                  "full unattended simulation loop not tested", "sandbox selection still pending"],
}
(probe / "verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
