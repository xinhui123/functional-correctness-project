# Experiment handoff • 24 December 2026

Read this first when continuing the machine-search work. The repository contains the research state. A fresh Codex chat does not automatically inherit the conversation or the original Windows installation.

## Where to resume

**Only BesiegeField Gearing L0 is open.** The last simulation campaigns and the promotion replay finished. There is no interrupted job to restart. Keep BuildArena, all other solved settings, and continuous-score levels out of future physical runs unless the user changes scope. [MODE.md](MODE.md) records launch preferences. [Remaining settings](reports/field_free_20261224/remaining.json) is the scope at handoff. The older six- and five-setting plans are frozen replay inputs.

The next useful step is an **offline comparison of the reference Gearing L0 placement and collision rules with the Windows exporter**. Use the [supplied level](baseline/BesiegeField/environments/env_files/cogplate/cogplate_level0.blv), [site enumeration](reports/gearing_diagnosis_20261223/sites.json), [diagnosis](reports/gearing_diagnosis_20261223/README.md), [paired results](reports/field_free_20261224/paired_gears.csv) and [placement study](reports/field_free_20261224/README.md). Start by comparing the original board's center, collider extents, cog spacing, and the pole's distance to the trigger before physics. Determine whether the supplied validator and the reference game admit the same contact layouts. Record a new falsifiable hypothesis and use a fresh output directory before testing a new legal variant.

- The L0 event requires a type 41 wooden pole to enter the trigger. No fixed angle qualifies. L1 accepts any entrant and is already retired.
- For the tested upright tabletop representation, 23 sites gave 253 pairs. Overlap validation rejected 242. All 11 accepted pairs failed with grounding on and off. Avoid rerunning those pairs. This does not exhaust every legal construction.
- A translated, overlap-rejected L0 diagnostic triggered an event. It is excluded. Do not loosen validation, move the board, change the level, or train on rejected examples to claim a benchmark win. Keep any placement diagnostics separate.
- Retain updater U0. [The two promotion tests](reports/field_promotion_20261224/README.md) found no benefit over ordinary tuning and disabled recursion. The independent refinement had three wins. No further gate tuning on the same ledgers is justified. A new learning claim needs fresh instances, distinct control decisions, frozen rules, matched budgets and separate development, qualification and audit data.

## Verify a pull without opening Besiege

Run from the Git root containing this file. No credentials, Steam, game or local paths are required for the first check. The original analysis used Windows Python 3.12.10. The commands below use the Python launcher. Use an existing project environment instead if available.

~~~powershell
py -3.12 -B tools/check_experiment_handoff.py
~~~

For decision replay and offline tests, use the existing local environment or create an ignored one. The original BuildArena environment is under baseline/BuildArena/.venv. A fresh project environment can be prepared with the following commands.

~~~powershell
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r baseline/BuildArena/requirements-reproduction.txt
& $py -m pip install numpy==2.5.4
& $py -B tools/check_experiment_handoff.py --replay
& $py -B -m unittest discover -s code/tests -p 'test_field_*.py'
~~~

The replay reads closed ledgers in read-only mode. It checks candidate choices, qualification gates and the separate refinement against recorded evidence. Numerical replay can depend on the Python, NumPy and BLAS build. Investigate mismatches before drawing conclusions. Do not overwrite saved decisions. The [paper tables](reports/paper_tables_20261224/README.md) and [PDF](reports/paper_tables_20261224/output/pdf/benchmark-results.pdf) are already built. To recompute the tables run `python -B reports/paper_tables_20261224/make_tables.py` from the Git root. The optional PDF exporter requires ReportLab.

## Evidence and code map

| Location | Why it matters |
|---|---|
| [Paper results](reports/paper_tables_20261224/results.csv) and [observations](reports/paper_tables_20261224/observations.csv) | 39 settings and 1,905 observations. The 75 receipts underlying the best, failed and route scores are included. Many other receipt and capture paths refer to the original evidence archive. |
| [BuildArena and first survey](reports/overnight_20261222/README.md) and [ranker experiment](reports/rsi_20261223/README.md) | Machine designs, repeatability, controlled comparisons and archived Sol references. Lift L2 and L3 repeat medians were 14,857.43 m and 14,527.62 m. Support hit 1,500 on all spans, with one qualifying full-duration hold in 41 repeats. Use separate Transport route and stopping checks. |
| [Corrected pilot](reports/field_autonomy_20261223/results.md) and [input correction](reports/field_autonomy_20261223/controls.md) | fa2 includes 40 verified observations from fa1 once. Fly L1 won. The initial run had incorrect local key mappings. |
| [Free Build results](reports/field_free_20261224/README.md) and [winning machines](reports/field_free_20261224/verified/) | free2 solved Gearing L1 under stage A. free4 solved Delivery L9, Fetch L1 and Fly L2 with a separate candidate bank. free7 closed missing paired controls. |
| [Search](code/scripts/field_autonomy/), [physical progress](code/scripts/field_proximity.py), [updater](code/scripts/field_autonomy/updater.py), [gate replay](code/scripts/field_promotion_eval.py) | The search uses task-specific generators and learned rankings inspired by Stockfish. No chess engine is required. The retrospective promotion rules do not change production behavior. |
| [Grounding](code/scripts/field_ground.py), [placement](code/scripts/field_placement.py), [probe programs](code/scripts/field_probes.py), [paired controls](code/scripts/field_tabletop_pairs.py) | Inspect the previous geometry and start-state choices here. Use the frozen campaign code for reference. |
| [Method](method.md), [experiment log](LOGS/2026-W52.md), [timeline](TIMELINE.md) | EXP-2026W52-028 through 032 cover the corrected pilot, Gearing diagnosis, Free Build, refinement and promotion tests. |

The paper's local coverage is 9/9 eligible BuildArena settings and 18/19 BesiegeField settings with at least one native event, including four settings first solved under Free Build. Three Catapult ring sequences remain uncertain. The other 11 levels are score-only. This is cumulative coverage on familiar tasks with unequal budgets. Keep it separate from success probability, SOTA, generalization and evidence of recursive improvement.

## Before any new live work

- Follow [MODE.md](MODE.md). The earlier unattended authorization was for the completed campaign. The standing preference is user launch for new live work unless specifically authorized. Offline checks can run independently.
- Use the standalone Windows game, local tools, Lua monitor, local path configuration and controls appropriate to the new machine. See [Windows setup](WINDOWS_MIGRATION.md), [Level Editor guide](BESIEGEFIELD_SUITE.md) and [environment audit](reports/environment_audit_20261221/README.md). The older migration guide describes a full archive. No archive restore is needed for the analyses above.
- The original build was Besiege 1.90-25333 at 100% speed and 0.01 s steps. Keep the window in the foreground for trials. Check the resolution, bindings and observer on the new device. Never copy local secrets into Git. Preserve OS lock policies.
- Enable **Free Build** (bounding box disabled) on every Level Editor experiment, including after loading levels and machines. Record this as a local variant. Keep the original supplied levels and native event rules. Barren Expanse is for BuildArena Lift and Transport. Support and BesiegeField use their supplied Level Editor scenes. Grounding is independent of Free Build. Applying the ground tool on the elevated Fetch platform placed the crane below its deck.
- New captures, raw traces, local paths, API secrets, runtime installations, caches and transient files stay local. Git retains targeted snapshots, compact metrics, selected machines, sealed pools and decision ledgers. Originals include historical absolute paths. Use repository-relative receipt paths for analysis. Deep physics recertification and rerunning historical launchers require the original capture archive and device-specific calibration. No further trial is needed just to open the project.
