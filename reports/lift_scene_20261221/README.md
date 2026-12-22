# Lift L3 cleared both reported heights in Playground

**December 21 result.** Both 30-second flights exceeded the original reference heights. Each was within 0.22% of the colleague's later strength-4 result. These are the highest positions recorded across all blocks. We have one Playground flight per design.

| Design | Latest editor peak | Playground peak | Original reference | Difference | Later strength-4 reference | Difference |
|---|---:|---:|---:|---:|---:|---:|
| [L5R2 chiral](../../outputs/fast/playground/chiral/summary.json) | 1,491.09 m | **10,416.15 m** | 9,004.70 m | +1,411.45 m (+15.68%) | 10,396.00 m | +20.15 m (+0.194%) |
| [L6R3 X-brace](../../outputs/fast/playground/xbrace/summary.json) | 1,491.20 m | **9,543.14 m** | 9,444.30 m | +98.84 m (+1.05%) | 9,522.70 m | +20.44 m (+0.215%) |

The reference heights come from the colleague's screenshot. Both local maxima occurred at the final sample while the machines were still climbing. At 29.96 s, one sample earlier, the maxima were 10,398.32 and 9,526.09 m. The remaining differences are comparable to one sampling interval. We lack the other runs' logs to identify the cause or infer repeatability.

### What changed

The [L5R2 screen](../../outputs/fast/playground/chiral/physics_evaluation/selected_scene_1cc18ab2c8024d31953928dce54e376e.png) and [L6R3 screen](../../outputs/fast/playground/xbrace/physics_evaluation/selected_scene_f90733bd24574ed0b000e41c169afdaf.png) show a sandbox interface at 100% speed consistent with Barren Expanse. The observer did not record an independent scene name. For each design, the three exports matched byte for byte after normalizing the trial ID. The game-installed files and original observer traces matched both new receipts.

All eight cannons registered as hot at 2 s in all six runs. The configured strength stayed at 4. At 9 s the first editor and Playground maximum heights differed by only 3.08 m on L5R2 and 5.18 m on L6R3. The new median non-brace heights passed 1,500 m at 9.76 and 10.44 s. The earlier sharp reversals disappeared. This supports the editor ceiling as the main source of the earlier shortfall.

### What reached the target

* **L5R2 stayed together.** All 44 parts ended between 10,412.57 and 10,416.15 m. The largest change in distance between any two parts across all 750 samples was 0.084 m.
* **L6R3 lost two parts.** The starting block and a small wooden block first deviated by over 0.5 m in their distances to the ascending group at 11.64 and 11.68 s. They peaked at 2,724.97 and 2,728.66 m and fell to 575.76 and 568.86 m. The other 50 parts ended between 9,539.70 and 9,543.14 m. Their pairwise distances changed by at most 0.05 m. The position logs cannot establish the exact joint that failed.

These checks compare 3D distances from the first frame to every later frame. The ascending group contains the parts above the original reference at 30 s. The median non-brace peak was 10,414.28 m for L5R2 and 9,541.39 m for L6R3. L5R2 used eight fewer blocks and reached 873.01 m higher while retaining all its parts. It is the stronger starting design for a follow-up comparison.

### Sampling and scoring

| Design | Four parts, seed 63 | Four parts, seed 17 | All-block elevation change |
|---|---:|---:|---:|
| L5R2 | 10,415.45 m, flagged | 10,414.60 m, unflagged | 1,580.19 m |
| L6R3 | 9,542.77 m, flagged | 9,541.63 m, flagged | 1,397.56 m |

All four sampled views cleared the Lift height and gain criteria. The propulsion estimate depends on which cannons were visible. L5R2 sampled one and two cannons respectively. L6R3 sampled zero both times. The full traces saw all eight on both machines and were unflagged. Each pair of sampled views comes from one physical flight. There is no unflagged four-block result for L6R3 in this comparison. These results establish height reproduction under our local settings, with protocol differences documented below.

[Six-flight audit](playground.json) · [Time-aligned trajectories](flights.csv) · [Offline verification script](compare_flights.py)

The offline check verified 252,000 telemetry records across six flights, including all 84,000 records from this latest pair. Run `& .\baseline\BuildArena\.venv\Scripts\python.exe -B reports/lift_scene_20261221/compare_flights.py` from the research directory to reproduce the calculations.

## Earlier editor investigation

**The best explanation is a collision with the Level Editor ceiling.** The two original local flights used a custom level derived from the Support map. BuildArena's [simulation instructions](https://github.com/AI4Science-WestlakeU/BuildArena#-simulation-process-with-default-tasks) and [sandbox screenshot](../../baseline/BuildArena/asset/sandbox.png) specify the built-in Barren Expanse for Lift. The screenshot supplied by the colleague does not identify the exact scene they used.

## The recorded flights

| Measurement | L5R2 chiral | L6R3 X-brace |
|---|---:|---:|
| Colleague's original peak, from the screenshot | 9,004.7 m | 9,444.3 m |
| Colleague's later strength-4 run | 10,396.0 m | 9,522.7 m |
| Local maximum of all tracked parts | 1,490.17 m | 1,491.29 m |
| Local maximum of starting block | 1,488.43 m | 1,488.69 m |
| Time of peak and first separation indicator | 9.76 s | 10.40 s |
| Starting block vertical speed just before reversal | +323.25 m/s | +299.75 m/s |
| Starting block vertical speed immediately after peak | −43.25 m/s | −33.00 m/s |
| Starting block at 30 s | 0.45 m | 0.45 m |

The [40 ms samples](impact.csv) show rapid reversal and spreading parts at different times and horizontal locations. The speeds use the interval ending one sample before the peak and the first interval after the peak. The separation indicator is the first change greater than 0.5 m in any non-brace part's distance from the starting block relative to the first sample. Both maximums came from braces. A part's logged position can briefly exceed the contact plane. This is a physical explanation for the intact machine's trajectory, not a numerical limit in the scorer. Six earlier [passing flights](../fast_trials_20261217/trials.csv) in the same environment also peaked between 1,488.80 and 1,489.91 m.

## How the scenes differ

1. The [level loader](../../code/scripts/adaptive_game.py) creates [matrix_flat.blv](../../outputs/fast/chiral/prepared_levels/matrix_flat.blv) by clearing the objects in the Support scene. Both receipts and the last two corresponding game log entries record this custom level. Its environment is `None`. The file contains `DisableBounds=True`, but the editor scene also has its own world colliders.
2. In the installed Besiege 1.90-25333, the editor uses `MasterSceneMultiplayer`. Its active `WorldBoundaryTop` box is 20 m thick. The level file stores an initial center at 1,750 m. On environment setup, `NetworkAddPiece.CalculateWorldBoundaries` invokes `ScaleBoundary`, which moves the horizontal box to the default upper coordinate of 1,500 m for this environment. The lower face is therefore **1,500 − 20 / 2 = 1,490 m**.
3. The built-in `BARREN EXPANSE` scene has an enabled `DeleteWorldBounds` component on the level root. On startup it removes the `WORLD BOUNDARIES` object containing that ceiling. Choosing an editor terrain preset is a different operation.

The [evidence record](evidence.json) includes file checksums, scene metadata and the recorded heights. These observations come from read-only inspection of the installed game and recorded trajectories. There is no direct collision-event log. The Playground results above provide the paired comparison.

## Strength and score definitions

The supplied files match the archived [L5R2](../../outputs/fast/chiral/source.bsg) and [L6R3](../../outputs/fast/xbrace/source.bsg) source files byte for byte. Both omit the strength field and flight Lua. The files imported by the local runner match the prepared exports in `SavedMachines` by SHA-256. They specify the [BuildArena strength of 4](../../baseline/BuildArena/blocks/configs/water_cannon.yaml) on all eight cannons, hold-to-fire on Alpha1 from 2 s and a 30 s observation. The installed UI's normal maximum is 3. The saved value is 4. The old trace records the burning state, not the effective in-memory slider value. All eight were hot from 0.68 s onward.

| Local full trace | First peak, 2 < t ≤ 7 | Second peak, 7 < t ≤ 12 | Difference | Colleague's difference |
|---|---:|---:|---:|---:|
| L5R2 | 701.61 m | 1,490.17 m | 788.56 m | 1,487.6 m |
| L6R3 | 603.81 m | 1,491.29 m | 887.48 m | 1,373.8 m |

The [Lift scorer](../../baseline/BuildArena/analyze/sim_lift.py) uses the [window calculation](../../baseline/BuildArena/analyze/sim_common.py) above for `elevation_change`. The measured 1,490.17 m and 1,491.29 m are actual `max_height` values. They use all blocks for diagnosis. The two native-style four-block projections also peaked around 1,489–1,490 m. The [first](../../outputs/fast/chiral/summary.json) and [second](../../outputs/fast/xbrace/summary.json) summaries preserve the individual samples and flags.

## December 21 retest used the Level Editor again

Both flights finished. Neither reproduced the reported 9 km height. The [L5R2 screen](../../outputs/fast/barren/chiral/physics_evaluation/selected_scene_318f5d539d3149fda96b56193d675d64.png) and [L6R3 screen](../../outputs/fast/barren/xbrace/physics_evaluation/selected_scene_77997bb3ab2a4c7fafa36a16e4804bf2.png) show the **LEVEL EDITOR** panel at 100% speed, 8.0 and 7.2 seconds before launch respectively. These screenshots precede each machine import. The observer's before and after records confirm the correct imported machine IDs. The command kept the scene already open and recorded the requested environment in the receipt. The folder name `barren` cannot establish which scene ran.

| All-block diagnostic | L5R2 | L6R3 |
|---|---:|---:|
| December 17 peak | 1,490.17 m | 1,491.29 m |
| December 21 peak | 1,491.09 m | 1,491.20 m |
| Difference | +0.92 m | −0.09 m |
| Starting block peak | 1,489.40 m | 1,488.57 m |
| Median body peak | 1,489.42 m | 1,489.02 m |
| Peak time and first separation indicator | 9.92 s | 10.44 s |
| Starting block speed before reversal | +312.75 m/s | +298.50 m/s |
| Starting block speed after reversal | −65.75 m/s | −55.75 m/s |
| Elevation change | 811.49 m | 889.86 m |

I checked all 84,000 new telemetry rows. The observer files and local copies match, as do both installed machines and the prepared exports. All eight cannons registered as burning by 2 s in each run. This does not establish the effective in-game strength. The [recomputed measurements](retest.json) and [40 ms intervals](retest_impact.csv) use the same definitions as the earlier runs. The sharp reversal at nearly the same altitude supports a ceiling impact. There is no direct contact log. The effect of switching to the built-in scene is still unknown.

The four-block samples in the [L5R2 summary](../../outputs/fast/barren/chiral/summary.json) peaked at 1,490.22 m (seed 63, flagged) and 1,489.67 m (17, unflagged). The [L6R3 summary](../../outputs/fast/barren/xbrace/summary.json) reports 1,489.90 m and 1,489.52 m (both flagged). These samples include one and two cannons for L5R2 and zero for L6R3. All four samples passed the basic Lift condition. The all-block peak is a diagnostic upper bound on the sampled heights.

## How closely the Lift replays follow BuildArena

**The exported cannon settings match. The completed flights are diagnostic replays.** Neither pair establishes the score of a paper-equivalent run.

| Check | Reference | Local evidence |
|---|---|---|
| Water cannon | The [pinned block template](../../baseline/BuildArena/blocks/configs/water_cannon.yaml) writes strength 4. | Both machines have eight cannons. Each prepared flight file specifies 4 on all eight, including the new playground pair. The installed copies from the four completed trials match the exports. The two bare source files omit strength. |
| Control | The [Lift script](https://github.com/AI4Science-WestlakeU/BuildArena/blob/main/simulation/simulation_lift.py) grounds the machine and holds Alpha1 from 2 s for 30 s. | Same command timing and 30 s observation horizon. All eight registered as burning at 2 s in each trace. Burning is a heat indicator, not a measurement of thrust. |
| Environment | The [setup guide](https://github.com/AI4Science-WestlakeU/BuildArena#-simulation-process-with-default-tasks) shows the rightmost sandbox. The [paper](https://arxiv.org/html/2510.16559v1) reports Windows, Steam Besiege 1.75 build 23370 with native physics settings, Lua scripting and 25 Hz recording. | Both completed pairs used the Level Editor. We ran [Besiege 1.90 build 25333 with a local Lua installation](../../baseline/BuildArena/PATCH.md) on Windows, with a custom observer and 25 Hz logs. The individual physics settings of the colleague's run remain unknown. |
| Input and measurement | The public Lift L3 script rebuilds from machine JSON and randomly tracks four non-starting blocks for these machine sizes. | The replay imports bare BSG geometry, logs all parts, then scores two fixed four-part samples and the full trace. The full trace finds the highest logged part. The original construction history, order and colleague's sample are unknown. |

### What the slider means

Read-only inspection of the installed 1.90 assembly identified in [the scene evidence](evidence.json) shows that `WaterCannonController.Awake` creates a strength control with default 1 and range 0.1 to 3. The deserializer reads the stored value and applies a range check only when clamping is enabled and limits apply. In this build the assignments enabling that check occur in block editor operations such as editing and pasting. The normal slider maximum alone cannot establish that an imported 4 became 3. No recorded signal reads back the live slider.

For strengths above 1, the base force multiplier in `WaterCannonController.GetForce` is `1 + 1.4 × (strength − 1)`. Moving from 3 to 4 changes that term from 3.8 to 5.2, a 36.8% increase at the same steam state. This is a property of the installed build's force calculation. It does not predict a percentage increase in height.

Separately, the [Lift scorer](https://github.com/AI4Science-WestlakeU/BuildArena/blob/main/analyze/sim_lift.py) estimates propulsion from recorded cannon heating. With eight observed hot cannons the all-block estimate is 8 × 13.76 = 110.08. This estimate is computed after the flight and cannot alter the trajectory. Sampling fewer cannons can change the propulsion flag.

The observed reversals near 1,490 m are most consistent with an editor collision. First keep strength 4 and change only the scene. If propulsion remains in question, compare the same design in the same sandbox at strengths 3 and 4, with the same timing and tracking. Compare height and speed at four seconds, before any ceiling impact. Keep strength 3 as a separate diagnostic condition.

## How the completed sandbox comparison was run

Leave the Level Editor entirely. From **Playground**, choose the [glowing cyan cube on the right labeled Barren Expanse](../../baseline/BuildArena/asset/sandbox.png). Leave the simulation stopped at 100% speed and close the Lua panel. The [runner](../../code/scripts/lift_blueprint.py) now stops before import if it recognizes the open English Level Editor panel from these captures. A hidden panel, other UI layouts or other scenes can escape this check. It cannot confirm the sandbox by name. Keep the desktop available. No API calls are required.

```powershell
Set-Location 'C:\Users\Sheng Poh\Downloads\functional_correctness_project\research\research'
& .\baseline\BuildArena\.venv\Scripts\python.exe -B .\code\scripts\lift_blueprint.py run --scene barren --design both --directory outputs/fast/playground
```

The [L5R2](../../outputs/fast/playground/chiral/receipt.json) and [L6R3](../../outputs/fast/playground/xbrace/receipt.json) receipts both show completed trials. Reusing that command returns the saved results. A future independent run requires a separate output directory. Keep editor records separate when ranking Lift candidates.
