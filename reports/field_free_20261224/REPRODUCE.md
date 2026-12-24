# Reproduction and evidence

These results describe a Windows Free Build variant. Keep the unmodified levels, benchmark clocks, controls, native event and geometry validator. The installed game is Besiege 1.90-25333. The reference installation in the [local BesiegeField checkout](../../baseline/BesiegeField/README.md) is a different build. A native win here establishes feasibility in this configuration. No claim about leaderboard placement or success probability follows from a first win.

## Offline verification of this run

Run in the project directory containing `code`, `reports`, `baseline` and `outputs`. Leave original raw captures and the frozen source files in place. The paths in the live receipts refer to this installation. The scripts fail on altered sources, scene definitions, controls or trace evidence.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$env:PYTHONPATH = (Resolve-Path .\code\scripts).Path
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
& $py -B -m unittest discover -s .\code\tests -p 'test_field_*.py'
& $py -B -m unittest discover -s .\code\tests -p 'test_matrix_physics.py'
& $py -B -m unittest discover -s .\code\tests -p 'test_benchmark_scenes.py'
& $py -B -u .\code\scripts\field_surface_report.py --deep
& $py -B -u .\code\scripts\field_surface_winners.py
& $py -B -u .\code\scripts\field_surface_replay.py
```

The deep audit recomputes the native label and raw objective from game captures. It rechecks blueprint and trace digests, scene hashes, control schedules, toolbar state in the start screenshot and placement measurements. The policy replay reconstructs the order of each decision from previously observed outcomes and checks it against the immutable SQLite entries. Offline replay verifies algorithm behavior. It does not imply that physics trajectories are deterministic across launches.

## How the campaign was executed

1. Build the reference machine fingerprints and probe plans with `field_ground.py offline` and `field_probes.py offline`. The older `g0` attempt predates the Free Build requirement. It remains separate and stopped. Its scores are excluded. Keep its source, the read-only `fa2` receipts, the pilot control bindings, the reference icon and the captured Free Build calibration available. The script uses only previously unsuccessful references for calibration.
2. Run `run_field_free.py offline` then `run_field_free.py pairs` for the balanced controls. The original combined invocation reached a planned handoff before the first mechanism study launch. The handoff marker is preserved at `outputs/fast/free1/handoff.txt`. The revised launch path uses the unchanged machine import on the elevated Fetch platform. The under-deck placements never supply learning labels.
3. Generate the immutable new candidate bank and run the synthetic curriculum with `run_field_free_search.py offline`. For physical work use the surface-aware driver below. The lower-level modules are retained for replay. The placement-aware path runs the offset diagnostic, the isolated overlap probes, the accepted mechanism comparison and then A–E with retirement.
4. Prepare the optional coordinate checks with `field_origin_probe.py offline` and `field_autofit_probe.py offline` after the required unshifted references exist. Generate the independent refinement bank with `run_field_goal_refine.py offline`. After wave D, use `field_crane_clearance.py offline` and `field_crane_stiffness.py offline` to check the conditional crane follow-up. Each new search bank excludes earlier fingerprints. No external model is called.
5. The continuation commands below act on prepared, sealed directories. Completed measurements are reused and solved levels are skipped. Do not erase a ledger to force another launch. A fresh replication needs separately versioned output roots and a new calibration. Leave the Level Editor stopped in the foreground at 1920 × 1080 and 100% speed. A user-created `outputs/fast/STOP` prevents another start.

```powershell
& $py -B -u .\code\scripts\run_field_study_continuation.py study
& $py -B -u .\code\scripts\run_field_study_continuation.py follow
& $py -B -u .\code\scripts\field_crane_stiffness.py run
```

## Evidence map

| Folder under `outputs/fast` | Role | Learning and scoring |
|---|---|---|
| `free0` | Ground tool on and off on unchanged programs | Calibration only |
| `free1/elevated` | One crane placed directly on the platform | Excluded coordinate experiment |
| `free1/excluded` | Gear contact layouts rejected by the original overlap check | Excluded, including any wins |
| `free1/controls` | Legal gear, crane, flight and steering variations | Eligible native events, separate from learning |
| `free2` | Fixed A–E study | Development on A–D. E1, E2 and audit are held out |
| `free3/excluded` | Root-centered L0 sensitivity | Excluded coordinate experiment |
| `free3/upstream` | Four potential automatic-centering comparisons | Only for an unresolved L1 |
| `free4` | Separate refinement | Fits per setting on A–D and earlier refinement trials only |
| `free5` and `free5/rigid` | Up to 16 crane siblings from a narrowly missed development case | Independent of A–E and skipped if Fetch has won |

A trial directory contains `receipt.json`, `placement.json`, `free_build.json`, the prepared machine, and, for adaptive launches, `feedback.json`. Match the token to `captures/<token>` and to the row in [measurements.csv](measurements.csv). Each receipt records the local machine and scene state. The [verified directory](verified/index.json) contains evidence links and byte-for-byte copies of the validated winners with their original names. The in-game Lua input sequence requires the matching mod and local control bindings.

## Interpretation

A, B, C and D progressively introduce a design prior, estimated outcome, predicted edit gain conditional on the measured parent and an uncertainty-aware edit policy. The first part of the study is sequential and uses different templates in each wave. Its raw wave maxima cannot estimate a causal advantage for one policy. E1 and E2 use the same fixed alternatives within each comparison. An updater needs a positive native-win advantage even under pessimistic treatment of missing choices. A higher shaping score alone never promotes it. Levels that already won are retired, so later waves have a harder selection of tasks. The final comparisons measure transfer within the remaining familiar levels only.

The [original Gearing audit](../gearing_diagnosis_20261223/README.md) documents the runner comparison. The [current method](../../method.md) gives the feedback formulas, data exclusions and promotion rule.
