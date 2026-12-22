# Why the recent Support bridges scored zero

21 December 2026 · Offline audit of the saved 20 m trials and the figures in IMG_5808.PNG

**The middle of each new bridge gave way under the cargo.** The outside rows remained on the banks. The earlier three-row bridge passed with the same saved level, placement routine, mass schedule and scorer. The evidence points first to how the deck carries the impact. We cannot establish the first joint to break or the colleague's runtime settings from stills.

| 20 m trial | Parts | Initial cargo height | First below 4 m | Cargo height at 2 s | Credited hold | Score |
|---|---:|---:|---:|---:|---:|---:|
| [Harp, sh0](../../outputs/fast/r1/sh0/receipt.json) | 375 | 17.50 m | 1.08 s | 0.98 m | 1.00 s | 0 |
| [Fan, sh1](../../outputs/fast/r1/sh1/receipt.json) | 398 | 18.50 m | 1.12 s | 0.88 m | 1.04 s | 0 |
| [Earlier three-row bridge](../../outputs/buildarena_observer/rsi/m/ls30/sh_e542d57a/design_02/report.md) | 101 | 14.02 m | 5.92 s | 6.74 m | 5.84 s | 545.19 |

The [local scorer](../../baseline/BuildArena/analyze/sim_support.py) requires an initial height at most 20 m and at least two seconds credited at or above 4 m. It sums intervals ending above the threshold. With 0.04 s samples and no recovery, the first sample and the interval ending below 4 m account for the 0.08 s difference between crossing time and hold time. Passing bridges can still collapse later. The mass at the first crossing gives the score for a passing bridge that drops. The earlier bridge did eventually drop.

## Where the force went

| Harp before loading | Harp after loading | Earlier passing design before loading |
|---|---|---|
| ![Harp with two banks of stays](../fast_trials_20261217/sh0_before_isometric.png) | ![Broken middle rows between intact edges](../fast_trials_20261217/sh0_after_top.png) | ![Short posts and diagonals under the three loaded rows](../../outputs/buildarena_observer/rsi/m/ls30/sh_e542d57a/design_02/captures/ade14a30r3/before_isometric.png) |

* Both [saved designs](../../outputs/fast/r1/plan.json) have nine deck rows. In [support_program](../../code/scripts/mechanism_search.py#L177), width 4 and three reinforced lanes per side put the towers and stays at lateral positions ±2, ±3 and ±4. The ties across the width end at ±4. Across 120 and 137 braces, none terminate on rows −1, 0 or +1 under the cargo. The wood still connects these rows. A tie spanning them does not supply a direct attachment there. The [fan after loading](../fast_trials_20261217/sh1_after_isometric.png) shows the same separation.
* The [earlier bridge](../../outputs/buildarena_observer/rsi/m/ls30/sh_e542d57a/design_02/revisions/r03/design.json) has a post beneath each of its three deck rows and diagonal braces toward both banks. The [ranking formula](../../code/scripts/mechanism_search.py#L149) rewards stiff side stays and estimates how well the load spreads using row spacing. It never checks for an actual brace connection from the loaded rows to the supports.
* The [placement routine](../../baseline/BuildArena/simulation/simulation_support.py#L74) adds the cargo three units above the highest block center. On the harp and fan, the cargo starts 11 and 12 units above the center of the flat deck. On the earlier bridge the raised center is just three units below the initial cargo center. Over the first 1.2 s, the fastest measured downward speeds between adjacent samples were 26.25, 28.00 and 19.25 m/s respectively. The extra fall is a plausible contributor. The trials also differ in width, height and bracing, so the individual effects remain unresolved.

## What the screenshot establishes

Only the 20 m panel matches the two recent tests. Its label `S3R4_outrig_h9_dy8` differs from the earlier `s3_harp_h8_st9` label even though both quote 639.6. The new image suggests wide feet, a deep truss and diagonal connections near the center. It cannot identify the actual brace endpoints. Our 375-part entry matched an earlier block count. Both local machines were independently generated. In [the recent batch](../../outputs/fast/r1/status.json), the 5 and 10 m designs were prepared and have no scores.

There is also a measurement question. All three local logs contain identical mass samples at 25 Hz over 17 seconds, reaching 1,500 at 15.5 s. If the cargo never goes below 4 m and starts legally, the local scoring routine uses the maximum logged mass. I tested that branch with synthetic constant heights drawn from the screenshot and the saved mass ramp.

| Gap | Quoted mass | Quoted minimum | Local result if that minimum covers the full ramp |
|---|---:|---:|---:|
| 5 m | 1,301.35 | 4.5 m | 1,500 |
| 10 m | 1,129.01 | 9.3 m | 1,500 with a high-minimum flag |
| 20 m | 639.60 | 11.7 m | 1,500 with a high-minimum flag |

The last column is a scorer check only. The code flags any uninterrupted minimum above 5 m. This automatic flag cannot establish misconduct. On our ramp 639.6 corresponds to about 6.87 s, between samples. The screenshot could show a fixed-load replay of a previously measured capacity, a shorter capture, a different ramp or a minimum over only part of a trial. A trace of time, cargo height and mass through the end of the 20 m run would resolve this comparison without a blueprint. The catapult and Delivery screenshots provide no Support settings.

## Most useful next comparison

Keep the 20 m scene, 375 parts, tower height and placement unchanged. Redirect some existing stays to connect the three middle rows to the reinforced side frames on both halves of the span. Check cargo height at two seconds, first crossing and score against sh0. Then vary the tower height separately. If the setup has changed, replay the 101-part bridge first as a positive control. A pass followed by a later collapse is expected for that design.

## Evidence

The [saved estimator archive](../../outputs/fast/fit1/observations.json) contains 62 positive scores among 135 Support hard observations representing 115 distinct geometries. These include revisions and repeated geometries. They give context only. This is not an estimate of the pass rate for a new design.

[All 425 time points](samples.csv) · [Hashes and scorer checks](evidence.json) · [Original failure analysis](../fast_trials_20261217/results.md) · [Offline audit](audit.py)

From the research directory, run `& .\baseline\BuildArena\.venv\Scripts\python.exe -B reports/support_20261221/audit.py` with the original local archives and BuildArena data cache present. The audit verifies both stored level copies, both campaign source hashes and each prepared blueprint and CSV against its record. The installed level also matched the asset when inspected. These checks do not recover every in-game option. No new simulation or API call was made.
