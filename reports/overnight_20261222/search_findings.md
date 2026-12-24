# What improved the search?

**Keep the mechanism generator, mixed selection and physics checks. Keep the learned rankers experimental.** The most reliable gain came from changing what could be built. The comparison below separates those changes from the ordering rule. Every measured result came from Besiege.

[Experiment protocol](protocol.md) · [Per-arm scores](comparisons.md) · [Every launch budget](budgets.csv) · [Engineering winners](blueprints.md) · [Review all settings](review.html)

## Phase 0 · Was the measurement reliable?

The [26-launch queue](../search_plan_20261222/queue.csv) produced 24 scores. We charged two unconfirmed Support starts to diagnostics. A separate attempt also failed to start. All three entries stay unscored. Once Free Build matched the locked level property, both initial bridge designs were tested in fresh folders. The editor setting was restored before BesiegeField.

- In Barren Expanse, six of eight flights passed with tracker seed 63. Repeating the designs with tracker 17 produced six passes but flagged every one of them. The best L3 measurements were 7,357.01 and 7,333.45 m. A change in observed activation can disqualify a working rocket. Seed 63 was chosen for diagnostic visibility. The subsequent comparisons used one fixed seed, 20261222.
- The eight initial Movement trials revealed early overturning. Movement L1–4 lack a native completion trigger. We kept all eight displacement observations and checked direction and survival from the motion records.
- Lift and Transport used Barren Expanse. Support and BesiegeField used the supplied individual levels. Each measured trial records the environment and blueprint. The Windows build was 1.90-25333. Historical releases, platform and instrumentation differ. Any cross-paper comparison is descriptive.

## Phase 1 · What did eight launches buy?

Each row compares the best passing, unflagged result within eight charged attempts. The two L3 tasks have different units. A dash means no eligible design. The first four launches in a feedback comparison are shared. Across both tasks this cost 88 new starts, equivalent to 96 per-arm observations when counting those common prefixes twice.

| Decision | Lift L3, m | Support L3, load |
|---|---:|---:|
| Original pool, uniform | – | 469.45 |
| Original pool, mechanical | 8,682.40 | 1,474.09 |
| Expanded pool, uniform | – | 792.37 |
| Expanded pool, original mechanical | 4,210.87 | 1,500.00 |
| Expanded pool, revised mechanical | 4,621.69 | 951.83 |
| Same four revised choices, then two rounds of feedback | 5,056.65 | 951.83 |

The original Lift ordering selected the **same eight geometries** before and after expanding the grid. Their mean absolute score change was 1,507.91 m. This variation is substantially larger than the 434.96 m apparent improvement from feedback. The small comparison does not establish an adaptive advantage. On Support, the revised heuristic discarded a stronger design. Its prediction of load paths needs more data.

A search step here can evaluate a complete machine or an edit to a complete parent. The number of cheaply ranked proposals is different from tree depth. The old two-launch MCTS experiments used a different design space. We have no direct matched comparison against MCTS.

## Phase 2 · Learning and mechanism changes

| Matched comparison | Mechanical best | With learned correction |
|---|---:|---:|
| Lift L3 original | 4,672.31 | 4,788.16 |
| Lift L3 expanded | 4,848.66 | 5,109.46 |
| Support L3 original | 931.90 | 852.17 |
| Support L3 expanded | 947.85 | 1,079.41 |

Each fit used earlier development observations and excluded measured geometry from subsequent candidates. The learned Lift selector had fewer eligible trials on both grids. The paired Gaussian-process flight experiment improved L2 from 7,904.14 to 9,553.71 m. Both L3 policies retained the same 9,033.07 m opening result. More compact engines with revised heater separation subsequently outperformed both. Those designs came from guided engineering.

### Movement

The first comparison included 80 historical Sol observations and eight local diagnostics as training labels. Exact training geometries were excluded. The second model used 64 local observations from the first comparison, with the earlier training and archive geometries blocked. The second pool includes new suspension and wheel arrangements. Compare the two columns inside each round. The pool and the model changed between rounds.

| Road | First mechanical / learned peaks | Expanded mechanical / learned peaks | Expanded mechanical / learned means |
|---|---:|---:|---:|
| L1 | 129.9 / 130.1 | 99.6 / 123.8 | 67.23 / 93.63 |
| L2 | 51.5 / 71.1 | 76.1 / 58.3 | 31.90 / 38.89 |
| L3 | 28.4 / 25.4 | 70.4 / 29.3 | 29.29 / 24.00 |
| L4 | 63.3 / 93.8 | 67.0 / 92.6 | 34.20 / 52.10 |

The L3 winner traveled 70.16 m forward and retained all 40 parts. Its [three-repeat median](field_confirmations.csv) was only 25.9 m. Report both discovery and repeat performance. The model ranked poorly on L3 in both expanded arms. See [predictions versus outcomes](mobility.csv).

## Phase 3 · Can search teach a smaller evaluator?

The [teacher replay](teacher_screen.csv) trained identical ridge models on eight random or eight ranked observations per original comparison. Utility was zero for failed or flagged attempts. Each student chose two designs from the same already-measured later pool. We averaged duplicate geometries before selection and integrated equal predictions over all possible tied choices.

| Expected best of two | Random-label student | Ranked-label student | Mechanical selection |
|---|---:|---:|---:|
| Lift original | 2,501.9 | 0.0 | 0.0 |
| Lift expanded | 2,629.3 | 473.4 | 0.0 |
| Support original | 854.2 | 854.2 | 862.1 |
| Support expanded | 238.2 | 874.1 | 874.1 |

Neither random Lift training set contained an eligible outcome, so its predictions were constant. Those numbers are the expected results of random selection. The ranked student tied or trailed mechanical selection on the bridge pools. The student comparison is retrospective and the candidate pools were preselected. None of these tasks is a sealed test.

## Research decision

Keep the hardware and scene verification, explicit inventories, separate control validation and trajectory feedback. Include a fixed exploration share when testing a new ranking rule. Reserve new geometry, task families and matching budgets before any policy promotion. The next decisive experiment would compare the fixed solver, the learner and direct reuse on new task groups. Reset the episode memory between problems. The same-task replay evidence is insufficient to promote an evolving solver or claim recursive improvement. No updater was promoted and no sealed evaluation was consumed.

## What did the frozen models actually predict?

I recovered the forecasts saved **before** each of the 64 n6 launches and checked their input hashes. Both rankers recorded forecasts, though only one used them in selection. I grouped repeated geometries and averaged their utility. On this selected subset, the Spearman rank correlation of the predictor with raw height was +0.394 for Lift. With failed or flagged trials counted as zero it was **−0.191**. Support reached +0.681 under both definitions. See [each forecast](forecast_check.csv).

Of ten pairs of Lift geometries differing in one parameter, nine had tied utility. The one informative change agreed with the predicted direction. The eight Support pairs varied the brace pattern. The model got four directions right and three wrong, with one tie. There are too few informative pairs to infer physical reasoning from this result. A parameter can move several blocks. See [single edits](single_edits.csv).

### Four diagnostic labels changed the ordering

The original Lift fit included four L3 examples from the sky1 visibility check. Those used tracker seed 63. The other observations used 20261222. I reconstructed the original log predictions from the saved training rows and checked them against the stored forecasts before testing alternatives. For both alternatives I used only the 44 common-tracker launches per task from n1–n3. No measured geometry in the comparison was used in fitting. The 30 Lift and 16 Support designs had already been preselected by the original experiments.

| Fit | Lift rank correlation | Lift best of two, m | Support rank correlation | Support best of two |
|---|---:|---:|---:|---:|
| Original predictor | −0.191 | 0.00 | 0.681 | 834.23 |
| Same labels, exclude visibility diagnostics | 0.376 | 5,109.46 | 0.681 | 834.23 |
| Common tracker, eligibility utility | 0.488 | 4,530.48 | 0.528 | 874.10 |
| Uniform expected best of two | — | 2,455.94 | — | 771.57 |

The [label replay](label_replay.csv) ranks the small measured pool by predictor alone. The live n6 policy combined a mechanical prior, a clipped model correction and diversity constraints. Its measured scores differ from this replay. Changing four examples changes both the training distribution and the tracker mix. This comparison cannot isolate a causal tracker effect or prove future gains. Improving average ordering also failed to guarantee the best two choices.

The [updated training loader](../../code/scripts/geometry_learning.py) excludes visibility probes and rejects other tracker mismatches. Their designs stay on the exclusion list. It writes any future preparation to a separate n6_matched folder. The [original source](geometry_learning_n6.py.txt) matches the digest recorded by both original fits. No new game trials are attributed to the correction.
