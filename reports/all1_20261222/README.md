# BuildArena results after switching scenes

22 December 2026 · Windows · Besiege 1.90-25333 · [Scores](../../outputs/fast/all1/status.json) · [Source and replay receipts for every row](comparison.csv)

**All nine settings scored. Six passed.** The same seven machines that had earlier scores passed five settings in both runs. The two new bridge results added one pass. No scorer flag was raised. Each score below comes from one completed run per setting and scene.

| Setting | Parts | Measure | Earlier | Current | Change from earlier | Current result |
|---|---:|---|---:|---:|---:|---|
| Lift L1 | 5 | Effective propulsion | 2.9496 | 2.9496 | Unchanged | Pass |
| Lift L2 | 57 | Peak height (m) | 1,489.40 | 3,890.31 | +2,400.91 (+161.2%) | Pass |
| Lift L3 | 44 | Peak height (m) | 1,489.91 | 7,347.13 | +5,857.22 (+393.1%) | Pass |
| Transport L1 | 14 | Maximum distance (m) | 10.05 | 14.82 | +4.77 (+47.5%) | Pass |
| Transport L2 | 17 | Maximum distance (m) | 5.41 | 3.56 | −1.85 (−34.2%) | Fail |
| Transport L3 | 26 | Maximum distance (m) | 21.22 | 19.67 | −1.55 (−7.3%) | Pass |
| Support L1, 5 m | 350 | Ballast load | — | 852.17 | First score | Pass |
| Support L2, 10 m | 370 | Ballast load | — | 0.00 | First score | Fail |
| Support L3, 20 m | 375 | Ballast load | 0.00 | 0.00 | Unchanged | Fail |

The earlier Lift and Transport runner used the empty Level Editor map `matrix_flat`. All six new receipts identify Barren Expanse. Support stays in the Level Editor on its supplied level for each span. The two dashes mark prepared inputs that had no physics score. Percentage changes use unrounded measurements.

## What the old ceiling concealed

The old scores differed by **0.51 m** between the two Lift machines. In Barren Expanse the gap was **3,456.82 m**. The pass test alone missed that difference.

| Observation | [Lift L2](../../outputs/fast/all1/002/receipt.json) | [Lift L3](../../outputs/fast/all1/003/receipt.json) |
|---|---:|---:|
| Earlier upward to downward reversal near 1,490 m | 11.72 s | 12.52 s |
| First new sample above 1,490 m | 11.64 s | 12.56 s |
| Highest tracked block at 15 s | 2,272.52 m | 2,181.70 m |
| Highest tracked block at 20 s | 3,237.54 m | 3,808.00 m |
| Time of recorded maximum | 27.60 s | 30.00 s |
| Lowest to highest of the four tracked blocks at that time | 3,888.40–3,890.31 m | 7,345.33–7,347.13 m |
| Highest tracked block at 30 s | 3,835.58 m | 7,347.13 m |

In the earlier [audit](../environment_audit_20261221/README.md), an L3 block went from +272.25 to −37.25 m/s at 12.52 s. In the new run, all four tracked L3 blocks were still climbing at the final sample. The 30-second benchmark stops there. L2 peaked earlier and descended. The early elevation-change metric ranked L2 ahead of L3 (1,021.93 m vs 922.57 m). Using it alone to prune the search would favor the lower final peak.

Both replays used the same eight strength-4 cannons encoded in their respective earlier exports. The new observer confirmed all eight in each run. The observed reversals, removal of the editor boundary and subsequent climbs strongly implicate the ceiling. Changing the entire scene and collecting a single pair per machine leaves other effects unresolved.

The [replay configuration](../../code/configs/buildarena_replay.json) selects two independently generated fast-search Lift machines (`lm0` and `lh3`) and three fast-search bridges (`ss0`, `sm0`, `sh0`). These five contributed three passes. Lift L1 and all Transport entries are archived controls. This replay measures the selected designs. It cannot establish the search algorithm's advantage or optimality. The [colleague blueprint diagnostics](../lift_scene_20261221/README.md) used different machines and tracked a different set of blocks.

## Transport and bridge failures

**Transport L2** had five wheels. Its ballast reached a maximum horizontal distance of 3.56 m at 7.84 s and finished 1.97 m from the origin. The [scorer](../../baseline/BuildArena/analyze/sim_transport.py) requires more than 10 m. Its maximum tracked height changed from 7.30 m to 4.99 m between runs. No Transport trace approached the ceiling. With one pair per setting we cannot assign the differences to scene conditions or run-to-run variation. L1 measures a machine block, while L2 and L3 measure the ballast.

**Support** needs at least 2.00 seconds credited at or above 4 m, with a legal initial height. All three started below 20 m. The [scorer](../../baseline/BuildArena/analyze/sim_support.py) sums qualifying sample intervals. A bridge can pass and then give way.

| Span | First recorded height | First below 4 m | Height at 2 s | Total credited | Load at first crossing | Score |
|---|---:|---:|---:|---:|---:|---:|
| [5 m](../../outputs/fast/all1/007/receipt.json) | 12.02 m | 9.00 s | 5.81 m | 8.92 s | 852.17 | 852.17 |
| [10 m](../../outputs/fast/all1/retries/008_2/receipt.json) | 15.52 m | 1.04 s | −0.05 m | 0.96 s | 58.82 | 0.00 |
| [20 m](../../outputs/fast/all1/009/receipt.json) | 17.52 m | 1.08 s | 1.91 m | 1.20 s | 62.81 | 0.00 |

The original [10 m attempt](../../outputs/fast/all1/008/receipt.json) had incomplete telemetry. Only the complete retry contributes a score. On the 20 m bridge, the ballast briefly rose back above 4 m at 2.28 s and fell below again at 2.48 s. That explains the improvement from 1.00 to 1.20 s despite an identical first crossing at 1.08 s. Both scores were zero.

## Implications for the next search

* Re-evaluate the other four fast-search flights with ceiling reversals in Barren Expanse before ranking the six affected designs. Use the full 30-second peak for final selection. Repeat promising flights to measure variability.
* For the longer bridges, prioritize direct bracing under the loaded center rows and a shorter drop to the deck. The [previous 101-part 20 m bridge](../support_20261221/README.md) held for 5.84 s and scored 545.19. It provides a useful control for testing these changes.
* For Transport L2, inspect how the cargo stays on the chassis and how straight the vehicle travels under load. Compare repeated maximum ballast distances against the L3 control.

## Checks

The nine prepared machine exports matched their archived counterparts byte for byte after restoring the earlier telemetry IDs. Tracking seeds, tracked IDs, control and mass IDs, part counts and durations matched. The nine current and seven earlier scored raw files and scoring CSVs passed their hash checks. Re-extracting each raw log reconstructed every scoring CSV row. Independent calculations from those rows and the recorded force and mass confirmed all 16 scores.

The nine saved preflight records passed the scene, machine, cannon, simulation speed, physics clock and modifier checks. The three installed Support levels matched the supplied assets and their observed platform coordinates. The older scene assignments rely on archived configuration. The local game build differs from the [paper build recorded in the environment audit](../environment_audit_20261221/README.md) (1.75-23370). This was an offline analysis of the user's completed run.
