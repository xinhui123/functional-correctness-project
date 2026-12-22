# BuildArena and BesiegeField environment audit

**22 December update.** The [three-task replay guide](../../FAST_MACHINE_SEARCH.md#run-all-three-buildarena-tasks-together) covers the observer 1.2.1 update, automatic switching and a single command to launch all nine BuildArena settings. The 1.2.0 observer omitted scene data in the running Windows game. Existing scene and height findings below describe the original audit.

21 December 2026 · Windows laptop · saved evidence only

## What changed the comparison

The original Lift and Transport runners cleared the objects from a copy of `support_hard.blv`. Opening that file kept Besiege in the Level Editor. Its upper collider begins near 1,490 m. The built-in Barren Expanse removes those world boundaries on entry. Clearing the objects and setting `DisableBounds` did not reproduce the sandbox. The [matched pair of supplied blueprints](../lift_scene_20261221/README.md) reached 10,416.15 m and 9,543.14 m in Playground with the same strength-4 exports. These were diagnostic peaks measured across the machines.

For our own best recorded Hard design, `flight/lh3`, block `ID_A_18` changed from +272.25 to −37.25 m/s across adjacent samples at 12.52 s. Its recorded peak was 1,489.91 m. Six of eight search candidates show a sharp reversal near the same altitude. The remaining two reached 269.49 and 198.72 m. Repeating all eight keeps those controls and both spin directions. No new flight result is reported here.

## BuildArena

The [official setup](https://github.com/AI4Science-WestlakeU/BuildArena#-simulation-process-with-default-tasks) shows the rightmost sandbox and reserves the three supplied custom levels for Support. The [paper, simulation setup](https://arxiv.org/html/2510.16559v1) reports Windows Steam 1.75 build 23370 and 25 Hz trajectory sampling. This laptop runs standalone 1.90 build 25333. Matching scene, input, controls and scorer still leaves a build and instrumentation difference.

| Task | Required scene | Logs L1 / L2 / L3 | Highest tracked Y (m) | Largest absolute X or Z (m) | Logs with a sharp reversal near ceiling |
|---|---|---:|---:|---:|---:|
| Lift | Playground → Barren Expanse | 56 / 73 / 322 | 1,782.30 | 3,039.75 | 0 / 10 / 51 |
| Transport | Playground → Barren Expanse | 87 / 91 / 223 | 13.42 | 107.60 | 0 / 0 / 0 |
| Support | Level Editor, corresponding supplied BLV | 54 / 45 / 291 | 18.50 | 8.04 | 0 / 0 / 0 |

The [file inventory](buildarena.csv) has 1,260 CSVs. The table excludes 18 diagnostic projections from the six supplied-blueprint flights. The remaining 1,242 files contain 1,218 distinct machine IDs, with 24 repeated Support IDs. Counts describe files, including retries. Four malformed position rows in older Support logs were skipped. All files had usable coordinates. Prior scene assignments come from the historical runner except where screenshots are available. They cannot prove every old session's live scene.

A screening band of 1,480–1,505 m catches 55 Hard and 10 Medium peaks. In 61 of these logs at least one tracked block went from above +10 m/s to below −10 m/s around a sample in that band, with a drop of at least 40 m/s between consecutive 0.04 s intervals. This is evidence consistent with collision. The test cannot establish contact in every case or reconstruct the unconstrained height. One other Hard log exceeded the band. Treat prior editor Lift peaks as scene-specific. Transport needs a matched retest before cross-scene comparisons even though it stayed far below the ceiling. The [Support analysis](../support_20261221/README.md) documents a successful bridge control and two unsuccessful Hard designs. Their heights give no reason to attribute the failures to the sky boundary.

The shared runners now select the environment from the task and level. They require a stopped, ready local scene and verify the imported machine again at launch. They check the 100 Hz physics clock, 100% speed, relevant physics modifiers, and strength 4 on the exported and loaded water cannons. For Support they compare the installed file to the supplied asset, require a fresh level-load confirmation in the shared loader, and verify the authored platform IDs, prefabs and positions. The two older Support-only drivers verify the level before handing control to upstream. Evidence is saved under each run's `physics_evaluation/scenes`. Unverified Lift labels are excluded from new archive fitting and incumbent selection. Preserve previous receipts and use a fresh plan for stale `matrix_flat` inputs.

Upstream construction, grounding, controls and scorers are unchanged. Lift and Transport use grounding. Support keeps authored height. Lift L1 runs 10 s, Lift L2/L3 and Transport 30 s, Support 17 s. The local Lua logger buffers samples every fourth 100 Hz callback and preserves hundredths of a second. This differs from the original log formatting and wall-clock automation. Record raw peak, pass and propulsion flag separately. For Support compare the ballast at the scoring threshold, including the 4 m minimum and two-second hold.

## BesiegeField

The [release](https://github.com/Godheritage/BesiegeField) targets Linux 1.60 build 22044. These are Windows adaptations. BesiegeField uses its own authored levels, obstacles, targets and trigger volumes. Moving a catapult or car to empty Barren Expanse changes the task.

| Family | Levels | Monitor traces | Numeric scores rechecked | Peak part Y (m) | Largest absolute X or Z (m) |
|---|---:|---:|---:|---:|---:|
| Car | 5 | 107 | 107 | 15.801 | 156.713 |
| Catapult | 11 | 228 | 228 | 61.095 | 638.467 |
| Delivery | 6 | 160 | 160 | 14.466 | 66.000 |
| Fetch | 1 | 18 | 18 | 24.050 | 16.000 |
| Jump | 1 | 57 | 39 | 564.402 | 1,894.358 |
| Lift | 2 | 62 | 44 | 440.454 | 1,977.675 |
| Fly | 2 | 60 | 60 | 9.022 | 14.343 |
| Cogplate | 2 | 60 | 45 | 2.522 | 3.871 |

- All 30 BesiegeField and three Support [installed levels](levels.csv) matched local upstream assets after line-ending normalization. That confirms the current installation. Historical evidence comes from monitor signatures and stored trajectories.
- All [752 monitor outcomes](besiegefield.csv) matched their task signatures and configured horizons, with 0.01 s fixed steps. 692 ran to the horizon and 60 ended on native wins. The set includes smoke tests and repair attempts. Two custom trigger probes are excluded. The separate early Car pilot has one legacy telemetry CSV with peak Y of 1.51 m and maximum lateral coordinate 48.61 m.
- All 701 available task scores matched offline recomputation through the Windows adapter and released feedback functions or native-win rule, including missing-target handling. Of 51 older monitor records without this score field, one Jump smoke lacks the startup marker. Its control events are present. All 701 scored traces have the startup marker. The clock check validates the recorded controls against the translated schedule. It cannot certify Linux timing or cross-build equivalence.
- Catapult L5 and L6 share an object signature. Their manifest task keys distinguish them. Static Fly triggers at 140 and 160 m should not be counted as part heights. The two farthest-moving parts are Jump part 51 and Lift part 17. Both were still moving outward at the horizon, below the nominal inner side wall near 1,990 m. Neither is the scored root or payload. No similar ceiling reversal was observed. A future faster design could still encounter a boundary.
- Compare a fitted boulder range only with the same trajectory metric on the same authored level. Native wins, fitted range, horizontal displacement and closest approach are different measurements. The colleague's flat-ground demonstration is a separate test unless its level and scoring rule match.

## Retest

Save any open work and close the game normally before updating the observer. From the project root, run the installer once. It backs up replaced files.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
& $py -B .\code\scripts\install_buildarena_observer.py
```

Start Besiege with Lua Scripting and BuildArena Observer enabled. Use the calibrated fullscreen layout, stopped physics, 100% speed and no open dialogs. Save any edits before allowing scene changes. Start in Barren Expanse or the stopped local Level Editor. For the first flight and then the seven remaining slots, run the following commands in the same shell.

```powershell
$search = '.\code\scripts\machine_campaign.py'
& $py -B $search run outputs/fast/sky1 --suite buildarena --slots lh3 --auto-scenes
& $py -B $search run outputs/fast/sky1 --suite buildarena --auto-scenes
& $py -B $search status outputs/fast/sky1
```

The second command skips completed slots. All eight [paired exports](replay_checks.json) reproduce their original instrumented files byte for byte after reversing the unique trial ID. Temporary offline rescoring produced identical CSV hashes, peaks, elevation changes, passes and flags. No old scores were copied into new outcomes. Seed 63 was chosen for cannon visibility. This is a paired environment diagnostic. Estimated model cost is USD 0.

The [second plan](../../outputs/fast/sky17/plan.json) uses the same eight design and geometry hashes with the earlier fixed seed 17. For seven designs the four sampled blocks cannot show enough active cannons to avoid the propulsion flag on an otherwise successful flight. This is a separate measurement issue. Report every trial, including flagged outcomes. Keep seed 17 separate from the visibility-conditioned comparison. For search-quality claims compare predeclared seeds across designs.

Automatic switching uses the game's local entry points. It requires a recent stopped observer reply and waits for the destination to report ready three times. Without `--auto-scenes`, select the correct scene manually. For other foreground runners set `$env:BUILDARENA_AUTO_SCENES='1'` in that shell. A wrong or missing scene stops the run. Scene switching between the two modes still needs live validation. BesiegeField keeps its own BLV loader and monitor. The optional `--require-paper-build` flag or `$env:BUILDARENA_REQUIRE_PAPER_BUILD='1'` blocks BuildArena launches on this newer build. A version check alone cannot certify Steam or mod parity.

Regenerate these checks with `code/scripts/audit_evaluation_environments.py` and `code/scripts/check_lift_replay.py`. The former scans all current archives, so counts can grow as new runs finish. See [per-setting results](summary.csv) for the screen on all tracked positions including static target entities.
