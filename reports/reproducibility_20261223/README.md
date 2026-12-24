# Reproducibility of machine search and a prospective RSI study

23 December 2026 • Local evidence from the Windows study • Selected runs only

**Bottom line.** For specific experiments we can regenerate the ordered machine programs and recompute the archived scores using Python without calling Codex. Fresh physical runs can produce different scores. The full sequence of choices that led to the guided designs involved Codex and prior measurements. This audit tests specific outputs of that process. It cannot replay the research decisions or show generalization to unseen tasks.

## What was verified

**Ordered programs.** Two fresh interpreter processes with Python hash seeds 1 and 2026 produced identical output. The uniform proposal seed stayed fixed at 90337. All 88 historical positions matched both the parameters and the design program SHA-256, in order. Positions can contain the same program across arms.

| Scope | Positions matched | What determined the choices |
|---|---:|---|
| BuildArena Lift and Support L3, original and expanded grids, mechanical ranking | 32/32 | Fixed shortlist, part limit and historical exclusion keys |
| Uniform sampling on those four grids | 32/32 | Fixed proposal seed and the same filters |
| Guided Lift series radialm, microh and spacerh | 24/24 | Explicit parameter sequences in [flight_series.py](../../code/scripts/flight_series.py) |

The [checker](verify_programs.py) generates candidates before reading the archived plans. It reads the keys in [exclude.json](../../outputs/fast/n1/exclude.json). Omitting those exclusions retained seven of eight programs per ranked batch, but only **2/32 ranked positions** stayed the same. All 32 uniform positions stayed the same. The exclusions remove known programs. They do not establish that the search was designed without prior task knowledge. The check stops at construction programs. It does not recreate compiler output, interact with the game or train a model. See [hashes and versions](programs.json).

**Archived scores.** [verify_scores.py](verify_scores.py) checked 84 BuildArena and two BesiegeField records. These are a different sample from the 88 positions. All 86 matched the recorded analysis within the [checker tolerances](../../code/scripts/recheck_search.py). The check verified prepared blueprint hashes, reconstructed BuildArena traces, checked the scene and reran the scorers. For the 16 BuildArena confirmations the prepared machines were byte-identical after reversing the ID substitution and used the same tracked parts and tracking seed. The two BesiegeField receipts used the same construction program. See [receipts and trace hashes](scores.json). No new game launches, model calls or changes to the live campaign were made for this audit.

### How repeatable are the physical results?

These are previously recorded launches. The discovery measurement is excluded from the repeat statistics. Eligibility for BuildArena requires a pass without the analyzer flag.

| Selected design | Discovery | Subsequent observations |
|---|---:|---|
| Lift L2 radial, n7/radialm/lm1 | 14,301.78 m | 5/5 eligible, median 14,255.79 m, range 14,164.80–14,393.04 |
| Lift L3 micro, n7/microh/lh4 | 11,764.14 m | 5/5 eligible, median 11,758.74 m, range 11,754.84–11,764.49 |
| Lift L3 spacer, n7/spacerh/lh4 | 12,343.30 m | Discovery score verified. The micro repeats concern a different machine. |
| Support L3 ranked, n2/sr/sh0 | 1,500 | 2/3 eligible, one eligible cap score, no eligible full-duration hold |
| Support L3 tower, n7/girderh/sh5 | 1,500 | 3/3 eligible, scores 1,500, 1,482.06 and 1,470.10. One full-duration hold |
| BesiegeField Movement L3, roadprior trial 2 | 70.4 m | First confirmation 23.4 m. This level scores displacement. |

Support credits the ramp load before the first fall below 4 m. Reaching 1,500 and staying above the threshold to the end are different outcomes. In the tower discovery run the minimum was 1.43 m. The successful full-duration repeat had a minimum of 4.56 m. These measurements describe particular machines under the local setup. They provide no estimate of how frequently an independent search would find them.

### Evidence about ranking

Each cell shows best eligible result and eligible count in one eight-launch arm. A dash represents no eligible result. These are development comparisons, with one uniform proposal seed. The same ranked Lift programs ran on both grids. The large change in peak height illustrates the effect of simulation variability.

| Setting and grid | Mechanical ranking | Uniform |
|---|---:|---:|
| Support L3 original | 1,474.09 (1/8) | 469.45 (3/8) |
| Support L3 expanded | 1,500 (3/8) | 792.37 (1/8) |
| Lift L3 original | 8,682.40 m (2/8) | — (0/8) |
| Lift L3 expanded | 4,210.87 m (2/8) | — (0/8) |

[Study protocol](../overnight_20261222/protocol.md) · [Comparisons](../overnight_20261222/comparisons.md) · [Repeat ledger](../overnight_20261222/confirmations.csv) · [Prior exposure audit](../leakage_review_20261223/README.md)

## Rerun the offline checks

From the project directory containing `baseline`, `outputs`, `code` and `reports`, use the existing Windows environment. The commands write JSON to standard output. A changed program order or disagreement with the archived analysis produces a nonzero exit. Compare the generated order hash with [programs.json](programs.json) and the checked records with [scores.json](scores.json).

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$env:PYTHONHASHSEED = '1'
& $py -B .\reports\reproducibility_20261223\verify_programs.py
$env:PYTHONHASHSEED = '2026'
& $py -B .\reports\reproducibility_20261223\verify_programs.py
& $py -B .\reports\reproducibility_20261223\verify_scores.py
```

This folder is a local audit. It relies on the project code, installed dependencies, exclusion file and archived plans. Rescoring also requires the original captures and game assets. Some receipts use absolute paths. A redistributable package still needs relative path resolution, a frozen dependency manifest, appropriate asset instructions and an independent installation test.

## How to turn this into a paper

**Research question.** With the same legal design space and eight simulator launches, does mechanical ranking improve the best eligible result over uniform sampling? A second question is whether updating choices after four observations improves over continuing a frozen ordering. The evidence here motivates both questions. No hypothesis or threshold chosen today is prospective for yesterday's data.

**Suggested methods text for the existing evidence**

> We developed task-specific machine generators and selection policies with Codex assistance and iterated on familiar benchmark settings. For the matched BuildArena comparisons, Python enumerated a fixed parameter space and selected machines using mechanical ranking or seeded uniform sampling. Both arms shared a historical exclusion list. We report development results by setting and launch budget. We separately measured repeatability of selected designs by rerunning the same instrumented machines. Guided design series are reported separately from comparisons of automated selection policies.

Keep the original benchmark levels and metrics for comparability. Document that the solver receives task and level identifiers, benchmark constraints and coded generators. Prompt-driven results measure a different input and compute regime. Report Sol, the original papers and colleague results as context unless protocols, attempt budgets and summary statistics match. Put guided records and inherited machines in a separate table identifying their source and total development cost. A fixed library is a legitimate component of a method if disclosed. Compare direct retrieval, the library alone, and search over that library to measure the added value of search.

### Proposed prospective comparison without a live assistant

1. Archive source, dependency lock, game version, benchmark assets and scorers, scene and tracking configuration, seeds, candidate pools, exclusion hashes, any fitted checkpoint and training manifest. Publish a command from a clean checkout and test it on a second installation. No decisions from chat, no tuning mid-run, no unlogged history. Freeze how invalid builds, telemetry loss and eligibility are handled.
2. Start with Support L3 and Lift L3. In a separate experiment on each grid, compare uniform sampling, frozen mechanical ranking, and ranking with automatic feedback. For the feedback comparison, use the same first four observations as frozen ranking, then allow two rounds of two choices. Credit eight launches per arm even when sharing a prefix. For a clean test, exclude guided finalists and their descendants by a declared rule for every arm, or give all arms the same library. Keep these treatments separate.
3. As an initial variance pilot on one grid, use five independently started blocks per setting with randomized arm order. This is 240 charged launches, or 200 executions with shared four-launch prefixes. Record all attempted builds and failures. A deterministic ranking may return exactly the same eight programs every time. Separate simulation variability from variation in randomized proposals. Use pilot variance to set the number of blocks for a confirmatory run before inspecting it.
4. Report coverage (any eligible design), best eligible score at 1, 2, 4 and 8, paired differences, uncertainty by independent block, failures, wall time and total acquisition cost. Prespecify the treatment of arms with no eligible result. For Support add full-duration survival. For BesiegeField separate scene wins from continuous feedback. Retest selected machines separately and publish all repeats. Show each setting in its own units. Expand the frozen protocol across the supported official settings and state coverage.
5. To test transfer, lock a new grouped split before tuning. Use development for learning, independent qualification groups for promotion and retention checks, and a sealed final set once. Group related geometries, parent machines and their descendants together. Reset local memory per problem. Distinguish transfer to new geometry within a family from transfer to a new family. These tests can sit alongside the official benchmark table. All 39 official settings already informed development in this project.

## The planned RSI experiment

The [Search proposal](../search_plan_20261222/rsi_for_search.md), [roadmap](../search_plan_20261222/roadmap.md) and [project draft](../../RSI_EXPERIMENT_PLAN_DRAFT.md) distinguish a machine, a policy that chooses machines, and an updater that improves that policy.

- **A–C.** Establish handwritten, learned-then-frozen and within-run adaptive baselines. The proposed early Lift screen compares eight launches under existing ordering with eight reserving two slots for opposite tilts, preserving a neutral control. This tests selection. It does not qualify recursion.
- **D.** Keep the updater fixed while it improves the policy across development problems. Show that the resulting policy helps on fresh problems after resetting local memory. This is the prerequisite and key control.
- **E.** Let the active updater propose bounded changes to its own procedure for choosing evidence, proposing revisions or allocating tests. For example, an updater could require a counterexample from another layout before favoring a mechanism. An external evaluator accepts a child only if it clears a prespecified gain and retention criteria on fresh qualification groups. Otherwise keep the parent. Freeze the interpreter, scoring, data access, budgets and acceptance test.
- **Evidence for recursion.** Require two accepted, executed transitions M0 → M1 → M2. Trace the changed M1 operation when it helps produce M2. Disable the operation and replay as a control. Save parent and child hashes, decisions, probes, rejected proposals and costs. The existing [self-edit fixtures](../../code/tests/test_rsi_learning.py) test software behavior. The closed loop on physical search remains a proposal.
- **Evidence for improvement.** Freeze each updater. Give each identical fresh initial solvers and adaptation evidence. Evaluate the policies they produce on disjoint queries. Compare M1 against M0, M2 against M1 and the entire E lineage against D at equal cumulative cost including rejects and promotion. Repeat across independent lineages. Predeclare the primary metric, margin and analysis. The project draft proposes family-balanced whole-task success. Keep continuous scores separate for settings without a native win condition.

**Optional model-free implementation.** Restrict self-edits to executable rules over a finite set of operations with deterministic tie-breaking and logged random seeds. Keep Codex outside the experiment. This is a proposed implementation choice. The broader research draft also allows frozen model calls with costs recorded. Changing model weights is unnecessary for the planned test.
