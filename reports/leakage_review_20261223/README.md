# What the machine search results establish

**Leakage and reuse audit · 23 December 2026 · through 12:14 SGT**

The current Search campaign optimizes familiar tasks. It uses earlier outcomes, tuned mechanisms and, in some batches, exact machines from other levels. The earlier skill campaigns also put same-task guidance into builder prompts. These are useful results for engineering and reuse. They do not establish independent first attempts, unseen-task transfer, general superiority to Sol or recursive self-improvement.

I checked **991 scored discovery runs** across 139 plans, covering all 9 BuildArena and 30 BesiegeField settings. I also reran the earlier audit from the original 883 requests and inspected other campaigns separately. The snapshot excludes pending work, the diagnostic queue, bridge checks, sustained-drive diagnostics, the Sol replay group and confirmation runs. The live campaign continued independently.

[Run-level evidence](snapshot/runs.csv) · [Best scores and their sources](snapshot/peaks.csv) · [Sol exposure by revision](snapshot/sol_outcomes.csv) · [Summary](snapshot/summary.json) · [Source checks](snapshot/sources.json) · [Sensitivity checks](snapshot/sensitivity.json)

## The three datasets

The Search discussion proposed 60 development, 20 qualification and 20 final challenges as an illustrative starting point. Those numbers were never a completed inventory. The [roadmap](../search_plan_20261222/roadmap.md) and [earlier protocol](../task_leakage_20261222/README.md) apply the split to the entire solver, including its prompts, examples, search code and learned assets.

| Group | Permitted use | Evidence in the campaign |
|---|---|---|
| Development | Inspect outcomes, fit models, tune designs and change strategy | All 39 official settings have been explored |
| Qualification | Evaluate frozen proposals on fresh, related-task groups and decide which policy to promote | No independent group identified |
| Sealed final test | Evaluate once after freezing all choices and resetting task memory | No sealed evaluation identified |

**Search is following the development part only.** The [active protocol](../overnight_20261222/protocol.md) explicitly disclaims a blind split. I found no split assignment in the 139 contributing plans or their request headers, and no enforced task partition on the inspected generation paths. Settings already visible to the solver and researcher cannot become a blind final test by changing seeds, clearing chat history or renaming the levels. Since no sealed set was used here, there is no evidence of a breach of a sealed set.

## How earlier answers enter the current search

### BesiegeField

**Documented transfers.** For 58 runs I verified the hash of the stated source receipt, that it was scored earlier, and that its ordered construction program was identical to the new one. Twelve distinct programs account for these 58 launches.

| Batch | Source | Target | Exact reruns |
|---|---|---|---:|
| [aim1](../../outputs/fast/field/aim1__catapult_level8/plan.json) | Catapult L1 | Catapult L2–11 | 30 |
| [roads2](../../outputs/fast/field/roads2__delivery_level1/plan.json) | Delivery L3 | Delivery L1, L2, L4 and L8 | 28 |

The [launcher selection code](../../code/scripts/field_release.py) ranks recorded flights by range or proximity and returns the selected parent's program. This tests whether known machines work elsewhere. It is direct reuse across levels, distinct from a prompt revealing the answer to the identical task. At least one best-scoring run on each of 12 levels came from these batches. The three additional native-win levels that depend on them are Catapult L8, L9 and L11. [Trajectory checks](../overnight_20261222/rings.csv) also raise doubts about physical ring completion on L9 and L11.

| Descriptive recalculation | Search better | Sol better | Ties | Levels with in-game wins, Search / Sol |
|---|---:|---:|---:|---:|
| All discovery scores | 20 | 7 | 3 | 12 / 9 |
| Omit only the 58 documented Search transfers | 11 | 16 | 3 | 9 / 9 |
| Keep all Search runs, omit only Sol revisions already exposed to same-task skills | 20 | 7 | 3 | 12 / 7 |

Each row recomputes the best score per level, minimizing final separation on Catapult L8–11. Only 19 levels can register wins. The two exclusions are separate sensitivity checks. They change the available attempts, leave other dependencies intact and cannot estimate the causal effect of memory. The remaining designs were also tuned. The original Sol archive used five samples per level with repairs.

**Same-level feedback.** The [Delivery L4 selection record](../../outputs/fast/field/hill1__delivery_level4/screen.json) explicitly uses a previous near miss. The [Catapult L1 refinement](../../outputs/fast/field/pivot1__catapult_level1/screen.json) adjusts the release after measured throws. Overall, 321 scored candidates belonged to batches whose saved context listed prior target histories. A history entry shows availability. It does not establish that every item influenced selection.

**Archive matches.** Of 526 discovery runs, four exactly matched a scored ordered program in the checked older archives. All four failed to register wins. Five matched an archived structural signature. Within the current campaign, nine programs matched an earlier scored run on the same level and 179 matched one on a different level. These counts can overlap. Some shared programs were planned in parallel or generated from common templates. Only the documented parent links above support the stronger conclusion of deliberate program transfer.

### Learning from previous labels

| Comparison | Earlier data available to the learned arm | Scored runs across both arms | Exact training shape matches |
|---|---|---:|---:|
| [n4 Movement](../../outputs/fast/n4/train.json) | 80 Sol measurements and 8 local diagnostics on L1–4 | 64 | 0 |
| [Expanded Movement](../../outputs/fast/field/roadlearn__car_level3/screen.json) | 64 earlier n4 measurements on L1–4 | 64 | 0 |
| [n6 Lift](../../outputs/fast/n6/lift_fit.json) | 21 earlier L3 measurements, 16 distinct shapes | 32 | 0 |
| [n6 Support](../../outputs/fast/n6/support_fit.json) | 42 earlier L3 measurements, 37 distinct shapes | 32 | 0 |

All 192 scored candidates passed the corresponding exact training-geometry check. The learned arms still had labels from the same levels. The mechanical arms used fixed ranking rules. The [Movement code](../../code/scripts/movement_study.py) uses task-specific features in fitting. Of the 80 Sol labels, 44 came from revisions exposed to a same-task skill at or before that revision, and five reproduced their skill source's program. This is an indirect path from prior memory to the learned ranking. It does not mean a prompt supplied those five programs to the current search.

The [teacher experiment](../../code/scripts/teacher_screen.py) also separated the exact training and evaluation shapes in all four comparisons. It reused Lift L3 and Support L3. It measures ranking on different machines for familiar problems. The comparison pool came from other selection policies, including a learned one.

### BuildArena

Of 465 discovery launches, 268 were in guided engineering group n7. **Eight of nine settings obtained their best eligible scores exclusively in n7.** Support L3 also reached the cap under the original mechanical ranking on the expanded grid. The guided Lift L3 record used [eight earlier microh receipts](../../outputs/fast/n7/spacerh/origin.json). The Lift L2 series drew on [earlier engine trials](../../outputs/fast/n7/radialm/origin.json). The [Support L2 plan](../../outputs/fast/n7/scaledm/origin.json) adapted an L3 truss. These are real physics measurements of selected designs.

One ineligible Lift L3 candidate matched an archived pose from the older observation file. No eligible peak matched a pose in the 408 archived Lift and Support records, 43 constructed Sol controls or two supplied colleague Lift blueprints. The [earlier design guide](../../FAST_MACHINE_SEARCH.md) and [planning audit](../search_plan_20261222/README.md) document the use of target sizes and selected templates. Structural differences do not remove that prior knowledge. Within discovery runs 33 poses repeated on the same setting, including overlap between comparison arms. The recorded design may be identical even when two launches have different outcomes.

## Earlier campaigns

I reran the [original checker](../task_leakage_20261222/audit.py), verified the selected skill versions and their source repairs against the archived requests, and matched every row of the [previous index](../task_leakage_20261222/requests.csv). Same task means the same BuildArena family and difficulty or the same BesiegeField level. The exposure column includes earlier requests in the same design episode. An exact match uses comparable source and output commands.

| Campaign | Stage | Direct same-task guidance | Exposed by then | Exact source matches among comparable direct exposures |
|---|---|---:|---:|---:|
| BuildArena L3 skill runs | Initial | 54/55 | 54/55 | 2/44 |
| BuildArena L3 skill runs | Repair | 25/38 | 38/38 | 2/24 |
| BesiegeField Sol online | Initial | 53/150 | 53/150 | 9/53 |
| BesiegeField Sol online | Repair | 60/378 | 141/378 | 8/60 |
| BesiegeField RSI | Initial | 0/66 | 0/66 | — |
| BesiegeField RSI | Repair | 0/196 | 0/196 | — |

**192 of 883 requests directly received same-task guidance.** Counting exposure earlier in the episode gives 286. There were 21 matching outputs among 181 comparable directly exposed requests. Exposure is verifiable. Whether the skill caused the match is not observable. For example, the [BuildArena Lift request for design 09](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/design_09/initial_generation/request.json) used skill S029 v1 from [design 03 revision 2](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/design_03/revisions/r02/design.json), and reproduced its normalized commands. BesiegeField Car L2 jobs 02_02 and 02_03 reproduced the source behind S005 v1.

- **Sol online comparator.** Of 410 scored revisions, 172 had current or earlier same-task exposure. Movement L5 and Delivery L8 had native wins only in exposed episodes. The other seven winning levels had at least one win before such exposure. Excluding rows cannot undo prior model tuning.
- **BesiegeField RSI.** No direct same-level skill was found. The 66 initial proposals covered three familiar levels, and 18 matched earlier same-level programs. Parent and challenger runs shared conditions. This gives no clean generalisation result.
- **BuildArena GPT-only comparator.** Its 45 final designs are separate from the L3 skill campaign. Forty had fresh generation and five Lift L3 designs reused initial seeds. The 92 accessible initial and repair requests in these folders lacked the specific prior-skill marker. The [Sol replay](../../outputs/fast/n8/lift_hard/plan.json) is a control. The original shared seed-generation prompts are outside that marker count.
- **BesiegeField repair and Astra.** Both 45-case JEV comparisons used known starting programs from the same two earlier Sol campaigns. This is appropriate for paired repair tests. The [Astra batch](../../outputs/bf_astra_first_batch/manifest.json) had 80 request records with empty retrieved-skill lists. A marker check cannot establish a fresh task.
- **Earlier MCTS.** The [campaign configuration](../../outputs/mcts/l3_20261211_124238_fc96/campaign.json) separates L1/L2 development from L3 evaluation. All 30 selection records name L1 or L2. The [events](../../outputs/mcts/l3_20261211_124238_fc96/events.jsonl) identify four development and ten evaluation trials imported from the previous campaign. This is a partial separation with reused trials. There is no separate sealed third group here. The [all1 run](../all1_20261222/README.md) likewise replayed nine selected designs.

## Why Support stops at 1,500

The [task description](../../baseline/BuildArena/levels.yaml) calls for increasing load until failure. The upstream [Support runner](https://github.com/AI4Science-WestlakeU/BuildArena/blob/main/simulation/simulation_support.py#L78-L97) enables changing mass and runs for 17 seconds. The [load generator](https://github.com/AI4Science-WestlakeU/BuildArena/blob/main/spatial/build.py#L1243-L1279) caps mass at 1,500 after a 15-second ramp with a 0.5-second offset. The [analyzer](https://github.com/AI4Science-WestlakeU/BuildArena/blob/main/analyze/sim_support.py#L210-L235) uses the recorded load at or before the first drop below height 4, or the maximum if the cargo stays up, subject to its passing rules. I checked the local code and the upstream implementation.

All eight eligible 1,500 discovery runs dropped below the height threshold during the test. For example, [Support L2](../../outputs/fast/n7/scaledm/sm0/receipt.json) recorded 16.16 seconds above threshold and a minimum height of 1.14. A separate L3 tower design held throughout one of its [three confirmation runs](../overnight_20261222/confirmations.csv). A capped score cannot rank the strength of bridges beyond 1,500. Report full-duration survival and repeat counts alongside the score.

## What to do next

1. Retain these measurements as familiar-task development data. Keep known-machine transfer, guided engineering, within-episode repair and independent generation in separate result columns.
2. Create new validated challenge groups before generating answers. Group clones, related layouts, revisions, descendants, memories and derived weights by shared origin. A changed seed alone is insufficient. Include cases where the old solution fails, such as asymmetric bridge banks or reversed routes.
3. Use an isolated evaluator and a fresh solver context. Allow only the current task, frozen approved assets and feedback from the current episode. Block historical design files, earlier chats and other episodes. Log the actual requests, retrieval sources, task group, policy identity and budget. Exclude assets with unknown ancestry from blind evaluation.
4. Compare the memory-free solver, frozen development-trained solver and direct retrieval baseline with identical simulation budgets. Use fresh qualification groups for promotion. Freeze everything before the sealed test and retire any task that influences another change. Publish custom tasks separately from official development scores.

## Reproduction and limits

From the nested research directory, with the existing BuildArena Python environment, use a new output directory for each reproduction.

```powershell
$python = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$folder = 'reports/leakage_review_20261223'
& $python -B "$folder/audit.py" "$folder/recheck" --through 2026-12-23T04:14:00+00:00
& $python -B "$folder/sources.py"
& $python -B "$folder/sensitivity.py" "$folder/recheck"
```

The scripts read the archive without launching Besiege or contacting a model. The [plan index](snapshot/plans.csv) and [run table](snapshot/runs.csv) include hashes. A changed upstream file can alter or invalidate a rerun. Results reflect scored receipts through the cutoff. Later confirmations and future campaigns need a new audit.

BuildArena geometry uses normalized part types, relative positions, orientations and connector endpoints. It ignores names, controls and block order and rounds geometry to four decimals. BesiegeField compares both normalized attachment structure and full ordered program JSON. Program equality does not imply identical physics or intent. The earlier prompt check strips explanatory metadata from BuildArena commands. Approximate copies, source code tuned by prior reasoning, inaccessible memory and model pretraining cannot be ruled out. Earlier campaigns outside the named files remain unaudited. A missing split marker alone would be insufficient evidence. The campaign’s own protocol, the training files and direct parent links establish the result together.
