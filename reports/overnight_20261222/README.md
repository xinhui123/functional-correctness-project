# Besiege machine search · 22–23 December 2026

[Explore 39 settings](review.html) · [Get the machines and controls](machines.zip) · [Find a specific blueprint](machines.csv) · [View the comparisons](search_findings.md) · [Reproduce the analyses](protocol.md)

**The strongest result was repeatable Lift performance.** Two compact machines reached median heights of **14,841.48 m on L2** and **13,779.66 m on L3** over five fresh runs each. All ten passed without a flag. Three Transport vehicles reached the correct destination in nine of nine repeats. The bridge search reached the load cap on all three spans, but only one of 41 bridge repeats both qualified and stayed above the threshold throughout.

**The highest scores came from changing the machines we could build.** At eight attempts, ranking helped on both original L3 pools. Learned selection and iterative feedback were inconsistent. Keep the mechanical baseline, compare changes against it at fixed cost, and treat the compact rockets as guided engineering. The evidence does not establish a global optimum, a benchmark record or recursive self-improvement.

## BuildArena

[Measurements](best.csv) · [Means and flags](study_means.csv) · [Exact inputs by score](blueprints.md) · [Repeat distributions](confirmations.csv)

The search columns pool **501 discovery launches**, including uniform sampling, mechanical and learned ranking, feedback and guided engineering. Of these, 318 passed the analyzer without a flag. Raw means include every scored attempt. The utility mean counts a failed or flagged trial as zero. The peak uses eligible discovery trials only. The Sol column uses archived GPT‑6.1 Sol final instructions reconstructed and rerun locally. There were 43 scored controls and two unbuildable Transport L2 inputs.

| Task and native measure | Eligible / attempts | Raw mean | Utility mean | Eligible peak | Sol eligible peak | Best paper mean |
|---|---:|---:|---:|---:|---:|---:|
| Lift L1 · propulsion | 13 / 14 | 4.57 | 4.53 | 5.22 | 4.70 | 1.8 |
| Lift L2 · height, m | 56 / 76 | 5,596.73 | 5,107.10 | 14,858.55 | 3,431.22 | 890.6 |
| Lift L3 · height, m | 98 / 176 | 4,691.93 | 3,464.38 | 13,783.66 | 10,923.10 | 86.5 |
| Support L1 · load | 12 / 24 | 1,152.08 | 402.08 | 1,500 | 796.35 | 211.4 |
| Support L2 · load | 16 / 24 | 1,087.71 | 587.71 | 1,500 | 581.07 | 44.5 |
| Support L3 · load | 66 / 100 | 557.58 | 512.58 | 1,500 | 493.37 | 7.1 |
| Transport L1 · displacement, m | 20 / 29 | 10.18 | 9.74 | 14.92 | 16.33 | 34.9 |
| Transport L2 · displacement, m | 13 / 25 | 11.84 | 10.63 | 41.58 | — | 6.8 |
| Transport L3 · displacement, m | 24 / 33 | 14.11 | 13.59 | 38.23 | 17.33 | 21.5 |

[BuildArena Table 2](https://arxiv.org/html/2510.16559v1) gives 64-sample averages per model and setting. The last column takes the highest reported model mean separately for each setting. Our raw means exceed those values for all six Lift and Support cases and Transport L2. The pooled local means include repeated development choices under different budgets. The paper evaluated model generations. The two Transport means below the reference are a reason to keep optimizing vehicle control.

### Which machines should I use?

- **Lift** — Use the two [record exports](flight_checks.csv) in the measured_peak folders. L2 uses 10 parts with 1.6975 units of separation between the heater and jet. L3 uses seven parts with 1.855 units. The five L2 repeats ranged from 14,788.43 to 14,850.45 m. L3 ranged from 13,777.41 to 13,784.25 m. The L1 propulsion score was 5.2171 in all three retests. Four blocks were tracked in each height trial. The greatest observed separation on the two finalists and their repeats was 2.122 m. This check cannot certify survival of untracked blocks. L3 had up to 713 m of horizontal drift.
- **Transport** — For reliable stopping use the parents of stop1, stop2 and stop3 in the [machine index](machines.csv). All nine repeats reached the required zone and finished within 2 m. The worst final errors were 0.42, 0.42 and 1.46 m respectively. L3 had to reach the destination and return. None of the three displacement peaks completed its required route. The L1 and L2 leaders drove away from the target. L3 missed the return. In a [separate control](transport.csv), four cars reached the zone at 3.52 s under either drive duration. Continuing to drive raised the peak from about 14 to 98.24 m while producing an endpoint error above 84 m. Those four extra trials are outside the discovery table.
- **Support** — The ballast can reach 1,500 before the 17 s test ends. All 148 discovery attempts either dropped below 4 m at some point or received a flag. On the 20 m span, towers3 qualified in all three repeats with median load 1,482.06. One of these held throughout, with minimum height 4.56 m. The other two fell below 4 m. On the 10 m span, span2 reached 1,500 in all three repeats but fell below 4 m each time. On the 5 m span, towers1 qualified once in three. The upstream analyzer flags cases that remain unusually high. We kept its flags even when the structure appeared stable.

### Colleague comparison

The reported L2 and L3 Lift heights were 4,529.3 and 9,444.3 m, with an earlier L3 at 9,004.7 m. Our repeat medians are approximately 3.28× and 1.46× the first two values. These are different blueprints. Our eligible load peaks also exceed the three reported bridge loads of 1,301.35, 1,129.01 and 639.60. The colleague's screenshots show minimum heights, too. A peak-only comparison would hide the late failures on our side. We do not have the colleague's bridge files, telemetry or equivalent repeated controls.

## BesiegeField

[All 30 settings](field_best.csv) · [54 repeats of 18 designs](field_confirmations.csv) · [Ring evidence](rings.csv) · [Movement trajectories](motion.csv)

There were **573 discovery trials**. Of 19 settings with a win or progress trigger, the game reported at least one win in 13. The GPT‑6.1 Sol archive contains wins in nine. All nine were also reached here. The four additions were Delivery L4 and Catapult L9–11. With the three uncertain ring results set aside, the comparison is **10 settings versus nine**. The remaining 11 levels measure a score without a win condition.

| Outcome | Settings | Independent runs after selection |
|---|---|---|
| Won all three times, no ring warning | Movement L5, Catapult L8, Delivery L1–3, Lift L1 | 18 / 18 |
| Won twice | Jump L1, Lift L5 | 4 / 6 |
| Won during discovery and failed all repeats | Delivery L4 and L8 | 0 / 6 |
| Ring trajectory inconclusive | Catapult L9, L10, L11 | 0 / 3, 0 / 3, 3 / 3 native wins |
| Unsolved | Delivery L9, Fetch L1, Fly L1–2, Gearing L0–1 | No winning design to confirm |

The game reported 25 wins over the 39 confirmation runs on trigger levels. The other 15 confirmations measured displacement or range on score-only levels. The [ring review](protocol.md#additional-ring-check) found no winning trajectory with an observed centered crossing at every required plane under a 5 m diagnostic tolerance. One L11 replay ended after two progress events near the first ring. Other runs ended before reaching the second plane. Early termination limits what we can infer. The game's score stands, and the intended path remains unconfirmed.

- On **Movement L1**, the 32-trial mean was 85.57 m and the peak was 130.1 m. The chosen machine's repeat median was 58.1 m. On L3, a 70.4 m discovery fell to a 25.9 m repeat median.
- On **Catapult L1**, the 99-trial mean fitted range was 34.23 m, the peak 90.34 m and the repeat median 55.57 m. The peak trajectory included a rebound. The colleague's 241.24 m result used a flat sandbox. The supplied level, measurement and trajectory differ.
- [BesiegeField Table 1](https://arxiv.org/html/2510.14980v2) reports its strongest average and maximum of 34.34 and 41.66 for the car, and 9.83 and 21.95 for the catapult. The closest local tasks exceeded these numbers, including on repeat medians. The paper's target tasks, simulator and evaluation pipeline differ from this 30-level Windows suite. The fitted range here cannot establish clean airborne range.
- **Failure cases matter.** Delivery L9 scored up to 77.7 m while missing the bend in all 47 attempts. Jump reached 512.97 m on a failed run. A piston machine that reached 45.58 m triggered a genuine win. The archive includes failed attempts with clear labels for debugging.

## Did search beat GPT‑6.1 Sol?

The answer depends on budget and the measure. The full search produced a higher eligible peak on seven of the eight BuildArena settings where both sides qualified. Transport L1 favored Sol. Only the search qualified on Transport L2. On BesiegeField the search led on 21 of 30 numeric indicators, Sol led on six, and three tied. Some of these records came from unsuccessful trajectories.

For the [trial-count comparison](capped.csv) I used the earliest scored trials per setting up to the smaller of the two counts. BuildArena uses the first scored discovery attempts, including the uniform experiments, and the Sol final replays. Field uses search timestamps and Sol sample number followed by revision number. The CSV records every included receipt or revision.

| Restricted comparison | Search | Sol | Other |
|---|---:|---:|---|
| BuildArena · 43 measurements each, higher eligible peak | 4 settings | 4 settings | Neither qualified on Transport L2 |
| Field · 317 measurements each, settings with a native win | 12 | 8 | Includes three ring cases |
| Field · same cap, excluding the three ring levels | 9 | 8 | 16 remaining trigger settings |
| Field · same cap, better numeric indicator among score-only levels | 10 | 1 | 11 levels |

This retrospective cap equalizes the number of scored measurements within each setting. It leaves differences in proposal cost, previous experiments, invalid builds, repairs, order and external information. For the full Field comparison Sol supplied 410 scored revisions from 150 samples. The first Movement ranker used 80 historical Sol labels and eight local diagnostics. Exact training geometries were excluded. Four other Field candidates matched archive geometry, with zero wins among those matches. These results are development evidence on familiar problems. They cannot establish leakage-free transfer.

## How much came from using the same machine again?

[Every discovery layout](overlap.csv) · [First use only](first_use.csv) · [Earlier skill audit](../task_leakage_20261222/README.md)

The 501 BuildArena launches used 461 distinct layouts. None matched a reconstructed Sol final. One unsuccessful Lift trial matched a prior GPT‑5 layout. After removing reference matches and keeping only the first launch of each layout across settings, 460 trials remained. **All nine eligible peaks were unchanged.** The packaged L1 propulsion design also appeared on L2. A separate [first-use L1 variant](../../outputs/fast/n7/radials/ls2/receipt.json) tied it.

The 573 Field launches used 363 distinct structures. Four attempts matched a scored Sol structure. None won. After dropping these and all later uses of each structure, 359 trials remained. **Seven settings still had a native win** — Movement L5, Delivery L1, L3 and L4, Jump L1 and Lift L1 and L5. Catapult L8–11 and Delivery L2 and L8 won only with structures previously tested on another level. The Movement L1 layout that reached 130.1 m had reached 81.5 m in the earlier arm. Its first-use-only peak across designs was 129.9 m.

The first-use rule depends on launch order. It removes deliberately shared control designs, including some planned before seeing any result. This is a sensitivity check for reuse. A match does not prove copying, and a different layout does not rule out a shared recipe. New task groups are still necessary to measure transfer.

## What changed and what remains

1. **Phase 0.** Routed Lift and Transport to Barren Expanse and loaded the supplied levels for Support and each Field setting. Checked observed scene, controls and telemetry. Fixed the editor bounds mismatch that prevented bridge starts and restored the editor setting after the Support batch. Kept the three unconfirmed starts in the ledger. Checked the difference between visibility probes and fixed tracking for the search.
2. **Phase 1.** Compared uniform sampling and mechanical ranking, expanded the generators and ran two rounds of feedback using the same four opening measurements. The [eight-attempt comparisons](comparisons.md) show a benefit to mechanical ranking. Replaying the same Lift machines changed their scores more than the apparent gain from feedback.
3. **Phase 2.** Added learned ordering, uncertainty-guided edits, new propulsion layouts, bridge bracing, wheel polarity and braking controls. Tested them in the game. The record rockets came from targeted changes to component layout and spacing. See [the evidence by method](search_findings.md).
4. **Phase 3.** Tested whether selected examples teach a small evaluator to rank new designs. The [teacher replay](teacher_screen.csv) and [label comparison](label_replay.csv) were retrospective. Keep the fixed baseline. A new method needs a fresh comparison against the baseline and direct reuse, with episode memory reset. No MCTS comparison at the same design and launch budget, autonomous updater promotion or sealed qualification was completed.

## Evidence and reproduction

All game work ended with the simulation stopped. The project used Windows Besiege **1.90-25333**, the local observer and released level assets. This differs from the historical game builds. No new model generation or external submission was made. See the [environment audit](../environment_audit_20261221/README.md) and [scene and measurement protocol](protocol.md).

The [independent recheck](recheck.csv) reproduced all **1,297 scores** from recorded game data and found no mismatched blueprint hashes. It reconstructed BuildArena traces, checked the scene and activation evidence, matched level assets and reran the scoring functions. It also checked the BesiegeField level, capture profile, score and scene outcome. This verifies the scoring of saved measurements. Only a new game run tests the variability of the physics.

| Accounting | Scored |
|---|---:|
| BuildArena and Field discovery | 501 + 573 |
| BuildArena and Field confirmations | 96 + 54 |
| Local Sol final replays | 43 |
| Phase 0, additional bridge checks and sustained-drive control | 24 + 2 + 4 |
| Total | 1,297 |

The [main ledger](trials.csv) and [Field ledger](field.csv) include the original paths. Three additional start attempts had no usable telemetry. The [nine unused pilots](unused_pilots.csv) were prepared and superseded before launch. These are outside the 1,300 attempts. Review the [group summary](status.md), [launch budgets](budgets.csv), [motion model](mobility.csv) and [original roadmap](../search_plan_20261222/roadmap.md) for details.

The [archive](machines.zip) covers 39 settings with 49 indexed entries including repeats, references to unconfirmed trajectories and labeled unsolved attempts. Use [the index](machines.csv) to choose the right design. Each folder has the exact measured .bsg. BuildArena includes construction files and any external control schedule. Field includes the program. Retain the original filenames. The archive includes its own file checksums. A [separate checksum](machines.sha256) covers the ZIP. Raw traces, screen evidence and the game installation are outside the archive.
