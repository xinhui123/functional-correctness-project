# Which part of machine search earns the next simulation?

22 December 2026 · Proposed experiments · [26 prepared trials](queue.csv) · [Completed replay](../all1_20261222/README.md) · [Campaign guide](../../FAST_MACHINE_SEARCH.md)

**Start with the search comparison. Save every measured candidate for the teaching experiment.** The immediate question is whether an algorithm can select a better machine within eight physical trials. A second question is whether a student can use prior search outcomes to select a comparable machine in one or two trials on a fresh problem. The tests below keep both options open.

## What we have established

The corrected BuildArena replay scored nine settings. Six passed. Three of the five independently designed fast-search entries passed. All five came from extra candidates injected by the mixed policy. **None of those five exact parameter tuples occurs in the ordinary grid.** I regenerated the five program IDs, checked them against the replay receipts and checked tuple membership in the [generator](../../code/scripts/mechanism_search.py). This tests exact recipes. An alternative encoding could still produce similar geometry.

| Replay | Score | Source | Why the ordinary grid misses it |
|---|---:|---|---|
| Lift L3 `lh3` | 7,347.13 m | Spin variant, −4° | Stacked heater shifts advance in steps of 3. The chosen shift was −5. |
| Lift L2 `lm0` | 3,890.31 m | Size matched | Four pairs at stride 4 require radius ≥7 in this grid. The example used 6. |
| Support L1 `ss0` | 852.17 | Size matched | Warren pattern 2 lies outside the two enumerated patterns. |
| Support L2 `sm0` | 0 | Size matched | Width 6 exceeds the maximum of 5. |
| Support L3 `sh0` | 0 | Size matched | This template explicitly omits the central transverse tie. The grid uses the default tie. |

The [mixed planner](../../code/scripts/machine_campaign.py) adds these templates and edits separately. Its learned estimate is advisory. The original grid leaders were `lh1`, `lm1`, `ss1`, `sm1` and `sh1`. Only `sh1` already has an appropriate scene result, a zero. The previous high flights establish capability under the corrected scene and selected tracking seed. A controlled comparison of policies is still pending.

## Ready now

All 26 selected receipts were prepared at the audit. I checked the saved programs, export hashes, environment assignments and applicable level files offline. No game or paid model call was started. The queue counts planned launches, including repeats, across two separate runners.

| Order | Saved slots | Launches | Purpose |
|---|---|---:|---|
| A1 | `sky1` → `lh2 lm1 lm2 lm3` | 4 | Finish the six flights with earlier ceiling reversals. The other two already ran in `all1`. |
| A2 | Remaining `sky1` → `lh0 lh1 lh3 lm0` | 4 | Include the low-flight controls and repeat the two high performers. This completes both level-specific comparisons of neutral, ranked and opposite-spin candidates. |
| B | `sky17` → all eight | 8 | Replay the same eight designs with a different set of tracked blocks. Measure score sensitivity. |
| C | `r1` → `sm1 ss1` | 2 | Measure the ranked bridges against the already tested hand-selected designs on their own spans. |
| D | `r1` → `m10 m11`, then `cars` → six slots | 8 | BesiegeField Movement L1–4. Test the same two cars on four authored levels. This checks terrain sensitivity, with only two unique car designs. |

The first **18** launches are BuildArena. The eight BesiegeField launches are an independent extension. Skip the four stale `r1` Lift jobs that still target `matrix_flat`. The `r1` slots `sm0` and `ss0` were already measured via `all1`. The 10 m retry contributed one completed score.

**Tracking matters.** Seed 63 was chosen for cannon visibility before flight. At seed 17, seven of eight designs have too few observed cannons to clear the scorer's force check even if every observed cannon fires. Only `lh1` has sufficient coverage. Preserve all raw heights, passes and flags in separate columns. A flagged high flight is informative about observation coverage. It earns no eligible record. Seed 17 changes the measurement and is a poor substitute for repeating the exact same configuration. For future comparisons, predeclare the same unfiltered tracking schedule for all methods independently of the proposal seeds. Keep any coverage-selected diagnostic separate. See the [scoring checks](../../FAST_MACHINE_SEARCH.md#two-scoring-checks-that-change-the-experiment).

### User-run commands

Use the Windows checkout with Besiege stopped, the observer enabled and simulation speed at 100%. Allow the runner to control the desktop. The estimated paid API cost is USD 0. The first two commands below launch four trials each on a fresh queue, since the second skips completed slots.

```powershell
Set-Location 'C:\Users\Sheng Poh\Downloads\functional_correctness_project\research\research'
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$search = '.\code\scripts\machine_campaign.py'

& $py -B $search run outputs/fast/sky1 --suite buildarena --slots lh2 lm1 lm2 lm3 --auto-scenes
& $py -B $search run outputs/fast/sky1 --suite buildarena --auto-scenes
& $py -B $search run outputs/fast/sky17 --suite buildarena --auto-scenes
& $py -B $search run outputs/fast/r1 --suite buildarena --slots sm1 ss1 --auto-scenes
```

Run D separately with the BesiegeField Monitor and local Level Editor ready. Its score is endpoint displacement under the level's own controls. Retain the native win field separately.

```powershell
& $py -B $search run outputs/fast/r1 --suite besiegefield --slots m10 m11
& $py -B $search run outputs/fast/cars --suite besiegefield
```

## Proposed controlled search experiments

These are planning budgets. No new comparison plans have been generated. Start on Lift L3 and Support L3 because the first has a hidden ceiling effect and the second has a clear structural failure. Keep the current BuildArena scorer, 400-part limit, Barren Expanse for Lift and the supplied 20 m level for Support. Use the same Windows build throughout and disclose the [historical version difference](../environment_audit_20261221/README.md).

**Before spending trials**, freeze the generator, proposal lists, tracking schedule, validation rules, metrics and budget. Check that each eligible pool can supply eight distinct legal builds. Separate proposal randomness from telemetry sampling in the planner. Exclude exact known designs from discovery and report any deliberate control replays separately.

| Step | Comparison | Additional physics budget | Decision |
|---|---|---:|---|
| 1. Current search | Uniform versus existing `ranked` on the same original grid | 2 settings × 2 arms × 8 = 32 | Does the current combination of mechanical ranking and diversity help? |
| 2. Generator | Repeat both arms on a broader grid. Change only which designs are available. | 32 | Compare uniform against uniform and ranked against ranked. Does wider coverage explain the gain? |
| 3. Ranking | On the broader pool, replace the priority function and retain the same diversity and duplicate rules. Compare with step 2. | 16 | Can the new score put better machines in the first four trials? |
| 4. Feedback | From the same ordered first four as step 3, use physics to choose four edits around two distinct parents. Compare with continuing the static shortlist. | 16 maximum | Does feedback help once the generator and ranker are fixed? |

The first comparison costs **32 launches**. All four steps together cost **up to 96**, assuming the earlier control arms remain frozen and reusable. Run a fresh matched control if the setup changes. For step 4, a shared, immutable four-trial prefix can reduce the actual launch count by eight while charging both policies four evaluations for that prefix. The current `--refine` follows one incumbent. Two-parent refinement needs implementation.

- **Lift edits.** Make short legal radii and fine signed heater offsets available systematically. Rank with a separate term for rotational balance and heater alignment. Use the complete 30-second height. At 15 seconds L2 still led L3 in the replay. A short cutoff would have favored the lower final peak.
- **Support edits.** Vary direct central attachment and deck-to-ballast drop independently. Include the Warren and wider deck families if valid under 400 parts. Measure whether the loaded three rows connect to the banks. The [101-part bridge](../support_20261221/README.md) scored 545.19 and is a useful separate positive control. Hold time can guide repairs when both official scores are zero.
- **Transfer.** Freeze the winning search settings and test Lift L2 and Support L1/L2 on fresh designs. For Movement, compare on fresh car families using official levels. Prior terrain results remain development data. Lift L1 and Transport need their own generators and metrics. The archived controls in the nine-setting replay provide routing evidence only.

### Scoring and stopping

For each setting, record the highest passing, unflagged score after 1, 2, 4 and 8 launched trials. Record zero and an explicit no-eligible-result indicator when appropriate. Report pass rate, flags, invalid builds, time to first success, export time, game time and total elapsed time. A launch with missing telemetry still consumes budget and is recorded as missing. Stop to diagnose it before resuming. Never count a timeout as a physical failure. Keep metres, load and displacement separate.

The first comparison screens methods. Confirm a promising result on fresh matched candidate pools, with disjoint mechanism families or lineages where possible. Use at least five paired blocks as a starting budget, report paired differences and uncertainty, and label inconclusive results accordingly. Repeating a deterministic ranking with a new telemetry seed measures sensitivity. Each finalist also needs repeated identical-condition trials to estimate physics variability. Stop each arm at its budget. A best observed result does not establish a global optimum.

## Search as a teacher

Collect these records **from the first run**, even if the search comparison is still underway.

1. **Build a clean archive.** Join the actual fast-run receipts, including retries, with their original designs. The [current estimator](../../code/scripts/machine_estimator.py) reads the older observer manifests and a BesiegeField manifest. It does not automatically ingest these new receipts. The old `fit1` archive has 242 Lift observations without scene evidence. Exclude them from Barren height training. Deduplicate copied traces and retain genuine repeats.
2. **Distinguish the labels.** A pre-build ranker learns which designs physically work from scored successes and failures. A search student learns which edits a stronger search would choose from parent, alternative edits, search budget and measured outcomes. Save losing siblings and the comparison against their parent. Winning blueprints alone cannot establish which change helped. Keep post-launch telemetry out of pre-launch inputs.
3. **Test the source of supervision.** Train the same small ranker once on uniformly collected outcomes and once on equally many search-selected outcomes. Evaluate against the frozen mechanical ranking. Separately test a student trained to imitate the teacher's choices. Hold out entire related design families before fitting. Do not train on the final test pool, its descendants or its outcomes.
4. **Decide which result to pursue.** Compare a frozen student at one and two trials with the stronger search at eight, and also compare all methods at equal budgets. Report the offline cost of obtaining labels. If search beats matched controls reliably, pursue search efficiency. If the student retains most of the performance on fresh tasks and lowers total cost over repeated use, pursue teaching. If only the expanded generator helps, the evidence supports a design-space contribution. If results remain uncertain, leave the question open.

This sequence addresses the eight unresolved adaptive rounds across three weeks flagged by the project timeline. Keep further uncontrolled repair variants on hold until the matched comparisons establish a direction. [Stockfish's search implementation](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp), its [evaluation trainer](https://github.com/official-stockfish/nnue-pytorch) and [Fishtest](https://official-stockfish.github.io/fishtest/) illustrate how search, learning and controlled testing can be evaluated separately. Our engine currently enumerates parameterized designs. The colleague's exact implementation remains unknown.
