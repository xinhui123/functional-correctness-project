# Did recursive self-improvement help machine search?

**Keep the original updater.** In the main comparison it solved 11 of 16 test groups within two attempts. The first and second self-edits picked exactly the same machines and solved the same 11 groups. A separate voting experiment changed one pair of machines in 12 groups, with zero change in groups solved. The strongest result is a repeatable improvement in Lift L3 from a compact radial design. Both the original rule and its edited copies found it.

[Measured results](results.md) · [Download five machines](finalists.zip) · [Machine index](finalists/README.md) · [Audit and replay](replay.md) · [Protocol](protocol.md)

## What was tested

The changeable part is the rule that learns how to rank machines from a small set of experiments. It scores 12 possible ranking models on four calibration folds, then refits the chosen model using all 32 observations in that domain. It uses the same executable decision procedure to choose its own next edit, scoring 15 possible one-operation changes on historical tasks. A change can alter what counts as a good outcome, which examples matter most, or how scores are combined. It cannot alter the game, labels, candidate generator, budget or pass criteria.

The first round used archived Lift outcomes to propose and check edits. The second used Support and Movement to propose, then other Support settings and Transport to check. There were 536 distinct historical layouts across these domains. Each generation was serialized and reloaded. Each check required at least one percentage point of mean improvement in success within two tries, with no loss on any check domain. **Zero of ten edits qualified** over five archival groupings. The initial Lift check was already at 9/9 for the baseline in the primary grouping. We retained the original and ran the descendants as research copies. No model weights or production defaults changed.

The live comparison used **202 physics launches** in Windows Besiege 1.90-25333. There were 64 calibration builds, 128 test builds and 10 additional confirmation flights. The [release](../../outputs/fast/rsitest/release.json) was locked at 08:29:40 UTC on December 23. The first test launched at 08:30:14 UTC. The [audit](audit.json) reproduced all 720 orders and verified all 192 main traces against raw recordings. The ten [confirmation flights](confirmations.csv) passed separate input and telemetry checks. All 45 offline tests passed. No paid model calls or external submissions were made.

The eight candidates in each group were run once in a fixed common order. The first two choices of each method determine its primary score. A group counts as solved if either choice passed the Lift analyzer without a flag or won the native Delivery level. Scoring a method from the shared recordings holds outcome noise fixed across identical picks. The 16 groups overlap in game levels and the five archival permutations reuse the same test outcomes. This pilot measures ranking under a fixed proposal set. It cannot establish broad 3D reasoning, equal wall-clock efficiency or a global optimum.

## Primary comparison

| Method | Lift groups | Delivery groups | Combined | Mean best eligible Lift height |
|---|---:|---:|---:|---:|
| Original updater M0 | 7/8 | 4/8 | 11/16 | 10,808.18 m |
| First edit M1 | 7/8 | 4/8 | 11/16 | 10,808.18 m |
| Second edit M2 | 7/8 | 4/8 | 11/16 | 10,808.18 m |
| First edit disabled when choosing M2 | 7/8 | 4/8 | 11/16 | 10,808.18 m |
| Fixed mechanical rule | 7/8 | 4/8 | 11/16 | 10,808.18 m |
| Fixed ridge regression | 8/8 | 2/8 | 10/16 | 11,915.85 m |
| Ranker chosen from the archive | 8/8 | 2/8 | 10/16 | 9,279.43 m |
| Closest prior high scorer | 7/8 | 1/8 | 8/16 | 4,117.18 m |
| One seeded random order | 8/8 | 1/8 | 9/16 | 8,962.19 m |
| All eight attempts, shared ceiling | 8/8 | 5/8 | 13/16 | 12,541.35 m |

Means include zero when the group had no eligible pick. The ceiling uses four times the primary budget. A random order can be lucky. Averaging every possible pair in each pool gives expected success rates of 76.3% on Lift and 27.7% on Delivery. Against the single precommitted random draw, M2 gained three pools and lost one, with a descriptive exact sign-test p of 0.625. Against M0 there were no discordant pools. Those data provide no evidence for an improvement and do not establish equivalence on other problems.

### What changed inside the updater

The original rule averaged a balance of success and quality. In the primary grouping, M1 penalized falling behind the best option on each probe. M2 then emphasized first-attempt results. Disabling the first edit changed the second nomination in two of five archival groupings. The primary grouping was unaffected. In groupings 81318 and 81321 the edited updater chose a blend of the mechanical prior and ridge for Lift and solved 12/16. The first edit, second edit and disabled control all attained 12/16 in both cases. Choosing one of those groupings after seeing the results would overstate the evidence for recursion.

[Archived edits](lineages.csv) · [Qualification checks](qualification.csv) · [Model selections](models.csv) · [Paired differences](paired.csv) · [Individual choices](deployment.csv)

### Why the effect was so small

* **Delivery calibration left many rankers tied.** Eight of 12 had identical top merit under M0. The fixed order put the mechanical rule first. All 216 possible combinations of the three editable operations picked it. Only five of eight Delivery test pools contained any winner. Two L4 groups and one L8 group therefore could not be solved through ranking alone.
* **Lift had alternatives the updater missed.** The full 216 configurations led to five distinct allocations at two attempts. Within two edits there were 91 possible configurations, producing three distinct allocations. One of the original fixed controls, ridge regression, passed all eight Lift pools and averaged 1,107.67 m more than M0. It reached only two Delivery pools. Selecting the best control per benchmark after viewing these tests would need a new evaluation.
* **Training labels were easier than deployment.** The Delivery calibration vehicles had symmetric beam lengths on levels 1 and 3. Deployment changed both layout and level. That combination prevents attributing failures to either factor alone. Lift calibrated on rails and had to handle additional radii and radial jets.

The [capacity scan](capacity.csv) was frozen before deployment. Its [per-model values](predictions.csv) and [tie records](operators.csv) are diagnostic. Selecting the highest row now would reuse the evaluation labels.

## Secondary test of weighted voting

After observing calibration ties, we kept all rankers in a weighted vote and ran the two self-edit steps again. This was added during the initial Lift test group and locked at 08:33:19 UTC. It used only blocks 6–11 in each domain, whose first launch was at 08:42:09 UTC. The 96 measurements overlap the main study. They provide a second analysis on the same machines.

In the main voting run, M1 changed averaging to worst-case scoring. That changed the nomination for M2 from restoring the mean to emphasizing performance within two attempts. This produced a concrete change in Delivery L8 group 11. M0 and the disabled control chose slots 5 and 6. M2 chose 5 and 2. All eight machines in that group lost. The original voting rule, both edited variants, the disabled control and equal voting each solved **8/12**. The original single-ranker approach solved **9/12** on the identical subset. No voting edit passed the archival check. Across the five permutations, four M2 comparisons with the voting baseline tied in solved groups and one lost a group.

[Voting protocol](vote_protocol.md) · [Self-edits](vote_edits.csv) · [Group choices](vote_choices.csv) · [Scores](vote_scores.csv) · [Paired differences](vote_paired.csv)

## Measured machines

Both Lift finalists used four water cannons arranged radially. They ranked second in their respective pools. Each was tested five additional times with the same inputs and tracker. The original observation is excluded from the repeat statistics.

| Machine | Parts | Discovery | Repeat range | Median | Prior five-run median | Change |
|---|---:|---:|---:|---:|---:|---:|
| [Lift L3](finalists/lift-l3/mcf1c45ea036a949_sim.bsg) | 11 | 14,533.69 m | 14,526.82–14,534.21 m | **14,527.62 m** | 13,779.66 m | +747.96 m |
| [Lift L2](finalists/lift-l2/mc98b7ca8698c749_sim.bsg) | 10 | 14,863.74 m | 14,857.19–14,863.80 m | **14,857.43 m** | 14,841.48 m | +15.95 m |

All ten repeats passed. The L3 median increased by 5.43% relative to the [earlier local measurements](../overnight_20261222/README.md). The L2 change was 0.11%. Both used Barren Expanse, 100% simulation speed, water strength 4 and tracking seed 20261222. The measurements are maximum height. Elevation change is a different metric. Only four blocks per machine were tracked. The maximum separation among tracked blocks on the fresh repeats was 2.116 m on L3 and 2.004 m on L2. Horizontal drift reached 766.22 m and 201.64 m respectively. These data do not certify survival of every block, robustness to another tracker, or a record on the historical game build.

| Delivery level | Native wins among the 64 test builds | Best shared winning pick | Parts | Previous local winning peak |
|---|---:|---:|---:|---:|
| [L2](finalists/delivery-l2/msf19a47a2738c.bsg) | 6/16 | 46.2 m | 34 | 48.4 m |
| [L4](finalists/delivery-l4/mse494e6dc9c88.bsg) | 1/24 | 46.1 m | 42 | 46.0 m |
| [L8](finalists/delivery-l8/msc8a66ee37102.bsg) | 3/24 | 30.4 m | 40 | 30.4 m |

Delivery values measure payload endpoint displacement on wins. Each winning vehicle here is a single observation. [Earlier trials](../overnight_20261222/field.csv) used different candidate pools and budgets. The current comparison contains 36 eligible flights among 64 Lift queries and ten native wins among 64 Delivery queries. Eleven test flights and two calibration flights were flagged and counted as failures. All analyzed outcomes are in the [trial ledger](trials.csv).

## Leakage and scope

The 192 layouts are distinct under both the generation checks and a separate [exported-pose comparison](similarity.csv) with 266 previous Lift and 150 previous Delivery files. The latter checks block IDs and relative poses, excluding translation. It found no exact previous pose matches. **Near variants are common.** Of 64 Lift queries, 53 had the same inventory of parts as an archived machine. Matching by block type and relative pose put the largest individual block-center displacement at approximately 0.051 game units for the L3 finalist and 0.032 for L2, compared with their nearest archived examples. The controller never saw deployment labels when choosing the primary orders. Human-designed templates and this workspace's prior experience still informed the design space. This was a test of new layouts on familiar tasks.

## Research decision

Retain the original updater and archive the experimental copies. Stop iterating on aggregation weights alone. The most informative next comparison is a fixed generator versus a generator that learns a physical edit from a failed run, measured on fresh layout families. Hold the ranker, simulator, attempt count and feedback budget fixed. Include direct reuse and a fixed repair rule. Record how often edits change a proposal, whether they introduce a valid machine into an otherwise failing pool, and whether they improve success at two. Test the recursive step again only after the edit mechanism itself demonstrates a reproducible benefit.
