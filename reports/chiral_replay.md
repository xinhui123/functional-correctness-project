# Lift L3 replay of the two supplied blueprints

**21 December update.** The [scene audit](lift_scene_20261221/README.md) identifies a ceiling near 1,490 m in the original Level Editor setup. For the matched retest, open **Playground → Barren Expanse** and use `run --scene barren --design both`. The original command below reads the two completed editor receipts.

| Design | Source | Parts | Braces | Comparison height | Tracking |
|---|---|---:|---:|---:|---|
| Chiral | [l5r2_chiral_8c_h0](../outputs/fast/chiral/source.bsg) | 44 | 17 | 9,004.7 m from the screenshot | [Receipt](../outputs/fast/chiral/receipt.json) |
| X-brace | [lift_hard_9444m_l6r3](../outputs/fast/xbrace/source.bsg) | 52 | 25 | 9,444 m from the filename | [Receipt](../outputs/fast/xbrace/receipt.json) |

Both comparison heights are unverified. The second file names its machine `l6r3_xbrace_8c_h0`. The 27 non-brace parts have identical transforms in the two files. The second keeps 16 braces, shifts one vertical brace from x = −0.5 to x = +0.5, and adds four diagonals between levels and four more connections within the upper and lower levels. The [instrumented second copy](../outputs/fast/xbrace/bp3f86f8644c37_sim.bsg) uses the same settings as the first.

The [source copy](../outputs/fast/chiral/source.bsg) has 44 parts, including 8 water cannons, 8 torches, 10 small wooden blocks, 17 braces and 1 starting block. All eight recoil axes point straight up. The cannons form a compact fourfold pattern around the central column. The filename alone does not imply that the jets are tilted. The bare export has no embedded Lua or cannon key or strength settings.

The [test copy](../outputs/fast/chiral/bp39576dd13539_sim.bsg) preserves every GUID, transform, scale, brace endpoint and global pose. It adds local BuildArena controls, tracking keys and the measurement script. The local runner uses the flat level, sets the machine on the ground, holds Alpha1 from 2 seconds through the 30-second scoring horizon, and sets cannon strength to the local [BuildArena default](../baseline/BuildArena/blocks/configs/water_cannon.yaml) of 4. The colleague’s actual run settings remain unknown.

## Original editor runs

Start with Besiege in the stopped editor, Lua and the editor panel hidden, and the calibrated desktop unlocked. Keep the game in the foreground. Estimated API cost is USD 0.

```powershell
Set-Location 'C:\Users\Sheng Poh\Downloads\functional_correctness_project\research\research'
& .\baseline\BuildArena\.venv\Scripts\python.exe -B .\code\scripts\lift_blueprint.py run --design both
```

Use `--design xbrace` for just the new file or `--design chiral` for just the first. Omitting the option keeps the original chiral default. The [runner](../code/scripts/lift_blueprint.py) checks both selected files before starting. It records each launch before the simulation click. Rerunning the command after capture processes the existing recording. A completed trial prints its summary without starting a new flight. Use `status --design both` to inspect both receipts offline. Each result will be saved as `summary.json` beside its receipt.

## What the measurements mean

Each physical trajectory is recorded at 25 Hz. The native [Lift scorer](../baseline/BuildArena/analyze/sim_lift.py) is applied to all observations and to two four-block projections, selected from the non-starting blocks in XML order. Original construction order and trial seed are unavailable. Each source has one starting block. These files alone cannot certify the two-substructure construction history.

### First file

| View | Block numbers in file order | Interpretation |
|---|---|---|
| 63 | 30, 20, 18, 32 | Previous comparison seed. Only one cannon is visible. At mass 31.75 the maximum reported force ratio is 24.96 / 31.75, so a passing flight will carry a flag. |
| 17 | 35, 28, 21, 25 | Original sample seed. Both visible cannons must be observed burning to clear the force check. |
| All | 1–44 | Diagnostic upper envelope. Captures all eight activation states and the highest individual block. |

### Second file

The same sample numbers select different parts. Seed 63 selects three torches and one wooden block. Seed 17 selects three braces and one torch. Neither includes a cannon. A passing sample will trigger the scorer's propulsion flag even if all eight cannons activate. Check the full trace for cannon activity and retain both flagged results. The full trace is a diagnostic and cannot replace a four-block benchmark result.

### Compare the flights

Compare each peak with the starting block’s height at that instant and the maximum median height of the 27 non-brace parts. A detached brace can set the peak while the machine falls. The diagnostic also reports the first time a non-brace part changes its distance to the starting block by more than 0.5 m relative to the first sample. This can indicate separation, though it cannot verify a joint failure. The different tracking orders and added logging limit historical replication. A single pair of flights can only give preliminary evidence about the brace change.

Offline checks used synthetic motion and a Lua 5.3 mock of the machine interface. Both scripts started firing at tick 200 and logged all 750 samples per stream, giving 39,000 rows for the first file and 45,000 for the second. These checks verify timing and data handling only.
