# BesiegeField Free Build study, 24 December 2026

**Four of five previously unsolved settings produced an eligible native win.** All runs below used the Windows Level Editor with Free Build enabled, speed 100% and a 0.01 s fixed step. The original assets, native win conditions and control timelines were preserved. The first eligible win retired that setting. This is a feasibility result on familiar tasks, with no repeatability or SOTA claim. The settings differ from the supplied level defaults and the reference game build.

[Four winning machines and proofs](verified_machines.zip) · [All measured trials](measurements.csv) · [Eligible wins](wins.csv) · [Excluded native events](diagnostic_events.csv) · [Audit](audit.json) · [Reproduction](REPRODUCE.md)

| Setting | Eligible outcome | Parts | How it was found |
|---|---|---:|---|
| [Gearing L1](verified/cogplate_level1/ms0653d83cb75e.bsg) | **Win at 3.39 s** | 26 | A fixed-prior edit, tenth L1 attempt in the search |
| [Delivery L9](verified/delivery_level9/ms2a504f8cdae5.bsg) | **Win at 4.47 s**, 35.1 m displacement | 38 | Fifth independent refinement |
| [Fetch L1](verified/fetch_level1/ms21148ee7fca9.bsg) | **Win at 21.54 s**, 7.042 m vertical rise | 40 | Second independent refinement |
| [Fly L2](verified/fly_level2/ms51b541ff9178.bsg) | **Win at 8.05 s**, 171.39 m peak | 27 | Tenth independent refinement |
| Gearing L0 | No eligible win | 18 | All accepted upward-facing tabletop pairs under both placements |

The [four proofs](verified/index.json) identify the source trial, game version, native event tick, original blueprint and telemetry hashes. The winning designs passed the supplied validator, matched the supplied exporter's placement and kept all local transforms. The copies retain the original capture tokens. The [open list](remaining.json) excludes these settings and the previously solved Fly L1.

## What produced the three later wins

The [independent extension](extension.json) used a frozen bank of 120 validated geometries per task, split across three structural variants. Each step fit its own kernel regression model to that setting's 40 A–D trials and earlier extension measurements, then selected a new design using predicted progress, uncertainty, a structural prior and fixed operator coverage. Neither E qualification nor the final audit supplied fitting labels. All 17 decisions replayed. This run combined new machine families and a different selector. A comparison separating those effects would require a fresh controlled study.

- **Delivery.** The [winning vehicle](verified/delivery_level9/program.json) had three axles, an asymmetric five-versus-four wheel stack on the middle and rear axles, a six-versus-five front stack and a wide wooden pusher. It reached the target with 35.1 m displacement. A failed A-stage design recorded 157.3 m. The new objective favors an ordered turn and a closing distance to the goal.
- **Fetch.** The [winning crane](verified/fetch_level1/program.json) used a nine-unit boom, twin winches, a rear counterweight above the axle and six wheel layers. The ball rose from 3.60 to 10.64 m and entered the trigger. The benchmark's 7.1 m raw score is endpoint displacement. An earlier C-stage trial came within about 9 mm by the geometric proxy. A and C had nominated the same near-miss design. The extra clearance and stiffness banks were skipped when the refinement won.
- **Fly.** The [winning aircraft](verified/fly_level2/program.json) used two levels of rotors, a central upper rotor, a lower ballast and a pair of wings. It entered the target about 6.10 m from the vertical centerline. Another design reached 268.52 m and missed the target box by 3.47 m at closest approach. The extra flight trim bank was skipped after the win.

## Accounting

The 285 completed native trials comprise 20 ground controls, 27 eligible mechanism probes, 202 frozen search trials, 17 independent refinement trials, 10 further L0 pairs and 9 explicitly excluded diagnostics. Four eligible wins and two diagnostic wins were recorded. No trial from the older bounded attempt is included. The [per-phase summary](summary.csv) lists raw peaks and the closest approaches. Pool size, simulated trials and unique layouts measure different things.

## Placement and Free Build

The five control machines were earlier unsuccessful designs. Each ran twice after an unchanged import and twice after the native **Set Machine on Ground** action. Order alternated between ABBA and BAAB. I checked the exported program, transforms and Lua schedule, allowing only new IDs for recording. All 20 trials used Free Build. There were zero native wins. With two repetitions per condition these are descriptive checks.

| Level | Best unchanged import | Best after ground tool | What changed |
|---|---:|---:|---|
| Gearing L0 | 2.14° | 5.91° | The first half-second drop shrank from 0.572 to 0.058 m. The motor completed about 6.7 turns either way. |
| Gearing L1 | 97.94° | 198.47° | The early drop fell from 0.572 to 0.040 m on average. The closest estimated pole gap fell from 0.90 to 0.37 m. |
| Fetch L1 | 5.746 m of rise | 0 m of rise | Initial root Y changed from 20.55 to 0.98 m, underneath the 14.60 m platform. |
| Fly L2 | 118.66 m | 99.98 m | Neither reached the 140 m bottom of the target. |
| Delivery L9 | 22.3% route progress | 75.2% route progress | The largest endpoint displacement was 106.4 m, on a failed trajectory. |

Angles are absolute net target rotation relative to the board from 0.12 s. They explain the mechanism. Only a native win qualifies. Route progress is a continuous measure based on ordered waypoints. Distances to triggers are geometric estimates from sampled frames. Trigger collision depends on the game.

### How the setup was checked

- Every [authored BesiegeField level](levels.csv) uses the start command and has disabled bounds set to false and unlocked. The Windows editor was set to **Free Build on** under the user's protocol. The harness checks the toolbar after loading and validates a stored start screenshot. This setting is separate from automatic grounding. The 30-level audit was static. Only the five open settings ran.
- The reference plugin calls the machine ground-placement operation before starting. The Windows control used the editor toolbar. These operations can differ across game builds. The [plugin audit](../gearing_diagnosis_20261223/check_runner.ps1) and [initial diagnosis](../gearing_diagnosis_20261223/README.md) document the comparison. The local menu and world files stayed unchanged. Controls were mapped to the installed bindings with original event timings.
- The Fetch deck test put the same crane at root Y 15.60 m without changing its local design. Both diagnostic trials began on the platform but missed the ball. The search retained the supplied export with no ground-button action on Fetch. For flat levels the tool remained on. This is a protocol choice for a known physical support surface. It does not establish a universal advantage from pressing the button.
- The earlier bounded `g0` attempt had 12 scored trials, an unstarted rejection, a zero-tick timeout and an interrupted trial. Those data do not enter the Free Build study. The main study and extension encountered two blank prelaunch screenshots and two missing toolbar icons before a click. The import was repeated with a fresh token after verifying the trial had no charge. No interrupted preflight supplied a label.

### Why high proxy scores can mislead

- The two accepted Gearing boards use different native targets. L0 requires block 41 to enter the trigger. L1 accepts any entrant. The result log gives the win tick, not the identity of the entrant. A larger rotation by itself is insufficient on either level.
- The L0 scan considered every unordered pair of distinct upward-facing wooden tabletop sites. There are 23 available sites and 253 pairs. The upstream overlap check rejected 242. The 11 accepted layouts all ran. The largest absolute target rotation was 10.16°. These counts cover this representation, not every possible game construction.
- Four L0 contact diagnostics deliberately examined rejected proposals in a separate ledger. Two spun the target through more than three full turns with zero native wins. The analogous L1 diagnostic won at tick 72 but failed the overlap check on blocks 16 and 23. It was ineligible. Neither the controller nor the promotion procedure used these data.
- The [automatic centering audit](gear_autofit.csv) compared 108 proposed exports. All 15 L0 entries had the same horizontal position. On L1, 46 of 93 exports differed from the pinned board by 0.25 m in one axis. The eligible L1 winner has exactly the upstream position and local transforms. The extra L1 coordinate experiments were skipped under the retirement rule.
- A Fetch control moved the payload by 6.7 m with under 1 cm of lift. The new feedback checks vertical rise, distance to the exit, hand clearance and late proximity. Delivery uses ordered progress and gate distance. Fly uses distance to the actual trigger and drift at closest approach. Gearing considers the pole envelope, motion of the board and agreement of the pole and target. The [method](../../method.md) gives the equations.

### Complete L0 placement comparison

The [matched table](paired_gears.csv) includes each of the 11 accepted layouts once, averaging the two trials per condition for the original paired reference. Across layouts, grounding increased the median absolute target turn from 1.91° to 5.36°. It increased rotation on 10 of the 11 layouts. The maximum net rotation was 6.16° without grounding and 10.16° with it. Neither condition won. The ten additional machine pairs ran in different batches. This closes the missing-condition check but does not control all variability from trial order.

## Gearing L0 explains the difference between a working mechanism and a benchmark win

I compared two local layouts under two starting positions, with Free Build and the ground action fixed. The L0 trigger requires the pole to enter a small region. The exporter centers the full bounding geometry, which puts the starting block at X and Z −0.75 m. The coordinate test centered the starting block on the origin by moving the whole machine +0.75 m on each horizontal axis. The local transforms and controls matched in each pair.

| Two extra gear placements | Supplied export | Centered root |
|---|---:|---:|
| Accepted control | 5.91°, loss | 5.74°, loss |
| Meshing pair rejected for overlap | 1,211.07°, loss | **Win at tick 54**, 129.23° |

[Matched receipts and blueprints](origin_controls.csv) show the differences. Native wins terminate the capture, so angles cover different durations. The centered meshing case is a positive control for the trigger. Both its placement and validation status preclude a benchmark claim. One observation per new condition is enough to show a win can occur, and cannot estimate a reliable win rate.

## A–E and the RSI claim

The frozen study ran 202 physics starts and 51 decisions. The prior pilot's 46 recorded Gearing attempts and the controls are outside that total. All seven waves replayed from the ledger. The [wave counts](waves.csv), [policy choices](policy_choices.csv) and [promotion record](promotion.json) show how the controller selected designs.

| Stage | Starts | Native wins | Interpretation |
|---|---:|---:|---|
| A | 58 | 1 | Fixed ranking and exploration. A selected the Gearing L1 winner. |
| B | 24 | 0 | Learned outcome prediction. |
| C | 24 | 0 | Learned edits conditional on parent motion. The best Fetch development case was also the static ranking's choice. |
| D | 24 | 0 | Combined predicted gain and uncertainty over edit types. |
| E1 | 24 | 0 | Changing the weight on atypical outcomes from 0 to 3 changed 0 of 6 choices against U0. |
| E2 | 24 | 0 | Increasing exploration from 0.3 to 0.9 changed 3 of 6 choices against U0. The disabled control and direct tuning made the same proposal. |
| Audit | 24 | 0 | The remaining three settings supplied two fresh groups apiece. No policy had a win advantage. |

**The original updater U0 was retained.** E2 gained 0.0111 mean shaping points against U0 on the E2 comparisons. In the final six audit groups, U2, the disabled control and the direct tuning baseline each gained 0.1054 mean shaping points against A. The larger value is from a different comparison set and baseline. Neither is evidence of a native win improvement from recursion. The achieved Gearing win supports the search space and the fixed ranking on that trial. The study does not isolate any one change as the sole cause.

### Eligible Gearing L1 machine

[Blueprint](verified/cogplate_level1/ms0653d83cb75e.bsg) · [Program](verified/cogplate_level1/program.json) · [Proof](verified/cogplate_level1/proof.json) · [Native event](../../outputs/fast/free2/captures/ms0653d83cb75e/events.jsonl)

The 26-block machine added six medium cogs on tabletop (X,Z) sites (−3,0), (−3,2), (−1,−3), (−1,−1), (−1,1), (−1,3). The edit moved two cogs from (1,−3) and (1,−1) to (−3,0) and (−3,2). The supplied board and rigid transforms passed validation. The native event occurred at tick 339 of a 400-tick horizon with about 118.9° net target rotation. The level accepts any entrant. The data do not identify which collider entered or establish sustained torque transmission. The first-win rule retired it immediately without a repeat.

## Recommendation

Keep the original updater and end repeated tuning on these layouts. The strongest evidence is four new eligible machine designs in the local Free Build condition. The independent extension used three new design families and extra selection trials, so its wins cannot be attributed to recursion. The evaluation procedure and placement tests are reproducible. Generalization, cross-version equivalence and statistical superiority over a paper or a collaborator remain unmeasured.

The remaining question on Gearing L0 is the benchmark contract. Check the reference game's centering behavior and the intended gear-overlap rule against the author-provided environment. Keep any centering fix or alternative collision test in a named separate condition unless the reference protocol supports it. Preserve the existing failures and exclude the shifted positive control from benchmark totals.
