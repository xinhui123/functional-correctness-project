# Machine search compared with the papers, GPT‑6.1 Sol and colleague results

Snapshot taken on 23 December 2026 at 09:19 Singapore time. The run was active when this snapshot was taken. Links on local scores open the corresponding simulation records.

**BuildArena** · Search and guided tuning led on seven of eight settings with an eligible Sol replay. Sol led on Transport L1. On Transport L2 only the new search produced an eligible result. The five available colleague figures were lower than the local peaks. The bridge tests may have used different loading schedules.

**BesiegeField** · Search triggered a win on 7 of 19 levels with a win or progress event. Sol did so on 9. On the 11 levels scored by distance alone, search led on 4 and Sol led on 7.

## BuildArena

Each row uses its own units. Lift L1 measures effective thrust relative to weight, Lift L2–3 measure height in metres, Support measures the maximum qualifying load, and Transport measures maximum displacement in metres.

| Setting | Paper v1 best mean | Paper v7 best mean | Search raw mean | Search eligible peak | Sol replay peak | Colleague |
|:--|--:|--:|--:|--:|--:|--:|
| Lift L1 | 1.8 | 4.3 | 4.57 | [5.22](../outputs/fast/n7/radials/ls0/receipt.json) | [4.70](../outputs/fast/n8/lift_soft/sol5/receipt.json) | — |
| Lift L2 | 890.6 | 890.6 | 4,551.34 | [14,301.78](../outputs/fast/n7/radialm/lm1/receipt.json) | [3,431.22](../outputs/fast/n8/lift_medium/sol2/receipt.json) | 4,529.30 |
| Lift L3 | 86.5 | 366.2 | 4,466.82 | [12,343.30](../outputs/fast/n7/spacerh/lh4/receipt.json) | [10,923.10](../outputs/fast/n8/lift_hard/sol2/receipt.json) | 10,396.00 |
| Support L1 | 211.4 | 324.9 | 1,152.08 | [1,500.00](../outputs/fast/n7/girders/ss7/receipt.json) | [796.35](../outputs/fast/n8/support_soft/sol4/receipt.json) | 1,301.35 |
| Support L2 | 44.5 | 178.4 | 1,087.71 | [1,500.00](../outputs/fast/n7/scaledm/sm0/receipt.json) | [581.07](../outputs/fast/n8/support_medium/sol4/receipt.json) | 1,129.01 |
| Support L3 | 7.1 | 24.9 | 557.58 | [1,500.00](../outputs/fast/n2/sr/sh0/receipt.json) | [493.37](../outputs/fast/n8/support_hard/sol5/receipt.json) | 639.60 |
| Transport L1 | 34.9 | 34.9 | 9.59 | [14.92](../outputs/fast/n7/drives/ts7/receipt.json) | [16.33](../outputs/fast/n8/transport_soft/sol2/receipt.json) | — |
| Transport L2 | 6.8 | 14.6 | 11.84 | [41.58](../outputs/fast/n7/drivem/tm3/receipt.json) | — | — |
| Transport L3 | 21.5 | 21.5 | 13.86 | [38.23](../outputs/fast/n7/driveh/th2/receipt.json) | [17.33](../outputs/fast/n8/transport_hard/sol1/receipt.json) | — |

The highest model mean for each setting comes from Table 2 of the [original paper](https://arxiv.org/html/2510.16559v1) and [revised paper](https://arxiv.org/html/2510.16559v7). Each model had 64 samples. Our raw mean includes failed and flagged scores across different search policies and targeted design changes. The [local game build](lift_scene_20261221/README.md) was 1.90-25333, compared with 1.75-23370 in the paper. These results describe familiar tasks with unequal budgets. They cannot establish a leaderboard ranking or generalisation.

### How often the designs worked

An eligible score requires a pass without a flag. The adjusted means below give zero to every failed or flagged launch and every unbuildable Sol input. They use all discovery launches for search and all five archived final designs per setting for Sol. This is a sensitivity check using a common rule, separate from the paper’s reported averages.

| Setting | Search eligible | Flagged | Sol eligible | Search adjusted mean | Sol adjusted mean |
|:--|--:|--:|--:|--:|--:|
| Lift L1 | 13/14 | 0 | 5/5 | 4.53 | 2.72 |
| Lift L2 | 48/68 | 11 | 5/5 | 4,004.11 | 2,030.75 |
| Lift L3 | 82/160 | 50 | 4/5 | 3,116.51 | 6,182.42 |
| Support L1 | 12/24 | 12 | 5/5 | 402.08 | 585.06 |
| Support L2 | 16/24 | 8 | 5/5 | 587.71 | 383.33 |
| Support L3 | 66/100 | 3 | 5/5 | 512.58 | 282.07 |
| Transport L1 | 16/25 | 0 | 4/5 | 9.08 | 12.19 |
| Transport L2 | 13/25 | 0 | 0/5 | 10.63 | 0.00 |
| Transport L3 | 16/25 | 0 | 3/5 | 13.18 | 8.31 |

Under this adjustment, search led on six settings. Sol led on Lift L3, Support L1 and Transport L1. The search results pool exploratory designs and tuned machines, whereas the Sol replays use final designs.

The [trial ledger](overnight_20261222/trials.csv) includes the original search and guided design work. This comparison excludes equipment checks, bridge diagnostics, sustained-drive diagnostics, Sol replays and confirmation runs from search. Sol used the [archived final designs](../outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/summary.json) replayed under the corrected local setup. Three Transport L2 inputs ran and none qualified. Two failed to build.

### What repeated testing showed

- **Lift** · The winning L2 design had a five-run median of 14,255.79 m. A separate L3 design had a five-run median of 11,758.74 m. All ten runs qualified. The L3 discovery peak of 12,343.30 m is a single measurement. Your colleague’s [later strength-4 result](lift_scene_20261221/README.md) reached 10,396 m, above the original 9,444.30 m reference for the other L3 machine. The local L3 peak was 18.7% higher.
- **Support** · All three spans reached the 1,500 cap. The L1 record design qualified once in three repeats. One L2 bridge scored 1,500 in all three repeats, although it dropped below the height threshold before the end each time. One L3 tower bridge qualified in all three repeats, with scores of 1,500, 1,482.06 and 1,470.10. It held for the full test once. The [reported bridge scores](overnight_20261222/references.csv) lack matching load histories.
- **Transport** · Search completed 12, 10 and 6 routes on L1, L2 and L3 respectively. Sol completed none. The route check requires reaching within 2 m of the target and returning within 2 m on L3. All nine confirmation runs on selected braking designs ended within tolerance. The largest displacement and the best stop can come from different machines.

[Confirmation data](overnight_20261222/confirmations.csv) · [Protocol](overnight_20261222/protocol.md) · [Fixed-budget comparisons](overnight_20261222/comparisons.md) · [Scene audit](environment_audit_20261221/README.md)

## BesiegeField

Across 30 levels, search recorded 11 better scores, 16 worse scores and 3 ties against Sol. The tally compares the best measured result per level. A high distance or height can come from a failed attempt. On levels with a win event, reaching the goal is the more informative outcome.

Both methods registered wins on Movement L5, Delivery L1, Delivery L2, Delivery L3, Jump L1, Lift L1, Lift L5. Only Sol won on Catapult L8 and Delivery L8.

### Comparison with the original paper

The original [BesiegeField agent results, Table 1](https://arxiv.org/html/2510.14980v1) cover two representative tasks. The table below uses the best published agentic maximum for each. Local Movement uses endpoint displacement and local Catapult uses fitted range. Differences in scenes, control windows, scoring and budgets prevent a direct record claim.

| Task | Original agent max | Local L1 peak | Sol L1 peak |
|:--|--:|--:|--:|
| Movement | 41.66 | 130.10 | 118.10 |
| Catapult | 21.95 | 65.01 | 55.16 |

The [later paper, Table 4](https://arxiv.org/html/2510.14980v4) also reports other families under different protocols, including repeated attempts for jumping and lifting. No matching 30-level scorecard was available for your colleague. The [flat-ground catapult demonstration](environment_audit_20261221/README.md) used a separate setup.

### All 30 levels

Search includes 313 scored discovery runs. Sol had five starting samples per level, with 410 scored revisions across all levels. The win columns indicate whether either method ever triggered the level event. A dash marks levels without one. Catapult L8–11 measure the final gap to the target, so smaller is better. The other numeric scores favour larger values.

| Level | Search runs | Search best | Sol best | Better score | Search win | Sol win |
|:--|--:|--:|--:|--:|--:|--:|
| Movement L1 | 16 | [130.10](../outputs/fast/n4/m1l/m13/receipt.json) | 118.10 | Search | — | — |
| Movement L2 | 16 | [71.10](../outputs/fast/n4/m2l/m25/receipt.json) | 67.70 | Search | — | — |
| Movement L3 | 16 | [28.40](../outputs/fast/n4/m3h/m33/receipt.json) | 38.90 | Sol | — | — |
| Movement L4 | 16 | [93.80](../outputs/fast/n4/m4l/m47/receipt.json) | 84.80 | Search | — | — |
| Movement L5 | 3 | [175.20](../outputs/fast/field/car_level5/1/receipt.json) | 174.70 | Search | [Yes](../outputs/fast/field/car_level5/0/receipt.json) | Yes |
| Catapult L1 | 49 | [65.01](../outputs/fast/field/frame1__catapult_level1/3/receipt.json) | 55.16 | Search | — | — |
| Catapult L2 | 3 | [1.92](../outputs/fast/field/catapult_level2/1/receipt.json) | 79.48 | Sol | — | — |
| Catapult L3 | 3 | [1.93](../outputs/fast/field/catapult_level3/1/receipt.json) | 39.41 | Sol | — | — |
| Catapult L4 | 3 | [1.93](../outputs/fast/field/catapult_level4/1/receipt.json) | 28.50 | Sol | — | — |
| Catapult L5 | 3 | [1.92](../outputs/fast/field/catapult_level5/1/receipt.json) | 56.40 | Sol | — | — |
| Catapult L6 | 3 | [1.91](../outputs/fast/field/catapult_level6/1/receipt.json) | 63.13 | Sol | — | — |
| Catapult L7 | 3 | [1.92](../outputs/fast/field/catapult_level7/1/receipt.json) | 62.44 | Sol | — | — |
| Catapult L8 ↓ | 3 | [56.70](../outputs/fast/field/catapult_level8/1/receipt.json) | 10.30 | Sol | No | Yes |
| Catapult L9 ↓ | 3 | [52.70](../outputs/fast/field/catapult_level9/1/receipt.json) | 12.80 | Sol | No | No |
| Catapult L10 ↓ | 3 | [53.30](../outputs/fast/field/catapult_level10/1/receipt.json) | 19.00 | Sol | No | No |
| Catapult L11 ↓ | 3 | [53.30](../outputs/fast/field/catapult_level11/1/receipt.json) | 25.70 | Sol | No | No |
| Delivery L1 | 10 | [46.40](../outputs/fast/field/roads2__delivery_level1/0/receipt.json) | 46.30 | Search | [Yes](../outputs/fast/field/delivery_level1/1/receipt.json) | Yes |
| Delivery L2 | 10 | [60.80](../outputs/fast/field/roads2__delivery_level2/2/receipt.json) | 46.40 | Search | [Yes](../outputs/fast/field/delivery_level2/1/receipt.json) | Yes |
| Delivery L3 | 15 | [46.20](../outputs/fast/field/drive1__delivery_level3/1/receipt.json) | 46.40 | Sol | [Yes](../outputs/fast/field/delivery_level3/1/receipt.json) | Yes |
| Delivery L4 | 10 | [45.50](../outputs/fast/field/roads2__delivery_level4/1/receipt.json) | 38.20 | Search | No | No |
| Delivery L8 | 10 | [23.50](../outputs/fast/field/delivery_level8/2/receipt.json) | 41.90 | Sol | No | Yes |
| Delivery L9 | 15 | [63.60](../outputs/fast/field/drive1__delivery_level9/8/receipt.json) | 19.80 | Search | No | No |
| Fetch L1 | 29 | [6.60](../outputs/fast/field/well1__fetch_level1/9/receipt.json) | 0.00 | Search | No | No |
| Jump L1 | 15 | [512.97](../outputs/fast/field/air1__jump_level1/4/receipt.json) | 539.60 | Sol | [Yes](../outputs/fast/field/air1__jump_level1/7/receipt.json) | Yes |
| Lift L1 | 15 | [13.67](../outputs/fast/field/lift_level1/0/receipt.json) | 27.60 | Sol | [Yes](../outputs/fast/field/air1__lift_level1/0/receipt.json) | Yes |
| Lift L5 | 15 | [8.05](../outputs/fast/field/air1__lift_level5/0/receipt.json) | 7.27 | Search | [Yes](../outputs/fast/field/air1__lift_level5/0/receipt.json) | Yes |
| Fly L1 | 15 | [2.02](../outputs/fast/field/air1__fly_level1/0/receipt.json) | 2.02 | Tie | No | No |
| Fly L2 | 3 | [1.02](../outputs/fast/field/fly_level2/0/receipt.json) | 9.02 | Sol | No | No |
| Cogplate L0 | 2 | [0.00](../outputs/fast/field/cogplate_level0/0/receipt.json) | 0.00 | Tie | No | No |
| Cogplate L1 | 3 | [0.00](../outputs/fast/field/cogplate_level1/0/receipt.json) | 0.00 | Tie | No | No |

[BesiegeField run ledger](overnight_20261222/field.csv) · [Movement L1–4 ledger](overnight_20261222/trials.csv) · [Sol archive](../outputs/bf30/20261202_172036_647e6e/manifest.json)
