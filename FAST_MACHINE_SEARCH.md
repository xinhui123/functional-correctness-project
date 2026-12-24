# Fast machine search and independent reproduction

**Updated 22 December 2026.** The [nine-setting replay](reports/all1_20261222/README.md) is complete. The [pending experiments](reports/search_plan_20261222/README.md) separate the four remaining ceiling-affected flights, controls, tracking tests, bridge trials and BesiegeField runs from the proposed ranking comparisons. The [two-benchmark audit](reports/environment_audit_20261221/README.md) covers installation, data checks and build differences.

## Run all three BuildArena tasks together

Save any work before starting. Use the calibrated fullscreen layout with Lua Scripting and BuildArena Observer enabled. Leave speed at 100%, physics modifiers off and Lua hidden. From the repository directory the command below runs all nine prepared inputs. Keep the desktop available during the run. Estimated API cost is USD 0.

```powershell
& .\baseline\BuildArena\.venv\Scripts\python.exe -B .\code\scripts\buildarena_suite.py run outputs/fast/all1 --start
```

With `--start`, the runner reuses a stopped Besiege session if its observer returns the required scene data. If an old observer is loaded, save and exit the game completely when prompted. The runner waits up to five minutes, backs up and updates the mod after exit, and opens the game automatically. Returning to the main menu leaves the old observer loaded. If Besiege is already closed, setup starts immediately.

| Order | Task | Required scene | Trials |
|---|---|---|---|
| 1 | Lift | Playground → Barren Expanse | L1, L2, L3 |
| 2 | Transport | Stay in Barren Expanse | L1, L2, L3 |
| 3 | Support | Switch to local Level Editor and load the corresponding `.blv` for each gap | 5, 10, 20 |

The [input list](code/configs/buildarena_replay.json) includes fast-search Lift `lm0` and `lh3`, plus Support `ss0`, `sm0` and `sh0`. Lift L1 and all three Transport designs come from previous search trials. This is a routing and replay batch, with one saved input per setting. It does not generate new designs or estimate success rates. The nine trials total 211 simulated seconds. Loading, rendering and scoring add wall time.

- For an optional stopped round trip, use `check-scenes --start` in place of `run outputs/fast/all1 --start`. It checks Barren → editor → Barren and writes `outputs/last_scene_check.json` without arming the observer or starting physics. Leave the game open and omit `--start` on the subsequent run.
- With observer 1.2.1 already installed and Besiege open at its main menu or in either stopped local scene, omit `--start`. Save any edits first. A stale observer, running simulation, unsaved level, wrong scene, altered export, wrong cannon strengths or inconsistent Support entities halts the measurement. The runner waits for three matching responses after a transition. It never substitutes an empty editor level for Playground.
- Run the same command again to resume. Completed slots are skipped. A charged launch without a complete trace stops for inspection. Create `outputs/fast/all1/STOP` to request a stop. Use `status outputs/fast/all1` to check receipts offline. Evidence goes in `physics_evaluation/scenes` and the summary in `status.json`.
- To prepare another batch, use `plan outputs/fast/all2 --inputs my_inputs.json` and then `run outputs/fast/all2`. Copy the list format above. Provide native search receipts relative to the repository, with at least one per task. Repeated entries make independent trials. The planner preserves exported controls, tracking seeds and block IDs, gives each trial a new telemetry ID, and checks the original file hash after reversing that change.
- The local game is 1.90-25333. This matches the intended scene routing but the historical build differs. Add `--require-paper-build` to block launches unless the game reports 1.75-23370. The [archived trace check](reports/environment_audit_20261221/suite_recovery.json) compares scoring only. It uses two previously scored controls in place of the unmeasured Support L1 and L2 designs.
- For other batch drivers, `test_buildarena_matrix.ps1 -Stage Run -Environment all`, mixed fast-search runs, and fresh GPT and MCTS matrices now request scene changes automatically. The GPT matrix still makes paid model calls. Earlier editor-only receipts cannot be relabeled as Barren results.

**BesiegeField uses a separate protocol.** All 30 catalogued tasks across eight families have their own [authored levels](reports/environment_audit_20261221/levels.csv). The Windows runner uses the local Level Editor and checks the scene against the level data. This includes BesiegeField Lift and Catapult. Empty Barren Expanse would omit objects, obstacles or triggers. Treat flat-ground catapult demonstrations separately.

### Recover a missing trace

The receipt records a physical slot before sending Start. A timeout can therefore leave a `launched` receipt even if the game missed the click. The runner now holds Start for 200 ms, checks the observer for a running simulation, and records the result in `simulation_start.json`. It never sends a second Start click to infer the game state. The official simulation duration, Lua sampling and scoring are unchanged.

If a complete raw trace exists, resume normally to score it. If the stopped game has no trace after a timeout, the following offline command prepares a new attempt. Use it only once for the specific missing slot.

```powershell
& .\baseline\BuildArena\.venv\Scripts\python.exe -B .\code\scripts\buildarena_suite.py retry outputs/fast/all1 008
```

**Slot 008 in the saved all1 batch has already completed its retry.** The command above documents recovery for a missing trace. The scored attempt in `retries/008_2` used a new ID and the original tracking seed. The first receipt stays in `008/receipt.json` and counts as a prior unscored launch. Preparation refuses a scored or unlaunched slot.

## What to measure first

The five records are all [BuildArena tasks](https://github.com/AI4Science-WestlakeU/BuildArena/blob/main/levels.yaml). The filename fragments suggest hypotheses about the mechanism. Only the level, target and reported part count constrain the comparison. The separate Support R3 progress values in the screenshot are not additional champions.

| Setting | Reported result | Parts | Local candidate and comparison |
|---|---:|---:|---|
| Lift L3 | 9,004.7 m | 44 | `flight/lh0` has eight cannons on a lower rail, eight facing heaters above it, and two braces between subassemblies. `lh1` is the seven-part grid leader. |
| Lift L2 | 4,529.3 m | 57 | `flight/lm0` has an integral upper rail and 14 braces. `lm1` is the 35-part grid leader. |
| Support L3 | 639.6 over a 20-unit gap | 375 | `r1/sh0` has eight-high towers and nine pairs of stays per reinforced row. `sh1` uses fan stays and 398 parts. |
| Support L2 | 849.8 over a 10-unit gap | 370 | `r1/sm0` uses six-high towers and five pairs of stays per reinforced row. `sm1` has 372 parts. |
| Support L1 | 979.5 over a 5-unit gap | 350 | `r1/ss0` has two-high side trusses with alternating diagonals. `ss1` has 228 parts. |

Each Lift level also has two handed variants in `flight`. Slots ending in 2 and 3 tilt the cannons by +4° and −4° and shift the heaters with them. The signs define a comparison of opposite spin directions. Neutral and tilted machines have identical part counts. The exported jet axes give opposite moments around the vertical axis with negligible lateral force under equal thrust. Actual spin and stability require measurements. These are independent interpretations of “chiral” in the filenames.

The BesiegeField demonstration covers Movement L1–4 with two automatically powered cars per level. These trials measure the starting block’s endpoint displacement under the level’s controls. Native win is recorded separately. The four grids currently share the same ordering, so they propose the same two structures on each terrain. Other families such as cargo delivery, targeted throwing and mechanisms with discrete win conditions need their own features and scoring adapters.

## Run the prepared comparisons

Update the observer once with Besiege closed using the [installation steps](reports/environment_audit_20261221/README.md#retest). Use the calibrated fullscreen layout, stopped physics, 100% speed, no dialogs and Lua hidden. Save work before enabling automatic scene changes. Lift and Transport require Playground → Barren Expanse. Support and BesiegeField use their own levels in the local Level Editor. Enable the BesiegeField Monitor for those tasks. Estimated API cost is USD 0.

```powershell
Set-Location 'C:\Users\Sheng Poh\Downloads\functional_correctness_project\research\research'
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$search = '.\code\scripts\machine_campaign.py'

# Finish the four remaining ceiling-affected flights, then the controls and repeats.
& $py -B $search run outputs/fast/sky1 --suite buildarena --slots lh2 lm1 lm2 lm3 --auto-scenes
& $py -B $search run outputs/fast/sky1 --suite buildarena --auto-scenes

# Separate fixed seed without a visibility requirement. Keep all outcomes and flags.
& $py -B $search run outputs/fast/sky17 --suite buildarena --auto-scenes

# Two ranked bridges remain. The all1 replay already measured sm0 and ss0.
& $py -B $search run outputs/fast/r1 --suite buildarena --slots sm1 ss1 --auto-scenes

# BesiegeField Movement L1, then L2 through L4.
& $py -B $search run outputs/fast/r1 --suite besiegefield
& $py -B $search run outputs/fast/cars --suite besiegefield
```

Each slot costs one physical test. Use `--slots` to run subsets. A file named `STOP` inside a plan directory requests a stop. Rerunning a command skips completed slots. A charged BuildArena launch only resumes from its existing trace. An interrupted BesiegeField slot stays pending for inspection. The runner refuses to reissue it automatically. Add `--require-paper-build` to a BuildArena run to enforce the historical version. The current Windows 1.90 build will be rejected in that mode.

Use the following offline command after any batch. Change the directory to inspect a different plan.

```powershell
& $py -B $search status outputs/fast/sky1
```

Each directory contains `plan.json` with relative export paths in `raw`, and `status.json` with current measurements. Each slot has a `receipt.json` with the original build, prepared file hash, analysis and capture location. For example, [the L3 bridge](outputs/fast/r1/machines/support_hard_mcts_native_0_sim/machine/mc3e2f3cd308eb48/mc3e2f3cd308eb48.bsg) is the bare blueprint. The runner loads a separate, instrumented machine with the benchmark ballast or controls. Loading the raw file alone will not reproduce the measurement.

## Two scoring checks that change the experiment

### Lift

The [local sampler](baseline/BuildArena/simulation/simulation_lift.py) selects four non-starting blocks for these designs. The [logger](baseline/BuildArena/spatial/build.py) emits a burning state only for tracked water cannons. The [scorer](baseline/BuildArena/analyze/sim_lift.py) counts every other cannon as inactive. Lift L2/L3 must exceed 30 m and gain more than 5 m between the scoring windows. A passing design with reported effective thrust below 1 is flagged.

With $N$ cannons, $b$ tracked cannons and native mass $M$, even if every visible cannon burns, the largest effective thrust **the scorer can report** is $(1.6N+12.16b)/M$. This is a bound on the logged quantity, not on acceleration. For the 44-part design with one visible cannon it is $24.96/28.7=0.87$. A successful flight would still be flagged.

| Machine | Native mass | Minimum burning cannons for unflagged pass | Visible at original seed 17 | Visible at diagnostic seed 63 |
|---|---:|---:|---:|---:|
| Lift L3, 44 parts | 28.70 | 2 | 1 | 2 |
| Lift L3, 7 parts | 6.00 | 1 | 1 | 1 |
| Lift L2, 57 parts | 35.05 | 2 | 1 | 2 |
| Lift L2, 35 parts | 25.65 | 2 | 1 | 3 |

Seed 63 is the first nonnegative common tracking seed with enough visible cannons across those four block lists. It was chosen solely from IDs and masses before observing any flights. The `flight` results therefore describe a **coverage-conditioned diagnostic**. The original seed 17 sample remains separate. Tracking changes which positions and activations are observed. Retain flagged outcomes with the raw peak and exclude them from record claims. For an unbiased comparison, predeclare additional independent seeds, use the same list on all contenders and report every seed, including failures. The four base designs are unchanged between seeds, and both plans use the original scorer and tracking logic.

### Support

The [ballast ramp](baseline/BuildArena/spatial/build.py) samples at 25 Hz with $m(t)=5+1495\,\mathrm{clip}((t-0.5)/15,0.005,1)$. The [native score](baseline/BuildArena/analyze/sim_support.py) is the load at the height threshold, with zero on failure. All 78 positive, unflagged, deduplicated archived measurements fit the sampled ramp to within 0.011. None of the three reported values rounds from a single sample on this grid to one decimal place. A different logger, an aggregate or a different setup could explain the discrepancy. We cannot tell which from the image.

| Setting | Reported | Nearest local value | First local value meeting or exceeding target |
|---|---:|---:|---:|
| Support L3 | 639.6 | 640.87 | 640.87 |
| Support L2 | 849.8 | 848.18 | 852.17 |
| Support L1 | 979.5 | 979.74 | 979.74 |

Use the rightmost column for a local record attempt. In particular, 848.18 on L2 falls short. Keep the original unrounded scores for comparison. Check the replay for a free deck resting on the bearings and cargo supported by the bridge. Exclude flagged or invalid outcomes.

## What carries over from Stockfish

Stockfish combines [move ordering](https://github.com/official-stockfish/Stockfish/blob/master/src/movepick.cpp), [reused search results](https://github.com/official-stockfish/Stockfish/blob/master/src/tt.h) and [cheap position evaluation](https://stockfishchess.org/blog/2020/introducing-nnue-evaluation/). The transferable question is which candidate deserves the next expensive measurement. There is no minimizing opponent here, so a chess alpha–beta cutoff would require a different justification. The current implementation uses array operations, cached substructures and an archive-based regression check. It does not run Stockfish or train an NNUE network.

1. **Encode mechanisms.** One tuple specifies a whole construction with matching left and right sides. A change to the number of stays or cannon pairs generates the corresponding attachments. This avoids spending the search budget rediscovering symmetry through single-block edits.
2. **Screen in memory.** Lift evaluates arrays of heater separation, shift and cant, with a nominal thrust-to-mass priority and a rail penalty. Support caches repeated stay patterns and sums a simple vertical stiffness contribution proportional to $h^2/L^3$, weighted toward the bearings. The priority also accounts for load sharing, overlap and part cost. Movement uses powered-wheel fraction, balance and wheelbase. Heuristic constants are design assumptions. The model omits joint fracture, water heating dynamics, collisions during motion and slip.
3. **Keep diverse structures.** Retain high priorities in different structural groups and remove repeated programs and geometries. Proposals are complete designs. Native construction, collision checks, control generation and instrumentation happen only on finalists. Failed native builds are recorded separately.
4. **Check predictions against prior outcomes.** A small ridge model fits log(1 + score) per setting from geometry, part types, thrust alignment or load paths. For a new machine the learned percentile is advisory only when every feature lies inside the archive range. Outside that range the model abstains. In this batch the physical ordering comes entirely from the mechanical priorities and the explicit comparison designs. There is no inferred metre or load value on a new receipt.
5. **Use real measurements to choose the next neighborhood.** The optional refinement pass reads a measured incumbent from the specified prior plan, favors eligible results, skips attempted programs and proposes paired edits. Launches are limited to the saved shortlist. Historical MCTS rewards, trees and search limits play no role. The existing BuildArena export and telemetry adapter is reused, which explains the legacy directory names.

### Cost of screening

One CPU pass on this workstation examined **2,023,913 parameter tuples in 1.25 seconds** across the five BuildArena settings and Movement L1. The five BuildArena grids account for 2,002,304. The timed interval covers grid generation, priorities and shortlist selection. It excludes imports, native geometry validation, export, file I/O for the trials and physics. An individual large bridge export took roughly 77–133 seconds under concurrent load. This explains why generating full blueprints for every candidate is impractical. The grid count includes unvalidated tuples and cannot be interpreted as the number of legal machines or simulations.

| Grid | Tuples | Seconds |
|---|---:|---:|
| Lift L3 | 914,940 | 0.201 |
| Lift L2 | 770,814 | 0.189 |
| Support L3 | 137,282 | 0.393 |
| Support L2 | 115,038 | 0.288 |
| Support L1 | 64,230 | 0.153 |
| Movement L1 | 21,609 | 0.030 |

### Does the geometry estimator rank unseen designs?

The archive contains 408 BuildArena measurements and 80 BesiegeField Movement measurements after exclusions. We removed 12 flagged BuildArena outcomes and 18 copied captures. Repeated geometries are averaged. All repair descendants and duplicate geometries connected to a given design are assigned to the same fold. The model sees only pre-flight or pre-load features. The table gives the mean **observed** score of the chosen design across five held-out folds. Uniform is the expected result of one equally likely pick in each fold. Largest uses the highest block count and averages ties. Lift labels use raw peak height, including failed flights. These figures do not measure the pass rate or the new search policy.

| Setting | Observations | Groups | Parts in archive | Uniform | Largest | Learned choice | Highest single archived value |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lift L3 | 201 | 61 | 7–20 | 312.9 | 155.6 | 937.8 | 1,782.3 |
| Lift L2 | 41 | 11 | 4–15 | 243.9 | 521.1 | 940.1 | 1,491.2 |
| Support L3 | 135 | 59 | 42–345 | 152.2 | 0.0 | 313.4 | 545.2 |
| Support L2 | 15 | 9 | 38–148 | 185.7 | 295.0 | 300.6 | 553.2 |
| Support L1 | 16 | 8 | 13–70 | 288.0 | 451.1 | 413.8 | 772.4 |

There is a useful ranking signal on these selected historical designs, especially on L3. The largest-design policy wins on Support L1. The very small L1/L2 groups make the comparison uncertain. Entirely new mechanism families can still behave differently. Every size-matched design exceeds its own archive’s part range. All ten original BuildArena candidates have at least one feature outside the observed range. Movement L1–4 have just 1, 1, 1 and 2 connected groups, respectively, so the learned comparison was withheld.

## How to find out whether this helps

The first record attempt compares hand-specified structures with grid leaders. It combines design ideas and ranking. For a controlled comparison, use `ranked` and `uniform` on exactly the same grid, scorer and physical budget. A loop that generates, simulates and repairs machines already appears in [BesiegeField](https://arxiv.org/html/2510.14980v4). The testable contribution here is the improvement per physical trial from structured, low-cost screening. Use the principle of [Fishtest](https://official-stockfish.github.io/fishtest/) by requiring measured gains in matched comparisons before adopting changes.

- Freeze the design bounds and labels. Match candidate counts, task, physical budget and tracking seeds. Record invalid candidates, build time, total wall time, flags and all scores. Repeat with several independently specified seeds. The ranked policy is deterministic, so changing the sampling seed alone does not diversify its choices.
- Compare best eligible score after 1, 2, 4 and 8 measurements and number of trials to a target. Check whether a simple larger or lighter baseline explains the result. Keep the record-inspired candidates outside this ablation.
- For the next model update, keep some uniform candidates in every batch and hold out previously unseen mechanism families. Evaluate the frozen model before incorporating those labels. Report the result of the ordered search and the result of changing the generator independently.

### When to stop

**Record attempt.** The first eligible crossing is a local best. Retest the exact design on a fixed set of independent trials. Report the best, median, spread, pass count and flags. Comparing a best-of-many screenshot to a single trial does not establish repeatability.

**Search budget.** A reasonable initial rule per setting is 24 new physical slots, with 18 for discovery and 6 for three independent repeats of each of two finalists. Declare the trial budget before seeing scores. End discovery earlier if two consecutive batches of five give less than a 1% improvement over a positive eligible incumbent and at least one batch sampled outside the leading family. Otherwise stop at the cap. This is a proposed research rule. The CLI executes the explicit slots requested and does not silently launch more trials.

**Optimality.** The first ranked tuple maximizes the specified mechanical priority over the enumerated grid before validation. A physical optimum would require exhaustive measurements on a finite legal space under fixed deterministic conditions, or a valid bound ruling out every remaining candidate. The Support ramp caps its load metric at 1,500. Reaching that cap legitimately would saturate that single metric, leaving cost and robustness open. There is no comparable bound established here for Lift or Movement. A plateau and an estimator prediction cannot certify global optimality.

## Rebuild offline or start a new comparison

Use short, fresh output paths from the repository directory. These planning commands do not launch the game. The archived observations must be available to refit from scratch. All three saved plans already exist on this workstation.

```powershell
& $py -B code/scripts/machine_estimator.py outputs/fast/fit2
& $py -B $search plan outputs/fast/rep1 --archive outputs/fast/fit2/observations.json
& $py -B $search plan outputs/fast/rep2 --settings lift_hard lift_medium --seed 63 --count 4
& $py -B $search plan outputs/fast/rep3 --settings movement_2 movement_3 movement_4
& $py -B $search plan outputs/fast/a1 --settings support_hard --policy ranked --count 8 --seed 101
& $py -B $search plan outputs/fast/b1 --settings support_hard --policy uniform --count 8 --seed 101
```

After observing at least one unflagged L3 bridge in `r1`, plan a local search around its best result. This command is offline. The resulting plan requires its own explicit `run` invocation.

```powershell
& $py -B $search plan outputs/fast/local1 --settings support_hard --policy ranked --refine outputs/fast/r1 --count 4
```

[Grid and templates](code/scripts/mechanism_search.py) · [Estimator and grouped validation](code/scripts/machine_estimator.py) · [Planner, receipts and launch controls](code/scripts/machine_campaign.py) · [Offline results](reports/machine_campaign_offline.json) · [Tests](code/tests/test_machine_campaign.py)
