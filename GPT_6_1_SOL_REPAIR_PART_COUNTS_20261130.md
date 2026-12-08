# GPT-6.1 Sol part counts before and after successful repair

Archive checked 30 November 2026 · BuildArena and BesiegeField

**42 distinct repair runs recovered from an initial failure.** A complete-machine count is available on both sides for 27 initial-to-final pairs and 35 immediate failure-to-pass pairs. There were 34 recoveries using Sol alone and 8 using Sol with Jev routing. [Prior repair audit](outputs/buildarena_repair_changes_20261125/case_changes.jsonl)

## What the comparisons measure

- **Initial failure → final pass** uses revision 0 and the terminal passing revision of the same design run.
- **Failure → next pass** uses the immediately preceding attempt and that same passing revision. If validation rejected a response before building a revision, the preceding attempt has no complete-machine count.
- Numeric counts are the number of blocks in the full exported machine. Every included count agrees with the corresponding saved .bsg export and manifest. A reported partial-build count is marked † in the case ledger and excluded from the paired means.
- Recovery counts include starts that failed in construction. Paired counts require a full export on both sides. Initial passes and designs that never passed contribute no recovery pair. Each distinct repair run counts once. A different repair run on a shared start counts as its own experimental outcome.

## All Sol-authored repair runs

Values are mean parts before and after within each available pair. A dash indicates zero complete-machine pairs.

| Benchmark | Task | Level | Recoveries | Initial pairs | Initial → pass | Mean change | Immediate pairs | Failure → next pass | Mean change |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BuildArena | Lift | L1 | 3 | 1 | 7.00 → 7.00 | 0.00 | 2 | 7.00 → 7.00 | 0.00 |
| BuildArena | Lift | L2 | 5 | 5 | 6.60 → 8.60 | +2.00 | 5 | 7.60 → 8.60 | +1.00 |
| BuildArena | Lift | L3 | 15 | 9 | 12.89 → 13.33 | +0.44 | 14 | 13.29 → 13.07 | −0.21 |
| BuildArena | Support | L1 | 0 | 0 | — | — | 0 | — | — |
| BuildArena | Support | L2 | 0 | 0 | — | — | 0 | — | — |
| BuildArena | Support | L3 | 3 | 3 | 117.00 → 102.33 | −14.67 | 3 | 125.00 → 102.33 | −22.67 |
| BuildArena | Transport | L1 | 0 | 0 | — | — | 0 | — | — |
| BuildArena | Transport | L2 | 3 | 1 | 41.00 → 41.00 | 0.00 | 1 | 41.00 → 41.00 | 0.00 |
| BuildArena | Transport | L3 | 5 | 0 | — | — | 2 | 107.00 → 111.00 | +4.00 |
| BesiegeField | Jump | L1 | 4 | 4 | 20.25 → 30.75 | +10.50 | 4 | 19.50 → 30.75 | +11.25 |
| BesiegeField | Lift | L1 | 0 | 0 | — | — | 0 | — | — |
| BesiegeField | Lift | L5 | 4 | 4 | 17.75 → 20.50 | +2.75 | 4 | 19.25 → 20.50 | +1.25 |
| BesiegeField | Gearing | L0 | 0 | 0 | — | — | 0 | — | — |
| BesiegeField | Gearing | L1 | 0 | 0 | — | — | 0 | — | — |
| **All** | — | — | **42** | **27** | **25.93 → 26.78** | **+0.85** | **35** | **29.23 → 29.00** | **−0.23** |

## Sol-only repair runs

| Benchmark | Task | Level | Recoveries | Initial pairs | Initial → pass | Mean change | Immediate pairs | Failure → next pass | Mean change |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BuildArena | Lift | L1 | 3 | 1 | 7.00 → 7.00 | 0.00 | 2 | 7.00 → 7.00 | 0.00 |
| BuildArena | Lift | L2 | 5 | 5 | 6.60 → 8.60 | +2.00 | 5 | 7.60 → 8.60 | +1.00 |
| BuildArena | Lift | L3 | 8 | 5 | 12.20 → 12.60 | +0.40 | 7 | 13.29 → 12.86 | −0.43 |
| BuildArena | Support | L1 | 0 | 0 | — | — | 0 | — | — |
| BuildArena | Support | L2 | 0 | 0 | — | — | 0 | — | — |
| BuildArena | Support | L3 | 3 | 3 | 117.00 → 102.33 | −14.67 | 3 | 125.00 → 102.33 | −22.67 |
| BuildArena | Transport | L1 | 0 | 0 | — | — | 0 | — | — |
| BuildArena | Transport | L2 | 3 | 1 | 41.00 → 41.00 | 0.00 | 1 | 41.00 → 41.00 | 0.00 |
| BuildArena | Transport | L3 | 4 | 0 | — | — | 1 | 105.00 → 109.00 | +4.00 |
| BesiegeField | Jump | L1 | 4 | 4 | 20.25 → 30.75 | +10.50 | 4 | 19.50 → 30.75 | +11.25 |
| BesiegeField | Lift | L1 | 0 | 0 | — | — | 0 | — | — |
| BesiegeField | Lift | L5 | 4 | 4 | 17.75 → 20.50 | +2.75 | 4 | 19.25 → 20.50 | +1.25 |
| BesiegeField | Gearing | L0 | 0 | 0 | — | — | 0 | — | — |
| BesiegeField | Gearing | L1 | 0 | 0 | — | — | 0 | — | — |
| **All** | — | — | **34** | **23** | **28.04 → 28.96** | **+0.91** | **27** | **30.41 → 29.96** | **−0.44** |

## Parts added or removed

| Runs | Comparison | Complete pairs | Fewer parts | Same part count | More parts | Total parts before → after |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| All Sol | Initial failure → final pass | 27 | 4 | 9 | 14 | 700 → 723 |
| All Sol | Failure → next pass | 35 | 9 | 15 | 11 | 1,023 → 1,015 |
| Sol only | Initial failure → final pass | 23 | 4 | 7 | 12 | 645 → 666 |
| Sol only | Failure → next pass | 27 | 9 | 8 | 10 | 821 → 809 |
| Sol + Jev | Initial failure → final pass | 4 | 0 | 2 | 2 | 55 → 57 |
| Sol + Jev | Failure → next pass | 8 | 0 | 7 | 1 | 202 → 206 |

## Every recovered design

Each part-count cell gives the revision and number of complete exported parts. † gives the builder's partial count at a construction failure. The dash for the rejected Transport L2 response denotes a missing export. Each design links to its original manifest.

| Benchmark | Task | Level | Run | Design | Initial r0 | Failure just before pass | Final pass | Change from initial | Change from previous |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| BuildArena | Lift | L1 | R01 | [design_01](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_soft_sol_20261116_115402_8890/design_01/manifest.json) | r0 · †5 | r0 · †5 | r1 · 5 | — | — |
| BuildArena | Lift | L1 | R01 | [design_02](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_soft_sol_20261116_115402_8890/design_02/manifest.json) | r0 · †5 | r1 · 7 | r2 · 7 | — | 0 |
| BuildArena | Lift | L1 | R01 | [design_05](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_soft_sol_20261116_115402_8890/design_05/manifest.json) | r0 · 7 | r0 · 7 | r1 · 7 | 0 | 0 |
| BuildArena | Lift | L2 | R01 | [design_01](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_medium_sol_20261116_115402_d910/design_01/manifest.json) | r0 · 7 | r1 · 8 | r2 · 7 | 0 | −1 |
| BuildArena | Lift | L2 | R01 | [design_02](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_medium_sol_20261116_115402_d910/design_02/manifest.json) | r0 · 7 | r0 · 7 | r1 · 7 | 0 | 0 |
| BuildArena | Lift | L2 | R01 | [design_03](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_medium_sol_20261116_115402_d910/design_03/manifest.json) | r0 · 5 | r0 · 5 | r1 · 5 | 0 | 0 |
| BuildArena | Lift | L2 | R01 | [design_04](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_medium_sol_20261116_115402_d910/design_04/manifest.json) | r0 · 7 | r1 · 11 | r2 · 15 | +8 | +4 |
| BuildArena | Lift | L2 | R01 | [design_05](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/lift_medium_sol_20261116_115402_d910/design_05/manifest.json) | r0 · 7 | r0 · 7 | r1 · 9 | +2 | +2 |
| BuildArena | Lift | L3 | R02 | [lift_hard_20261112_202818_d5e0](outputs/buildarena_observer/runs/lift_hard_20261112_202818_d5e0/manifest.json) | r0 · 16 | r0 · 16 | r1 · 16 | 0 | 0 |
| BuildArena | Lift | L3 | R03 | [design_01](outputs/buildarena_observer/batches/lift_hard_20261113_120045_061f/design_01/manifest.json) | r0 · 11 | r2 · 12 | r3 · 12 | +1 | 0 |
| BuildArena | Lift | L3 | R03 | [design_02](outputs/buildarena_observer/batches/lift_hard_20261113_120045_061f/design_02/manifest.json) | r0 · 12 | r2 · 13 | r3 · 13 | +1 | 0 |
| BuildArena | Lift | L3 | R03 | [design_05](outputs/buildarena_observer/batches/lift_hard_20261113_120045_061f/design_05/manifest.json) | r0 · †4 | r2 · 9 | r3 · 9 | — | 0 |
| BuildArena | Lift | L3 | R04 | [design_01](outputs/buildarena_observer/strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76/design_01/manifest.json) | r0 · 12 | r2 · 12 | r3 · 12 | 0 | 0 |
| BuildArena | Lift | L3 | R04 | [design_02](outputs/buildarena_observer/strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76/design_02/manifest.json) | r0 · †4 | r1 · †3 | r2 · 7 | — | — |
| BuildArena | Lift | L3 | R04 | [design_04](outputs/buildarena_observer/strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76/design_04/manifest.json) | r0 · †7 | r2 · 14 | r3 · 14 | — | 0 |
| BuildArena | Lift | L3 | R04 | [design_05](outputs/buildarena_observer/strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76/design_05/manifest.json) | r0 · 16 | r0 · 16 | r1 · 12 | −4 | −4 |
| BuildArena | Lift | L3 | R05 | [design_01](outputs/buildarena_observer/batches/lift_hard_sol_20261113_155849_18ad/design_01/manifest.json) | r0 · †11 | r1 · 13 | r2 · 13 | — | 0 |
| BuildArena | Lift | L3 | R06 | [design_04](outputs/buildarena_observer/batches/lift_hard_sol_20261113_175514_b68b/design_04/manifest.json) | r0 · †7 | r2 · 14 | r3 · 14 | — | 0 |
| BuildArena | Lift | L3 | R06 | [design_05](outputs/buildarena_observer/batches/lift_hard_sol_20261113_175514_b68b/design_05/manifest.json) | r0 · 16 | r0 · 16 | r1 · 16 | 0 | 0 |
| BuildArena | Lift | L3 | R07 | [design_01](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/lift_hard_sol_20261123_141219_b264/design_01/manifest.json) | r0 · 11 | r0 · 11 | r1 · 11 | 0 | 0 |
| BuildArena | Lift | L3 | R07 | [design_02](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/lift_hard_sol_20261123_141219_b264/design_02/manifest.json) | r0 · 9 | r0 · 9 | r1 · 13 | +4 | +4 |
| BuildArena | Lift | L3 | R07 | [design_03](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/lift_hard_sol_20261123_141219_b264/design_03/manifest.json) | r0 · 13 | r1 · 16 | r2 · 15 | +2 | −1 |
| BuildArena | Lift | L3 | R07 | [design_05](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/lift_hard_sol_20261123_141219_b264/design_05/manifest.json) | r0 · †7 | r1 · 15 | r2 · 13 | — | −2 |
| BuildArena | Support | L3 | R01 | [design_05](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/support_hard_sol_20261116_115403_24ea/design_05/manifest.json) | r0 · 132 | r0 · 132 | r1 · 116 | −16 | −16 |
| BuildArena | Support | L3 | R07 | [design_03](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/support_hard_sol_20261123_141229_9e6d/design_03/manifest.json) | r0 · 65 | r1 · 89 | r2 · 80 | +15 | −9 |
| BuildArena | Support | L3 | R07 | [design_04](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/support_hard_sol_20261123_141229_9e6d/design_04/manifest.json) | r0 · 154 | r0 · 154 | r1 · 111 | −43 | −43 |
| BuildArena | Transport | L2 | R08 | [design_01](outputs/buildarena_observer/gpt_matrix/sol_transport_l2_tree_20261123_162144_59eb/settings/tm_77858d94/design_01/manifest.json) | r0 · 41 | r0 · 41 | r1 · 41 | 0 | 0 |
| BuildArena | Transport | L2 | R08 | [design_03](outputs/buildarena_observer/gpt_matrix/sol_transport_l2_tree_20261123_162144_59eb/settings/tm_77858d94/design_03/manifest.json) | r0 · †37 | r1 · — (rejected) | r2 · 57 | — | — |
| BuildArena | Transport | L2 | R08 | [design_05](outputs/buildarena_observer/gpt_matrix/sol_transport_l2_tree_20261123_162144_59eb/settings/tm_77858d94/design_05/manifest.json) | r0 · †17 | r0 · †17 | r1 · 25 | — | — |
| BuildArena | Transport | L3 | R01 | [design_01](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/transport_hard_sol_20261116_115403_ca0c/design_01/manifest.json) | r0 · †1 | r0 · †1 | r1 · 77 | — | — |
| BuildArena | Transport | L3 | R01 | [design_03](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/settings/transport_hard_sol_20261116_115403_ca0c/design_03/manifest.json) | r0 · †1 | r2 · 105 | r3 · 109 | — | +4 |
| BuildArena | Transport | L3 | R07 | [design_01](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/transport_hard_sol_20261123_141229_0e66/design_01/manifest.json) | r0 · †1 | r0 · †1 | r1 · 61 | — | — |
| BuildArena | Transport | L3 | R07 | [design_05](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/transport_hard_sol_20261123_141229_0e66/design_05/manifest.json) | r0 · †1 | r0 · †1 | r1 · 73 | — | — |
| BuildArena | Transport | L3 | R09 | [design_05](outputs/buildarena_observer/gpt_matrix/sol_transport_j_20261126_164128_3bf7/settings/th_d703c244/design_05/manifest.json) | r0 · †1 | r1 · 109 | r2 · 113 | — | +4 |
| BesiegeField | Jump | L1 | R10 | [jump_jump_level1_01](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 3 | r0 · 3 | r1 · 25 | +22 | +22 |
| BesiegeField | Jump | L1 | R10 | [jump_jump_level1_03](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 31 | r1 · 27 | r2 · 15 | −16 | −12 |
| BesiegeField | Jump | L1 | R10 | [jump_jump_level1_04](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 5 | r2 · 13 | r3 · 21 | +16 | +8 |
| BesiegeField | Jump | L1 | R10 | [jump_jump_level1_05](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 42 | r1 · 35 | r2 · 62 | +20 | +27 |
| BesiegeField | Lift | L5 | R10 | [lift_lift_level5_01](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 17 | r0 · 17 | r1 · 19 | +2 | +2 |
| BesiegeField | Lift | L5 | R10 | [lift_lift_level5_02](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 19 | r0 · 19 | r1 · 22 | +3 | +3 |
| BesiegeField | Lift | L5 | R10 | [lift_lift_level5_03](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 20 | r1 · 24 | r2 · 21 | +1 | −3 |
| BesiegeField | Lift | L5 | R10 | [lift_lift_level5_05](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/manifest.json) | r0 · 15 | r1 · 17 | r2 · 20 | +5 | +3 |

## Source runs with recoveries

| ID | Run directory | Workflow | Recoveries | Initial pairs | Immediate pairs |
| --- | --- | --- | ---: | ---: | ---: |
| R01 | [sol_20261116_115402_365d](outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d) | Sol only | 11 | 7 | 9 |
| R02 | [lift_hard_20261112_202818_d5e0](outputs/buildarena_observer/runs/lift_hard_20261112_202818_d5e0) | Sol + Jev | 1 | 1 | 1 |
| R03 | [lift_hard_20261113_120045_061f](outputs/buildarena_observer/batches/lift_hard_20261113_120045_061f) | Sol + Jev | 3 | 2 | 3 |
| R04 | [lift_hard_gpt_only_20261113_185926_ba76](outputs/buildarena_observer/strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76) | Sol only | 4 | 2 | 3 |
| R05 | [lift_hard_sol_20261113_155849_18ad](outputs/buildarena_observer/batches/lift_hard_sol_20261113_155849_18ad) | Sol + Jev | 1 | 0 | 1 |
| R06 | [lift_hard_sol_20261113_175514_b68b](outputs/buildarena_observer/batches/lift_hard_sol_20261113_175514_b68b) | Sol + Jev | 2 | 1 | 2 |
| R07 | [sol_level3_tree_20261123_141219_5275](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275) | Sol only | 8 | 5 | 6 |
| R08 | [sol_transport_l2_tree_20261123_162144_59eb](outputs/buildarena_observer/gpt_matrix/sol_transport_l2_tree_20261123_162144_59eb) | Sol only | 3 | 1 | 1 |
| R09 | [sol_transport_j_20261126_164128_3bf7](outputs/buildarena_observer/gpt_matrix/sol_transport_j_20261126_164128_3bf7) | Sol + Jev | 1 | 0 | 1 |
| R10 | [sol25_20261119_180638_da3e6](outputs/besiegefield_suite/sol25_20261119_180638_da3e6) | Sol only | 8 | 8 | 8 |

The earlier repair audit contains 41 of these recoveries. The 26 November Sol Transport run contributed one additional recovery. The later frame-selector runs on 27 November recorded zero additional recoveries. The BesiegeField Car pilot has smoke-test records and zero model-generated revisions. Gearing is the local label for the BesiegeField cogplate tasks. [Earlier repair audit](LOGS/2026-W48.md#exp-2026w48-008) · [Later Transport runs](LOGS/2026-W48.md#exp-2026w48-014) · [BesiegeField suite](BESIEGEFIELD_SUITE.md) · [Car pilot](BESIEGEFIELD_PILOT.md)
