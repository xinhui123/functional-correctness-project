# Searching for a working machine under a physics budget

**Recommendation.** Use a shared beam search over mechanical edits, with separate rules and scoring for each level. Keep several promising alternatives at each depth and spend the scarce Besiege trials on complete, distinct machines. The [offline preview](code/scripts/machine_search_preview.py) stops after native construction. The [saved shortlist](reports/machine_search_preview.json) contains the four programs and their edit paths.

## Why change what one search step means?

The [two-trial BuildArena campaign](outputs/mcts/l3_20261211_124238_fc96/reports/final/results.md) produced 300 L3 trials, including 60 random trials. All 240 MCTS trials chose only one or two attachments in the tree and sampled the rest in a rollout. Just 4 of 100 Support machines across all arms reached both nominal edges. A single decision to extend both ends of the bridge gives the search direct control of that failure mode.

For BesiegeField, the [paper, §4](https://arxiv.org/html/2510.14980v4) already describes module construction with beam search and a fixed control protocol. The [local online runner](code/scripts/besiegefield_online.py) follows a succession of repairs and picks the best version afterwards. The change worth testing is whether **retaining several parents and ranking their legal edits before simulation** buys more useful physics trials.

## What to borrow from Stockfish

Chess has an opponent who can choose a damaging reply. Here the designer chooses every edit and the simulator measures the resulting machine. Measurements can vary across launches. Use single-agent maximization. Ordinary alpha–beta cutoffs need opposing choices or valid bounds that these geometry heuristics cannot supply. The chess evaluator and UCI do not model Besiege.

| Stockfish mechanism | Application to machines |
| --- | --- |
| [Move ordering](https://github.com/official-stockfish/Stockfish/blob/master/src/movepick.cpp#L232-L259) | Order edits by the failure they address. In Support, reach both banks before spending parts on the central pad. Later, use measured outcomes on development levels to refine this ordering. |
| [Transposition table](https://github.com/official-stockfish/Stockfish/blob/master/src/tt.h#L40-L56) | Merge equivalent construction states reached by different edit orders. Cache geometry separately from physical observations. Store a list of trial results for a machine. |
| [Iterative deepening](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp#L252-L255) | Keep the best complete designs available at shallow depths. Expand promising ones when more time is available. The preview advances a beam one layer at a time. It does not restart a chess search at every depth. |
| [Late move reductions](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp#L1252-L1310) | With a larger budget, give lower-priority edits less lookahead initially. Revisit alternatives if a promising branch fails in physics. This is a possible extension. |

## What the preview tested

The example uses no language model. The beam keeps at most six configurations for further expansion at each of five edit depths. It retains completed configurations from all depths for final selection. A second path to the same immutable parameter tuple is skipped. For variety, the first selection pass takes one per brace setting or total wheel count. Only the shortlisted programs go through the native exporters. Construction checks alone cannot rank physical performance.

| Level | Completed configurations | Duplicate paths skipped | Native exports | Deciding measurement for later trials |
| --- | ---: | ---: | --- | --- |
| BuildArena Support L3 | 10 | 16 | 29 parts unbraced, 30 braced | Native pass with ballast held above the height cutoff for at least 2 s and the initial height check satisfied. Keep hold time and load. |
| BesiegeField Movement L1 | 38 | 38 | 19 and 23 parts | Root endpoint displacement over the fixed 5 s trial. Also log signed forward motion. This scene has no win event. |

The bridge reaches 11 units on each side of the centre with a 3 × 3 cargo pad. Adding an end-to-end brace is the only difference between its two programs. The car starts with four powered wheels and adds mirrored wheels to its axles. The final pair has four or five wheels per mount. The priority rules favour supported span, pad coverage and a brace for the bridge, and balanced axle stacks with more driven wheels for the car. These are hand-written hypotheses. The beam reached the highest static priority in both small example grids, as checked by [enumeration in the tests](code/tests/test_machine_search_preview.py). Wider design spaces can contain much better machines.

**Why repeat trials.** The 19-part car's exact ordered JSON program matched four [archived Movement L1 evaluations](outputs/bf30/20261202_172036_647e6e/manifest.json). Design 01_03 revisions 0 and 2 scored 113.5 and 103.9. Initial designs 01_04 and 01_05 scored 52.6 and 100.3. These are historical results from the workflow used to inform the example. They do not establish the cause of the variation or provide independent validation of this search.

From the repository directory containing this file, the following command prints the preview. It uses zero paid API calls and starts zero physics trials. To save JSON, append `--output` and a new filename.

```powershell
& .\baseline\BuildArena\.venv\Scripts\python.exe -B .\code\scripts\machine_search_preview.py --width 6 --depth 5 --limit 2
```

## Integrating the physical feedback loop

1. **Generate and validate.** Keep the current runners frozen. Put a new strategy beside [`run_search`](code/scripts/buildarena_mcts_campaign.py) and [`run_design`](code/scripts/besiegefield_online.py). Use `TaskSpace.export` and [`prepare`](code/scripts/buildarena_mcts_physics.py) for BuildArena. Use the [scene catalog](code/scripts/besiegefield_windows_tasks.py) and [`compile_candidate`](code/scripts/besiegefield_tasks.py) for BesiegeField. Reject geometry failures and preserve their causes. Stop on an infrastructure error. Keep the parent available if an edit fails.
2. **Select and simulate.** For BuildArena, create a proposal with `design_key` and use `buildarena_mcts_physics.evaluate` and its durable launch receipt. For BesiegeField, use `besiegefield_online.Game.evaluate` with the fixed scene controls, full capture checks and `besiegefield_windows_tasks.score`. Record the launch before starting it. Include task, scene, compiler and scorer versions, full geometry, controls, horizon and trial identity in the receipt. Reuse the same receipt only on resume. Keep competing arms independent.
3. **Update the search.** Keep the measured incumbent and the strongest alternative from a different layout. A losing trial need not eliminate a parent. Generate edits from its observed failure, such as widening the pad after a missed load or changing axle spacing after a rollover. Use earlier levels to learn edit priorities. Freeze those priorities and any memory shared across searches for held-out comparisons.
4. **Choose with evidence.** Define a winner per task. For goal levels, estimate success on repeat trials. For score-only levels, compare the mean native score in its correct direction. With exact ties, prefer fewer designed parts. Keep the official results, diagnostic measurements and any stricter functional criteria in separate columns. Report the best machine found under the stated budget. A global optimum would require a defined finite space and exhaustive evaluation or sound bounds, plus assumptions about repetition noise.

## First controlled comparison

Use the same roots, edit vocabulary, compilers, candidate limit, physics budget and frozen memory for uniform sampling and ordered beam search. Randomly sample without replacement from the same legal edit space for the control. Separately retain the old MCTS results as context since changing the representation and policy together prevents attribution. Log generated, duplicate, rejected, simulated and unscored counts, time and model use.

- **Two available launches per level** allow one trial per shortlisted machine. This is a screening check. There is no replication budget.
- **For an adaptive pilot**, a proposed budget is eight launches per method per level. Screen four different machines, test two edits of promising parents, then re-run each of two finalists once. That is 32 launches across two methods and two levels. Compare performance after 2, 4 and 6 launches, then report confirmation results separately. A single repeat is a stability check. Run more independent paired searches before drawing statistical conclusions.

## Extending coverage

| Level or family | Next edit and verification |
| --- | --- |
| BuildArena Lift | Jointly vary heater and nozzle alignment, engine clearance and chassis placement. Check native height, elevation gain and scorer flags. |
| BuildArena Transport | Change wheel placement and steering timing. Charge every tested schedule. Record cargo arrival and return alongside the official pass. The previous run had seven passes and zero completed routes in 100 L3 trials. |
| BesiegeField Delivery, Picking and Lifting | Edit a payload cradle or retaining rail. Track the actual payload and the goal separately. |
| BesiegeField Throwing | Vary arm and projectile placement. Maximize fitted range for distance, minimize terminal separation for targeted throwing, and preserve game events. Check the tracked projectile's identity. |
| BesiegeField Flying and Jumping | Preserve official height and native event records. Inspect rise above spawn and control timing before crediting learned behaviour. |
| BesiegeField Gearing | Enumerate the [253 direct tabletop pairs](outputs/bf_rsi30/analysis/gearing-delivery-audit.md) on L0 before using a heuristic. The validator accepted 11. This exhausts a restricted placement set, and testing is still needed to establish transmission. |

The [BesiegeField audit](outputs/bf30/testing_audit/findings.md) separates 19 event-bearing settings from 11 score-only settings. Keep the planned [Sol replication](BESIEGEFIELD_SOL_AGENTIC_PLAN.md) separate from this search proposal. The existing reproduction and adaptation questions can remain on hold while the matched comparison isolates search.
