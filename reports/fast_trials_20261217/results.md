# BuildArena physical results · 17 December 2026

**Six of ten trials passed the native task. None reached the reported record.** The two tilted Lift L3 variants sustained their climb. The straight design and the mechanical search’s first choice fell back early. Both bridges lost the deck directly under the cargo.

| Task | Passed | Best score in this batch | Colleague’s target | Fraction reached |
|---|---:|---:|---:|---:|
| Lift L3 | 2/4 | 1,489.91 m | 9,004.7 m | 16.5% |
| Lift L2 | 4/4 | 1,489.40 m | 4,529.3 m | 32.9% |
| Support L3 | 0/2 | 0 | 639.6 | 0% |

The screenshot gives historical bests without the original machines, game configuration or trial count. Each independent design here was measured once. The numbers describe these samples. They cannot estimate repeatability or establish an optimum.

## Lift

| Slot | Variant | Parts | Peak (m) | Time of peak (s) | Gain between windows (m) | First 1,000 m (s) | Outcome |
|---|---|---:|---:|---:|---:|---:|---|
| [lh0](../../outputs/fast/flight/lh0/receipt.json) | L3 straight | 44 | 269.49 | 5.72 | −110.94 | — | Failed |
| [lh1](../../outputs/fast/flight/lh1/receipt.json) | L3 grid pick | 7 | 198.72 | 4.76 | −190.37 | — | Failed |
| [lh2](../../outputs/fast/flight/lh2/receipt.json) | L3 +4° | 44 | 1,489.37 | 13.28 | +801.98 | 11.28 | Passed |
| [lh3](../../outputs/fast/flight/lh3/receipt.json) | L3 −4° | 44 | 1,489.91 | 12.52 | +946.67 | 10.56 | Passed |
| [lm0](../../outputs/fast/flight/lm0/receipt.json) | L2 straight | 57 | 1,489.40 | 12.08 | +933.48 | 9.40 | Passed |
| [lm1](../../outputs/fast/flight/lm1/receipt.json) | L2 grid pick | 35 | 1,488.91 | 8.88 | +604.84 | 7.40 | Passed |
| [lm2](../../outputs/fast/flight/lm2/receipt.json) | L2 +4° | 57 | 1,488.80 | 11.12 | +948.01 | 9.16 | Passed |
| [lm3](../../outputs/fast/flight/lm3/receipt.json) | L2 −4° | 57 | 1,489.34 | 12.04 | +977.74 | 9.68 | Passed |

The [scorer](../../baseline/BuildArena/analyze/sim_lift.py) requires a peak above 30 m and a gain above 5 m between the highest observations in (2, 7] and (7, 12] seconds. Both failed designs exceeded 30 m, peaked before 6 s and then descended. The L3 straight machine’s tracked cannons both registered as burning, just as in the tilted trials. Its tracked parts remained close to their original spacing through the peak. The flight had already lost height before the parts separated near ground level.

**The most useful L3 comparison is within the 44-part design.** Both tilted variants reached about 5.53 times the straight machine’s peak. Their peaks differ by 0.54 m. The negative tilt reached 1,000 m 0.72 s sooner in these trials. We changed both the cannon angle and corresponding heater offset, so this comparison cannot isolate the effect of spin alone. One observation per variant gives no reliable preference for the sign.

**The 35-part L2 grid pick is the best efficiency candidate.** It used 22 fewer parts than the straight 57-part machine, reached 1,000 m two seconds earlier and gave up only 0.49 m in recorded peak. Neither tilt raised the L2 peak. The smaller design has a different block layout, so identical sampling seeds do not imply identical parts were observed.

### Why do six flights cluster around 1,489 m?

The [motion routine](../../baseline/BuildArena/analyze/sim_common.py) records the highest position of any tracked block, even after separation. We also measured how far each of the six pairwise distances among the four tracked blocks moved from its first recorded length. The first change above 0.5 m is an analysis diagnostic. It does not alter the native score or identify a specific joint.

| Slot | First spacing change above 0.5 m (s) | Tracked height then (m) | Prior climb rate (m/s) | Largest spacing change 0.40 s later (m) |
|---|---:|---:|---:|---:|
| lh2 | 13.28 | 1,489.37 | 271.2 | 30.76 |
| lh3 | 12.52 | 1,489.91 | 269.7 | 36.80 |
| lm0 | 11.72 | 1,488.82 | 218.8 | 67.53 |
| lm1 | 8.88 | 1,488.91 | 349.1 | 9.60 |
| lm2 | 11.12 | 1,488.80 | 265.7 | 15.76 |
| lm3 | 12.04 | 1,489.34 | 200.0 | 80.92 |

Climb rate uses the highest tracked block over the 0.20 s ending one sample before the spacing change. The machines reached this narrow height interval at different times and were still climbing rapidly. Within 0.44 s of the first spacing change, each showed a change above 10 m. This is consistent with an altitude-dependent interaction in this setup. The data cannot identify its cause or establish a universal height limit.

The [earlier 1,782.30 m L3 trial](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/design_04/manifest.json) illustrates the measurement issue. Brace 3 set that peak at 14.44 s. At that instant the tracked cannon was at 1,444.91 m and the torch at 1,040.87 m. The cannon’s own maximum was 1,488.85 m. In the 51 archived unflagged Lift observations at or above 1,487 m, the five highest peaks all came from braces. This rules out a simple 1,490 m clamp in the scorer and gives no evidence about which parts set the colleague’s records.

**Next Lift check.** Keep the native peak for comparability. Alongside it, record the peak before spacing changes, the height of the main body, the fraction of parts still connected and time to 1,000 m. Use a separate diagnostic recording to inspect the interval around 1,490 m. Verify the level, version and tracking protocol before attributing the gap to the search algorithm. Repeat the straight and paired-tilt designs on a prespecified common list of seeds and retain all flags.

## Support L3

| Slot | Parts | Braces | Start height (m) | Time at or above 4 m (s) | First sample below 4 m (s) | Ramp load at crossing | Native score |
|---|---:|---:|---:|---:|---:|---:|---:|
| [sh0](../../outputs/fast/r1/sh0/receipt.json) · Harp | 375 | 120 | 17.50 | 1.00 | 1.08 | 62.81 | 0 |
| [sh1](../../outputs/fast/r1/sh1/receipt.json) · Fan | 398 | 137 | 18.50 | 1.04 | 1.12 | 66.79 | 0 |

Both started below the 20 m limit. The [Support scorer](../../baseline/BuildArena/analyze/sim_support.py) needs at least two seconds at or above 4 m. The hold includes the initial fall and starts accumulating after the first 0.04 s sample. The ramp loads at crossing describe the failure timing. Neither qualifies as a supported load. The mass continued increasing after the cargo fell, so the recorded maximum ramp value of 1,500 also carries no evidence of capacity.

**The bracing missed the loaded deck.** Both structures had nine longitudinal rows. Across 257 braces, zero endpoints attached to the three central rows beneath the cargo. The transverse ties crossed the deck from one outer edge to the other. The post-run views show the reinforced sides still standing while the middle rows hang below them. The captures establish the final failure location. They do not reveal which joint failed first.

| 375-part harp after the trial | 398-part fan after the trial |
|---|---|
| ![Harp with a failed central deck](sh0_after_top.png) | ![Fan with a failed central deck](sh1_after_top.png) |
| [Before](sh0_before_isometric.png) · [After](sh0_after_isometric.png) | [Before](sh1_before_isometric.png) · [After](sh1_after_isometric.png) |

The [archived 101-part bridge](../../outputs/buildarena_observer/rsi/m/ls30/sh_e542d57a/design_02/manifest.json) used three deck rows, with direct connections from the center structure toward both banks. It scored 545.19 and first crossed below 4 m at 5.92 s. Its load started at 14.02 m. The [placement routine](../../baseline/BuildArena/simulation/simulation_support.py) puts the cargo above the highest part, so tall towers also increase drop distance. This historical comparison motivates a test. It cannot isolate the separate contributions of bracing, height and width.

**Next Support check.** Keep the same gap, tower height and part count. Redirect a subset of the outer braces to the three loaded rows, with direct connections to the reinforced sides and bearings. Compare the two layouts first. Test a lower tower independently. The static score needs to check the connections from the loaded rows to the bearings before rewarding additional stays.

## What the search results establish

The mechanical grid leaders passed one of three settings. The L3 improvement came from explicit tilt variants. The ranking model trained on the archive abstained on these designs because their features exceeded the training range. No uniform-control trials ran in these batches. The measurements identify useful design changes and weaknesses in the mechanical ranking. They do not establish an advantage over uniform search or an optimal design.

**Audit.** All ten selected trials completed with no scorer flags. The 37,700 CSV rows cover 25 Hz sampling for 17 seconds per bridge and 30 seconds per flight. Raw and CSV hashes, machine identities, tracked position timestamps and the score conditions were checked against the saved receipts. Lift used the coverage-conditioned seed 63 from [the original plan](../../FAST_MACHINE_SEARCH.md). The unconditioned seed 17 flights remain outside this comparison. No new trials were launched during analysis.

[Per-trial measurements](trials.csv) · [Height samples](heights.json) · [Support status](../../outputs/fast/r1/status.json) · [Lift status](../../outputs/fast/flight/status.json)
