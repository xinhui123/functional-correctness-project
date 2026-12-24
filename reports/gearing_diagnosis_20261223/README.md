# Why Gearing scored zero

**The motors ran. The evidence points to a placement problem on L0 and incomplete transmission or trigger reach on L1.** The Windows launch sequence also differs from the reference plugin. Until a control isolates that difference, the zero wins tell us little about the inherent difficulty of these levels.

## What actually happened

The [corrected pilot](../field_autonomy_20261223/results.md) has 8 L0 and 33 L1 attempts. The [earlier survey](../overnight_20261222/field.csv) adds 2 and 3. The combined sample has 46 distinct traces and 46 different designs. Each reached 400 physics steps of 0.01 s, with the board intact and zero native wins. The pilot includes carried trials only once.

| Measurement across both datasets | L0 | L1 |
|---|---:|---:|
| Native wins | 0/10 | 0/36 |
| Motor revolutions, range | 6.46–6.83 | 2.18–6.94 |
| Median net target angle | 2.0° | 21.3° |
| Largest net target angle | 6.1° | 138.0° |
| Target turned over 1 radian | 0/10 | 5/36 |
| Smallest estimated pole-to-trigger gap in recorded frames | 1.92 m | 0.23 m |

Angles are net rotations relative to the board from 0.12 to 4 s, reported as magnitudes. One radian is a descriptive cutoff. Rotation alone does not earn a win. Both levels auto-start the drive. The [L0 scene](../../baseline/BesiegeField/environments/env_files/cogplate/cogplate_level0.blv) requires block type 41 (the wooden pole) to enter a trigger. The [L1 scene](../../baseline/BesiegeField/environments/env_files/cogplate/cogplate_level1.blv) accepts any entrant. The original native win result is authoritative.

The [strongest L1 machine](../../outputs/fast/fa2/trials/B-5-05-p/msf12a6c9bb8c0/msf12a6c9bb8c0.bsg) turned the target by 2.408 rad while the board displaced 1.287 m horizontally. A partial turn with this much drift does not establish sustained meshing. The gap uses a rotated bounding box around the pole and the trigger bounds at 101 recorded instants per run. It cannot resolve individual tooth contacts, other L1 entrants or events between snapshots.

## What limits the search

[The supplied validator](../../baseline/BesiegeField/AgenticCodes/data_processing.py) and the current construction rules sharply restrict which machines reach the game.

* **L0.** The fixed board has 23 available upright sites. Of the 253 unordered pairs of medium gears, 11 pass validation and 242 fail overlap checks. Using approximate pitch radii of 1 and 2.5 with a ±0.33 spacing tolerance, 43 pairs could form a drive-to-target path. All 43 fail validation. The closest accepted medium gear to the target is 4 units away, beyond the modeled range of 3.17–3.83. These radii are a search estimate. The actual game contact tolerance is unknown. This test exhausts only this two-gear upright construction rule.
* **L1.** For single additions to 47 upright sites, the validator accepts 29 medium and 12 large placements. All 33 pilot designs used only medium additions. Mixed sizes merit testing once the launch sequence has a control. The 94 probes do not exhaust multi-gear layouts.

A ranking model can only select candidates that reach it. More iterations of the same L0 generator cannot bring back the 43 rejected pairs. Preserve the official validation path and test the contact estimate against a known working reference before changing the generator.

## What differs in the setup

1. The staged level files match the checkout byte for byte. The recorded trigger positions agree with the level files. All 46 exported machines matched the supplied compiler's root position, block IDs and local transforms. The observed root starts at (−0.75, 1.022, −0.75). The horizontal offset already appears in the standard export.
2. The downloaded plugin calls `MachineManager.PlaceMachineOnGround` in `LevelLoader.StartSimulate` before toggling physics. The [Windows runner](../../code/scripts/besiegefield_suite.py) imports and starts without this explicit step. The median measured vertical drop was about 0.572 m on both levels. This is a plausible source of contact and drift differences. Its effect on wins is unmeasured.
3. The [reference installation](https://github.com/Godheritage/BesiegeField) specifies Linux Besiege 1.60-22044. The Windows runs used 1.90-25333. The [paper, Appendix C.3, Table 4](https://arxiv.org/html/2510.14980v4) reports 45 successes in 50 Gearing placement attempts for Gemini 2.5 Pro. The table gives no separate baseline for these two levels and uses repeated placements. Direct comparison to this adaptive pilot is unwarranted.

Translating the recorded positions horizontally to an origin-centered board would bring the pole and trigger envelopes into possible contact in 0/10 L0 and 1/36 L1 traces. Also removing board drift and orientation gives 0/10 and 3/36. These are offline geometric sensitivity checks. They predict neither real contacts nor wins. No scene, geometry, goal, validator or score was changed.

## First controlled experiment

On the same Windows version, alternate launches of B-5-05-p with and without the standard ground operation. Keep the scene, machine bytes, four-second window and native win criterion fixed. Record starting pose, drop, board displacement, target rotation and win events. Then repeat with a reference solution that wins under the original runner if one becomes available. A consistently restored win would implicate launch setup. Reduced drift alone would leave transmission and reach open. For L0, check a known working legal connection or calibrate the gear spacing estimate before spending more search budget.

## Reproduce the offline checks

Run from the project directory with saved receipts, captures, the original checkout and the local plugin archive available. These commands only inspect local data and regenerate the diagnostic files.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
& $py -B .\reports\gearing_diagnosis_20261223\audit.py
& $py -B .\reports\gearing_diagnosis_20261223\sockets.py
& .\reports\gearing_diagnosis_20261223\check_runner.ps1
```

[Trace audit](audit.py) · [Per-run data](traces.csv) · [Summaries](audit.json) · [Placement check](sockets.py) · [L0 pairs](sites_0.csv) · [L1 sites](sites_1.csv) · [Placement counts](sites.json) · [Plugin and level check](check_runner.ps1)
