# BesiegeField · 30 cycles of harness improvement

**GPT-6.1 Sol finished all 30 main designs without a win.** Each of the three selected levels had also recorded zero wins in the previous five designs. The proposed and current harnesses each won one of 18 additional validation designs. One new repair instruction was adopted, with no subsequent win on the six remaining main designs for its intended task.

The strongest positive finding is that repairs made machines testable. Nineteen initial designs failed construction checks. Every one of those designs eventually reached simulation. There is no observed gain in the main win rate, and the experiment cannot separate the effects of the screenshots, telemetry, skills and harness changes.

## How to read the counts

One cycle starts one **main design**. Each design gets an initial proposal and up to three revised proposals. An **attempt** is one such proposal. Construction errors consume an attempt without running physics. A **win** requires Besiege to record a level win. Validation designs are extra trials used to choose a harness change. They are scored separately.

| Level | Earlier main wins | RSI main wins | Initial proposals simulated | Attempts simulated | Attempts rejected |
|---|---:|---:|---:|---:|---:|
| Gearing L0 | 0/5 | 0/10 | 0/10 | 10/40 | 30/40 |
| Targeted Throwing L11 | 0/5 | 0/10 | 1/10 | 19/40 | 21/40 |
| Delivery L9 | 0/5 | 0/10 | 10/10 | 33/40 | 7/40 |
| **Total** | **0/15** | **0/30** | **11/30** | **62/120** | **58/120** |

All 30 main designs used all three repairs. Fourteen had just one simulation, including every Gearing design. Only 16 had two or more simulated versions to compare. The runner verified the machine imports for all 133 simulations, including validation. Six attempts recorded import errors before eventually being evaluated.

## How the 90 main repairs were used

| What happened just before the repair | Repairs requested | Next version simulated | Next version rejected |
|---|---:|---:|---:|
| Construction failed, no screenshots | 43 | 23 | 20 |
| Simulation failed, 16 screenshots and motion summaries | 47 | 28 | 19 |

Of the 28 consecutive pairs of simulated attempts, the task metric improved in 19, worsened in eight and tied in one. The split was 7 improvements in 9 comparable Throwing repairs and 12 in 19 Delivery repairs. No Gearing repair following a simulated failure passed the next construction check. These counts describe the subset with two consecutive simulations. They exclude 19 attempted repairs that broke construction and have no second physics measurement.

## What the machines did

The values below are calculated from the recorded simulations. For each design, take its first simulated attempt, its last simulated attempt or its most favorable recorded value, then average across designs. All 30 main designs and all 15 historical designs ran at least once. The most favorable value is a retrospective summary. The RSI runner judged success by the game event.

| Diagnostic | First simulated, RSI | Last simulated, RSI | Best per design, RSI | Best per design, earlier run |
|---|---:|---:|---:|---:|
| Gearing · peak target orientation change, degrees | 4.28 | 4.28 | 4.28 | 5.53 |
| Throwing · terminal separation, game units, lower is preferable | 50.40 | 47.09 | 46.21 | 37.26 |
| Delivery · net ball displacement, game units | 3.37 | 16.12 | 18.56 | 17.72 |

### Gearing L0

All 30 rejected main proposals included an overlap between block IDs 14 and 17. Six of ten final proposals repeated their own rejected initial construction tree exactly. Across all 24 simulated Gearing attempts, including validation, there were just **two distinct construction trees** after normalizing the order of JSON keys. The largest main target orientation change was 6.31°. No simulation registered level progress. Orientation change measures deviation from the initial pose and does not count cumulative turns.

### Targeted Throwing L11

Sixteen of 21 rejected main attempts exceeded the allowed size. Four had invalid fields or numbering, and one referenced an invalid attachment. The objective was to pass through two rings in sequence. The released [distance routine](../../../baseline/BesiegeField/AgenticCodes/data_processing.py#L1237) uses the largest terminal separation between a boulder and a tracked trigger. It does not measure closest approach during the trajectory. A win can occur at a nonzero separation. Both validation winners registered two progress events and a level win. No other simulation recorded even a partial progress event.

### Delivery L9

Nine of ten main designs had a repair that moved the ball farther from its start than the initial proposal did. The objective required delivery around a 180° bend. The [displacement routine](../../../baseline/BesiegeField/AgenticCodes/data_processing.py#L1328) measures straight-line distance between the initial and final ball positions in three dimensions. A larger value can accompany motion away from the goal.

I also measured horizontal distance to the center of the level's finish trigger using the recorded X and Z coordinates. This extra diagnostic ignores the curved route and trigger dimensions. The ball started 31.13 units away. Only three of 33 simulated main attempts ended closer. Cycle 28, repair 3 came closest, with 34.6 units of displacement and 10.82 units of horizontal separation remaining. In contrast, cycle 22's initial attempt moved the ball 17.5 units and left it 36.77 units away. The median best displacement per design was 17.35 in RSI and 17.40 historically. The small mean increase is sensitive to the strongest run.

## What the harness changed

The reviewer kept the existing harness in 21 cycles. It proposed six changes to repair instructions, two to initial design instructions and one to the reviewer. Each proposal used two validation designs per side. For the review-only change, the runner tested the harnesses produced by the two reviewers. That change never reached a builder-facing instruction during its trials.

| Validation set | Current wins | Proposed wins | Current attempts simulated | Proposed attempts simulated |
|---|---:|---:|---:|---:|
| Gearing L0 | 0/6 | 0/6 | 6/24 | 8/24 |
| Targeted Throwing L11 | 1/10 | 1/10 | 18/39 | 24/39 |
| Delivery L9 | 0/2 | 0/2 | 8/8 | 7/8 |
| **Total** | **1/18** | **1/18** | **32/71** | **39/71** |

The proposed side reached simulation on 54.9% of attempts, compared with 45.1% for the current side. Both sides got at least one simulation on 17/18 designs. The nine proposals differ, so this aggregate describes how often the proposed changes produced testable attempts. It cannot establish that the final harness improved construction.

| Cycle | Comparison | Current wins | Proposed wins | Adopted |
|---:|---|---:|---:|---|
| 1 | Gearing overlap guidance | 0/2 | 0/2 | No |
| 2 | Reviewer evidence requirements | 0/2 | 0/2 | No |
| 3 | Initial motion check | 0/2 | 0/2 | No |
| 11 | Throwing repair constraints | 1/2 | 0/2 | No |
| 12 | Initial size check | 0/2 | 0/2 | No |
| 13 | Block numbering after edits | 0/2 | 0/2 | No |
| 14 | Change one subsystem and predict the effect | 0/2 | 1/2 | **Yes** |
| 16 | Further revision of the repair instructions | 0/2 | 0/2 | No |
| 21 | Delivery-specific repair guidance | 0/2 | 0/2 | No |

The [promotion rule](../../../code/scripts/besiegefield_rsi.py#L516) compares win totals in the current cycle, breaking ties with initial wins. A change must also affect an instruction used in validation. Cycle 14 qualified through a single win. The retained instruction asked Sol to identify one failure supported by motion data, predict an observable change and revise one subsystem at a time. Its wording was specific to Throwing. Cycles 15–20 recorded 0/6 main wins on that level. The next ten Delivery designs inherited the same harness version.

**The comparisons shared conditions but usually began with different machines.** Each pair shared the task, trial label, frozen skill library and repair limit. The trial label was included in prompt data. No API sampling seed was set. Only one of 18 pairs had identical initial construction trees. In cycle 14, the winning proposed trial's first attempt simulated, while its current-harness counterpart's first attempt was rejected. The win cannot be attributed to repair instructions alone.

## Two verified wins and what entered memory

| Validation design | Attempt 1 | Repair 1 | Repair 2 | Game events |
|---|---|---|---|---|
| 11_p2 · current | Rejected for size | Failed | **Won in 1.54 s** | [Two progress events and win](../captures/bfr_1975f6eba2b8/events.jsonl) |
| 14_c2 · proposed | Failed | Failed | **Won in 1.44 s** | [Two progress events and win](../captures/bfr_29e83c28ea63/events.jsonl) |

The historical Throwing skill was supplied on the winning repair of 11_p2 and on the preceding repair of 14_c2. The final 14_c2 prompt received no newly retrieved skill. The two successes are plausible examples of transfer, with no matched no-skill control to measure the skill's contribution.

| Task | Archived fixes | Skills before | Main attempts supplied a skill | Main designs supplied a skill | Skills after |
|---|---:|---:|---:|---:|---:|
| Gearing | 0 | 0 | 0/40 | 0/10 | 0 |
| Targeted Throwing | 1 | 1 | 7/40 | 5/10 | 1 |
| Delivery | 6 | 3 | 2/40 | 2/10 | 3 |

Seven historical conversions produced four skills. Five of seven Throwing repairs that received a skill reached simulation. Four lowered the separation diagnostic. The Delivery examples came from levels 1, 2 and 8. Sol selected only one of the three available Delivery skills, on two attempts. The skill selector reported no parsing errors.

The [learning step](../../../code/scripts/besiegefield_rsi.py#L411) runs on the main design before harness validation. No main design won, so the library never grew. Both validation conversions remain available as evidence for a separate future training set. Keep them out of any holdout that is subsequently used to evaluate that training.

## Time, cost and evidence

The first session started on 10 December 2026 at 16:07 Singapore time. After interruptions the final session ran for about 4 h 13 min, from the first recorded level load on 15 December at 17:37 to completion at 21:50. The elapsed calendar span includes pauses and is unsuitable as a compute-time estimate.

| Official GPT-6.1 Sol calls | Count | Estimated USD |
|---|---:|---:|
| Historical skill induction | 7 | 0.16 |
| Skill selection | 174 | 1.09 |
| Initial designs and repairs | 262 | 8.04 |
| Reviews and reviewer comparisons | 32 | 0.86 |
| **Total** | **475** | **10.15** |

I matched 475 returned requests to saved response IDs and usage, all 133 simulation records to their completed scene outcomes and win events, and 1,536 input images to their saved hashes. The cost uses saved rates and token receipts. The provider invoice was not checked. The [earlier Sol run](../../bf30/20261202_172036_647e6e/manifest.json) used the same three level contracts, with a different history and learning protocol. It provides context rather than a randomized control.

## Next test

Freeze the original and cycle-14 harnesses. Give each the **same previously unseen failed machines**, including their identical logs, screenshots, task skills and repair budget. Count rescue wins per starting machine and track rejected repairs separately. A second comparison with and without seeded skills would isolate the contribution of memory. For Gearing, first check a known winning reference through the current evaluator and track repeated invalid trees to distinguish poor exploration from evaluation problems.

[Run summary](../summary.json) · [All 66 designs](designs.csv) · [All 262 attempts](attempts.csv) · [30 harness decisions](harness-decisions.csv) · [Delivery paths](delivery-paths.json)
