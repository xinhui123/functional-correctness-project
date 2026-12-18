# BuildArena L3 results at two physics trials per search

The native BuildArena scorer passed **7 of 300 L3 trials (2.33%)**. All seven passes were in Transport. The cargo never came within two game units of the destination on any of the 100 Transport trials, so **0/100 completed the requested round trip**. The evolved rule and the fixed rule each passed once, on the same first-trial design. [Final campaign](../../results.json) · [Verified metrics](metrics.json)

## How often each method succeeded

Each method had 20 trials per task, arranged as ten searches of two trials each. The last two columns count Transport searches that produced at least one native pass by the indicated trial. A negative first trial still used one of the two slots.

| Search method | Support L3 | Lift L3 | Transport L3 | All L3 trials | Transport by trial 1 | Transport by trial 2 |
|---|---:|---:|---:|---:|---:|---:|
| Random search | 0/20 | 0/20 | 3/20 | 3/60 (5.0%) | 2/10 | 3/10 |
| UCT | 0/20 | 0/20 | 1/20 | 1/60 (1.7%) | 1/10 | 1/10 |
| Static heuristic MCTS | 0/20 | 0/20 | 1/20 | 1/60 (1.7%) | 1/10 | 1/10 |
| Fixed learning rule | 0/20 | 0/20 | 1/20 | 1/60 (1.7%) | 1/10 | 1/10 |
| Evolved learning rule | 0/20 | 0/20 | 1/20 | 1/60 (1.7%) | 1/10 | 1/10 |

The seven passing trials represent **four distinct design-and-control combinations**. All seven used 26 designed parts and none triggered the native scorer’s flag. Random search and the evolved rule both passed in Transport cycle 4. Random search also passed in cycles 7 and 9. That advantage amounts to two additional winning cycles in ten matched cycles, with shared seeds and overlapping designs. [Pass receipts and design hashes](metrics.json)

## Progress short of a pass

The numbers below average the **better reward of the two trials** in each of ten L3 searches per task. Rewards range from 0 to 1. For failures the reward is 0.7 times task-specific progress. Passes receive at least 0.8, with a bonus for fewer parts. Compare methods within the same task, because each task measures different progress. The last column averages designed part counts over all 60 scored L3 trials per method. [Reward definition](../../../../../code/scripts/buildarena_mcts.py) · [Unrounded results](metrics.json)

| Method | Support reward | Lift reward | Transport reward | Mean parts per trial |
|---|---:|---:|---:|---:|
| Random search | 0.2184 | 0.0043 | **0.2731** | 21.15 |
| UCT | 0.2226 | 0.0078 | 0.1135 | 20.60 |
| Static heuristic MCTS | 0.2520 | 0.0081 | 0.1408 | 18.80 |
| Fixed learning rule | 0.2576 | **0.0139** | 0.1287 | 18.95 |
| Evolved learning rule | **0.2646** | 0.0067 | 0.1260 | 18.73 |

- **Support.** The longest observed ballast hold above the height cutoff was **1.68 s**. Passing required at least **2.00 s**. All 100 proposals reached physics. [Native Support scorer](../../../../../baseline/BuildArena/analyze/sim_support.py)
- **Lift.** Across all L3 trials, the greatest height was **9.23 units** and the greatest elevation gain was **0.99 units**. A passing machine needed both a height above **30** and a gain above **5**. Native construction rejected 175 of 275 proposals before the remaining 100 reached physics. [Native Lift scorer](../../../../../baseline/BuildArena/analyze/sim_lift.py)
- **Transport.** The official L3 pass checks that the cargo reaches a horizontal distance **greater than 10 units from the origin** and that its initial height is below 20. The written task asks for the cargo to reach **(10, 10)** and then return home. We checked the recorded cargo positions against the campaign’s two-unit tolerance at both stops. Zero trials reached the destination. The largest distance from origin was **21.22 units**. Of 128 proposals, 23 were rejected during construction, 5 ended without a finished design and 100 reached physics. [Task specification](../../../../../baseline/BuildArena/levels.yaml) · [Native Transport scorer](../../../../../baseline/BuildArena/analyze/sim_transport.py) · [Route check](../../../../../code/scripts/buildarena_mcts.py)

## What changed when the learning rule evolved

The challenger replaced the current rule in **5/10 Support**, **2/10 Lift** and **5/10 Transport** development cycles. One Lift decision retained the parent after a missing development score. L3 feedback played no part in choosing the rule. Each L3 search started with fresh weights, a fresh tree and the same seed as its matched fixed-rule search. [Experiment design](../../campaign.json) · [Selection and search driver](../../../../../code/scripts/buildarena_mcts_campaign.py)

The fixed and evolved arms produced the **same first design in all 30 matched L3 searches**. After one scored trial, their second designs differed in **23/30**. Both arms had identical pass outcomes in all 30 pairs. On best reward, the evolved arm was higher in 9, tied in 10, and lower in 11. Its one native pass occurred before the first within-search weight update. These results show that the second proposals often diverged, with no observed gain in L3 pass rate at this budget. Separate physics runs also introduced outcome variation for identical designs. [Paired results](metrics.json)

## Why the two-trial search struggled

A deterministic replay reproduced the saved L3 proposal keys, tree depths and final weights. All **240 physics-scored MCTS designs** had just **one or two attachment steps** in the search tree. The rest of the machine was sampled during a rollout. **77/120** MCTS searches finished with one child at the root, including all **40 Support** searches. The widening formula allows one child after one visit. When both first proposals reach physics, the second proposal therefore starts with the first proposal's opening attachment. The budget provided at most one measured reward before the last design was sampled. [Tree selection and widening](../../../../../code/scripts/buildarena_mcts.py)

- **Support.** The mean north–south span was **10.95 grid units**. Only **4/100** designs placed block centers at or beyond both nominal edges of the **20-unit gap**. The grammar allowed a design to finish once it had enough parts, even if it covered only part of the gap. The best observed time above the ballast height threshold was 1.68 s. [Construction grammar](../../../../../code/scripts/buildarena_mcts_design.py) · [L3 Support level](../../../../../baseline/BuildArena/asset/support_hard.blv)
- **Lift.** Native construction rejected **175/275 (64%)** proposals. Among the 100 simulated machines, **93** earned zero shaped reward. The best height and elevation gain were **9.23** and **0.99** units, respectively, with required thresholds above **30** and **5**. Local construction cues favored symmetry, proximity and certain mounting twists. A pass depends on how the whole assembled machine moves. [Construction grammar](../../../../../code/scripts/buildarena_mcts_design.py) · [Native Lift scorer](../../../../../baseline/BuildArena/analyze/sim_lift.py)
- **Transport.** Wheel control came from six preset timing sequences. They staggered the left and right outbound starts, then reversed at 15 s. The closest cargo approach across all 100 L3 trials was **5.24 units** from the destination, outside the two-unit check. The reward for a native displacement pass exceeded the reward of every failed trial, even when the passer drove away from the destination. [Wheel controls](../../../../../code/scripts/buildarena_mcts_design.py) · [Reward and route check](../../../../../code/scripts/buildarena_mcts.py)

At this budget the experiment mostly tests the quality of the complete designs the grammar samples. A stronger comparison would match the physics budget and first candidate, then compare constrained random search, edits to complete feasible designs and MCTS. MCTS becomes a more plausible fit when partial designs predict physical feasibility and the budget lets search compare several completed descendants of the same state.

### The rules that carried forward

Each task's geometry heuristic uses four hand-written features. A physics score updates their numerical weights within a search. The evolved state is a sequence of up to four operators that transform that update. The program mutates the sequence and chooses a challenger on L1/L2 feedback. The chosen sequence is used in L3 for that cycle and becomes the parent in the next cycle. Each search starts with the original weights, an empty tree and empty moving-average state. [Update operators and sampling](../../../../../code/scripts/buildarena_mcts.py) · [Rule selection](../../../../../code/scripts/buildarena_mcts_campaign.py)

| Task | Promotions | Rule selected at cycle 10 |
|---|---:|---|
| Support | 5/10 | `center` → `center` → `scale2` → `ema50` |
| Lift | 2/10 | `scale2` |
| Transport | 5/10 | `ema50` → `ema50` → `clip` → `ema85` |

Only **1/12** promotions improved the development pass-by-budget result. The other 11 came from best or mean reward. On **two** promotions both arms produced the same two designs, with different measured rewards. The observed promotion count includes this measurement variation.

In Transport cycle 4 the selected rule was `ema50` → `scale2` → `ema85`. The fixed and evolved arms both started with the same machine and received reward **0.8074**. Their shared initial symmetry-feature weight was **0.650**. After one score, it fell to **0.390** with the fixed update and **0.611** with the evolved update. The evolved chain applied **15%** of the fixed rule's first adjustment and generated a different second proposal. Replaying every L3 pair with identical seeds and the same saved first score changed the immediately following proposal in **23/30** pairs. That replay evaluates proposal generation. In the physical trials, the two arms matched on pass outcomes in **30/30** pairs. [Transport rule selection](../../transport04/selection.json) · [Paired L3 scores](metrics.json)

## How one passing tree grew

I selected the evolved arm’s only native L3 pass, **Transport cycle 4, trial 1**, machine `mc2d3f6401384b4b`. Its seed replay reproduced the saved design, wheel controls, retained search depths and final search weights. [Search trace](../../transport04/evolved_rule/search.json) · [Trial 1 receipt](../../transport04/evolved_rule/p001/receipt.json) · [Trial 2 receipt](../../transport04/evolved_rule/p002/receipt.json)

![The shared two-part search prefix branches into a 26-part Transport machine that passed the native scorer and a 14-part machine that failed. Below are the simulator photograph and the winning machine’s measured cargo path.](transport-tree.png)

1. The root was a single starting block. The first tree expansion attached a wooden block to its east face. The search then sampled the rest of trial 1 from this two-part state. Only the completed machine received a physics score.
2. Parts **5, 9 and 13** were wheels on the east side of the growing frame. Part **20** added a west-side wheel. Six more wooden blocks completed a chassis of **1 starting block, 21 wooden blocks and 4 powered wheels**. The simulator supplied the cargo separately.
3. The two sides were commanded to drive at **2.0 s** and **3.2 s**, and both were commanded to reverse at **15.0 s**. The cargo reached **16.39 units** from the origin, earning a native reward of **0.8074**. Its closest approach to the destination was **13.43 units** at **3.32 s**. It finished at **(−10.81, −12.20)** after 30 seconds.
4. For trial 2, MCTS revisited the two-part state and retained a new third block north of the root. This branch finished with **14 parts**, moved the cargo at most **5.15 units** from the origin and failed the native score. The first trial’s remaining 24 attachments were a rollout that could be sampled differently.

### A bridge that held the load on L1

The **Support L1** cycle 1 challenger built a nine-part bridge. The root sent three wooden blocks south and three north, with two upward attachments. It held the ballast above the height cutoff for **2.92 s** and had no scorer flag. This was a development trial. The numbers below give the recorded construction order. Each edge connects a new block to its physical parent. [Nine-part construction tree](../../support01/challenger/p001/mc1be24d44fe484f/design.json) · [Physical result](../../support01/challenger/p001/receipt.json)

```mermaid
flowchart TD
    A["1 · Starting block"] -->|south| B["2 · Wood"]
    B -->|south| C["3 · Wood"]
    B -->|up| D["4 · Wood"]
    C -->|south| E["5 · Wood"]
    A -->|north| F["6 · Wood"]
    F -->|north| G["7 · Wood"]
    G -->|north| H["8 · Wood"]
    H -->|up| I["9 · Wood"]
```

## Coverage and verification

- All **30 task cycles** finished. All **300/300 L3** and **119/120 development** trials were scored. The single missing trial was Lift L1 cycle 1. It consumed its slot and contributed no pass/fail label. Fourteen scores in the half-budget campaign came from previously verified matching trials. [Missing trial](../../lift01/parent/p003/receipt.json) · [Reuse provenance](../budget_change.json)
- L1 development had **9/59** scored passes, split across Support **5/20**, Lift **3/19** and Transport **1/20**. Two Support passes triggered the native scorer’s flag. L2 had **0/60**. Combining development and L3 yields **16/419 (3.82%)** scored passes. The held-out L3 result is **7/300**.
- The audit matched all 210 search records against their proposal receipts, verified the 36 pinned campaign source files and checked the raw telemetry and CSV checksums of all 419 scored trials. It validated **1,340,750** telemetry rows, recomputed Transport distance and route completion, and reproduced the stored rewards. All search and physics evaluation in this campaign used **$0 in model API calls**. [Audit script](analyze.py) · [Machine-readable metrics](metrics.json) · [Replayed builds and cargo tracks](winning-search.json)
