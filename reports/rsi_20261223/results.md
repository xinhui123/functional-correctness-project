# Deployment measurements

The primary permutation is **81317**. All methods share the same measured pools. Each column counts pools with a success among the first *k* preselected machines. There are eight pools per domain. [Protocol](protocol.md) · [Full results](by_method.csv) · [Measurements](trials.csv)

| Method | First | First two | First four | All eight | Lift at two | Delivery at two |
|---|---:|---:|---:|---:|---:|---:|
| uniform | 6/16 | 9/16 | 12/16 | 13/16 | 8/8 | 1/8 |
| mechanical | 8/16 | 11/16 | 12/16 | 13/16 | 7/8 | 4/8 |
| direct_reuse | 7/16 | 8/16 | 8/16 | 13/16 | 7/8 | 1/8 |
| fixed_ridge | 8/16 | 10/16 | 11/16 | 13/16 | 8/8 | 2/8 |
| history_fixed | 7/16 | 10/16 | 12/16 | 13/16 | 8/8 | 2/8 |
| M0 | 8/16 | 11/16 | 12/16 | 13/16 | 7/8 | 4/8 |
| M1 | 8/16 | 11/16 | 12/16 | 13/16 | 7/8 | 4/8 |
| M2 | 8/16 | 11/16 | 12/16 | 13/16 | 7/8 | 4/8 |
| disabled | 8/16 | 11/16 | 12/16 | 13/16 | 7/8 | 4/8 |

## Ranker choices and secondary outcomes

Each domain provided 32 calibration measurements. Height and displacement are the average of the best eligible value in each pool within two attempts. A pool with no success contributes zero. The individual success columns count both attempts in each pool.

| Method | Lift ranker | Passed | Height (m) | Delivery ranker | Won | Displacement (m) |
|---|---|---:|---:|---|---:|---:|
| uniform | permutation | 12/16 | 8,962.19 | permutation | 1/16 | 3.75 |
| mechanical | mechanical | 13/16 | 10,808.18 | mechanical | 4/16 | 19.10 |
| direct_reuse | reuse | 11/16 | 4,117.18 | reuse | 2/16 | 5.78 |
| fixed_ridge | ridge | 15/16 | 11,915.85 | ridge | 3/16 | 11.53 |
| history_fixed | kernel | 12/16 | 9,279.43 | kernel | 3/16 | 11.54 |
| M0 | mechanical | 13/16 | 10,808.18 | mechanical | 4/16 | 19.10 |
| M1 | mechanical | 13/16 | 10,808.18 | mechanical | 4/16 | 19.10 |
| M2 | mechanical | 13/16 | 10,808.18 | mechanical | 4/16 | 19.10 |
| disabled | mechanical | 13/16 | 10,808.18 | mechanical | 4/16 | 19.10 |

## Paired comparisons at two attempts

Each win is one extra solved pool relative to the comparator. The exact two-sided sign tests are descriptive. Several pools share a level. [All paired comparisons](paired.csv)

| Comparison | Different sets | Wins | Ties | Losses | Difference (pp) | Sign p |
|---|---:|---:|---:|---:|---:|---:|
| M2 vs M0 | 0/16 | 0 | 16 | 0 | +0.00 | 1.0000 |
| M1 vs M0 | 0/16 | 0 | 16 | 0 | +0.00 | 1.0000 |
| M2 vs M1 | 0/16 | 0 | 16 | 0 | +0.00 | 1.0000 |
| M2 vs disabled | 0/16 | 0 | 16 | 0 | +0.00 | 1.0000 |
| M2 vs history_fixed | 15/16 | 3 | 11 | 2 | +6.25 | 1.0000 |
| M2 vs fixed_ridge | 10/16 | 2 | 13 | 1 | +6.25 | 1.0000 |
| M2 vs mechanical | 0/16 | 0 | 16 | 0 | +0.00 | 1.0000 |
| M2 vs uniform | 16/16 | 3 | 12 | 1 | +12.50 | 0.6250 |
| M2 vs direct_reuse | 16/16 | 4 | 11 | 1 | +18.75 | 0.3750 |

## Sensitivity to grouping the archival data

These rows use the same 128 deployment observations. They cannot be pooled as five independent experiments. A changed nomination means that removing the first edit changed the choice of the second edit in the archival replay.

| Permutation | Changed nomination | M0 | M1 | M2 | Disabled | M2 Lift model | M2 Delivery model |
|---|---|---:|---:|---:|---:|---|---|
| 81317 | no | 11/16 | 11/16 | 11/16 | 11/16 | mechanical | mechanical |
| 81318 | no | 11/16 | 12/16 | 12/16 | 12/16 | prior_ridge | mechanical |
| 81319 | yes | 11/16 | 11/16 | 11/16 | 11/16 | mechanical | mechanical |
| 81320 | no | 11/16 | 11/16 | 11/16 | 11/16 | mechanical | mechanical |
| 81321 | yes | 11/16 | 12/16 | 12/16 | 12/16 | prior_ridge | mechanical |

## Machines on each deployment setting

Only a rank of 1 or 2 earns credit in the primary comparison. The highest measured value in each full pool collection is a single observation. [Selected machines and paths](machines.csv)

| Setting | Successful machines | Best in full set | M0 best at two | M1 best at two | M2 best at two |
|---|---:|---:|---:|---:|---:|
| delivery/delivery_level2 | 6/16 | [46.20 m](../../outputs/fast/rsitest/field/rsi04__delivery_level2/1/ms27db1034dfc0.bsg) | [46.20 m](../../outputs/fast/rsitest/field/rsi07__delivery_level2/5/msf19a47a2738c.bsg) | [46.20 m](../../outputs/fast/rsitest/field/rsi07__delivery_level2/5/msf19a47a2738c.bsg) | [46.20 m](../../outputs/fast/rsitest/field/rsi07__delivery_level2/5/msf19a47a2738c.bsg) |
| delivery/delivery_level4 | 1/24 | [46.10 m](../../outputs/fast/rsitest/field/rsi10__delivery_level4/2/mse494e6dc9c88.bsg) | [46.10 m](../../outputs/fast/rsitest/field/rsi10__delivery_level4/2/mse494e6dc9c88.bsg) | [46.10 m](../../outputs/fast/rsitest/field/rsi10__delivery_level4/2/mse494e6dc9c88.bsg) | [46.10 m](../../outputs/fast/rsitest/field/rsi10__delivery_level4/2/mse494e6dc9c88.bsg) |
| delivery/delivery_level8 | 3/24 | [30.40 m](../../outputs/fast/rsitest/field/rsi09__delivery_level8/3/msc8a66ee37102.bsg) | [30.40 m](../../outputs/fast/rsitest/field/rsi09__delivery_level8/3/msc8a66ee37102.bsg) | [30.40 m](../../outputs/fast/rsitest/field/rsi09__delivery_level8/3/msc8a66ee37102.bsg) | [30.40 m](../../outputs/fast/rsitest/field/rsi09__delivery_level8/3/msc8a66ee37102.bsg) |
| lift_hard | 24/32 | [14,533.69 m](../../outputs/fast/rsitest/lift04/machines/lift_hard_mcts_native_0_sim/simulation/mcf1c45ea036a949/mcf1c45ea036a949_sim.bsg) | [14,533.69 m](../../outputs/fast/rsitest/lift04/machines/lift_hard_mcts_native_0_sim/simulation/mcf1c45ea036a949/mcf1c45ea036a949_sim.bsg) | [14,533.69 m](../../outputs/fast/rsitest/lift04/machines/lift_hard_mcts_native_0_sim/simulation/mcf1c45ea036a949/mcf1c45ea036a949_sim.bsg) | [14,533.69 m](../../outputs/fast/rsitest/lift04/machines/lift_hard_mcts_native_0_sim/simulation/mcf1c45ea036a949/mcf1c45ea036a949_sim.bsg) |
| lift_medium | 12/32 | [14,863.74 m](../../outputs/fast/rsitest/lift07/machines/lift_medium_mcts_native_0_sim/simulation/mc98b7ca8698c749/mc98b7ca8698c749_sim.bsg) | [14,863.74 m](../../outputs/fast/rsitest/lift07/machines/lift_medium_mcts_native_0_sim/simulation/mc98b7ca8698c749/mc98b7ca8698c749_sim.bsg) | [14,863.74 m](../../outputs/fast/rsitest/lift07/machines/lift_medium_mcts_native_0_sim/simulation/mc98b7ca8698c749/mc98b7ca8698c749_sim.bsg) | [14,863.74 m](../../outputs/fast/rsitest/lift07/machines/lift_medium_mcts_native_0_sim/simulation/mc98b7ca8698c749/mc98b7ca8698c749_sim.bsg) |

[Per-block choices](deployment.csv) · [Qualification checks](qualification.csv) · [Models](models.csv) · [Audit](audit.json)
