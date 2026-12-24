# How deep did our machine search go?

22 December 2026 · Analysis of saved runs and a proposed comparison · [Ranking audit](lift_ranking_audit.md) · [Policy and updater proposal](rsi_for_search.md)

## What the logs count

One tree step in the [old search](../../code/scripts/buildarena_mcts.py) chose an attachment. A rollout then supplied the remaining parts. A 44-part blueprint could in principle come from a very shallow tree. The following counts include only scored L3 trials. The 60 random controls and the development matches are excluded.

| MCTS arm | Independent searches | Depth 1 | Depth 2 | Mean tree depth |
|---|---:|---:|---:|---:|
| UCT | 30 | 27 | 33 | 1.55 |
| Static heuristic | 30 | 30 | 30 | 1.50 |
| Fixed learning rule | 30 | 30 | 30 | 1.50 |
| Evolved learning rule | 30 | 26 | 34 | 1.57 |
| All four | 120 | 113 | 127 | 1.53 |

Each search had two physics trials, giving it at most one measured outcome before the last choice. [The original analysis](../../outputs/mcts/l3_20261211_124238_fc96/reports/final/results.md) also found that 77 searches ended with just one opening attachment at the root.

To reproduce the counts, run this Python snippet from the project directory.

```python
from collections import Counter
from pathlib import Path
import json

root = Path("outputs/mcts/l3_20261211_124238_fc96")
for arm in ("uct", "static_heuristic", "fixed_rule", "evolved_rule"):
    files = sorted(root.glob(f"*/{arm}/search.json"))
    depth = Counter(t["tree_depth"] for path in files
                    for t in json.loads(path.read_text(encoding="utf-8-sig"))["trace"]
                    if t["status"] == "scored")
    assert len(files) == 30 and sum(depth.values()) == 60
    print(arm, len(files), sorted(depth.items()))
```

The [flight plan](../../outputs/fast/flight/plan.json) instead chose eight complete machines up front, four each for Lift L2 and L3. Two came from ranking, two from matching the target size and four from predefined spin variants. There was one screening pass and zero rounds of automatic revision from physics. The [replay](../all1_20261222/README.md) remeasured existing inputs. Counting parameter combinations as depth would compare different units.

The [old Lift grammar](../../code/scripts/buildarena_mcts_design.py#L117) allowed at most three water cannons and quarter-turn mounting twists. The new eight-cannon design was outside that space. Even the [ordinary fast shortlist](../../code/scripts/mechanism_search.py#L251) lost every tilted layout winner to a neutral option. The [mixed policy](../../code/scripts/machine_campaign.py#L196) supplied the successful variant separately. The comparison cannot identify the effect of the search algorithm alone.

## A proposed eight-launch comparison

For the specific question of whether using simulator feedback helps, give both arms the same legal design space, initial ranking, four opening machines, scene, scorer, tracking protocol, controls and cost limits. Run both arms independently. Exclude prior winners and their close relatives from fresh evaluation groups. Use a separate experiment for comparing different generators.

| Physics launches per problem and arm | Fixed arm | Adaptive arm |
|---|---|---|
| 1–4 | Four diverse machines chosen before measurement | Same four input designs in the same order |
| 5–6 | Next two precommitted picks | Choose two from the same remaining pool using measured failures and successes |
| 7–8 | Last two precommitted picks | Re-rank again and choose two, keeping a different layout available |

For a fair comparison, make the union of allowed one-edit and two-edit variants available to both arms in advance. Force the fixed arm to commit its full list before any results are visible. If comparing with MCTS, let it choose these same edits, with one edge per edit and the same launch and compute limits. Log edit depth, cheap scores evaluated, distinct machines, attempts including failures, time, and per-trial results separately.

Example decision rule for the adaptive arm, in pseudocode.

```text
state = empty local history
for batch_size in [4, 2, 2]:
    candidates = legal untested designs in shared pool
    if first batch:
        batch = common opening list
    else:
        first = candidate with highest predicted goal performance given state
        second = alternative that best separates two plausible causes of failure
        batch = [first, second]
    record predicted effects before running physics
    run each test and append the measurements to state
return best eligible measured design, or report no eligible success
```

For instance, compare two bridges that differ in where a diagonal brace attaches. Match span, material, part count and initial load. Predict which deck will sag less before observing either. Measure deflection if instrumentation permits, along with the benchmark's actual load and hold time. Repeat on unseen structures to test transfer. Avoid inferring causation from a pair where several parameters changed.

At 1, 2, 4 and 8 launches, record the best eligible score, actual task completion, flags and total cost. Stop discovery at eight even when a machine passes early. If reliability matters, preallocate equal independent confirmation trials for each frozen finalist and report them separately. Keep failed and inconclusive trials visible. This establishes performance under a budget. A claim of global optimality would need a valid upper bound or exhaustive reliable evaluation of a specified finite space.

## What can carry over

During a search, local feedback can change the next choice. Reset that state between problems. Across development problems, update the reusable model and selection policy. A fixed independent evaluator checks proposed changes on fresh qualification groups. For recursive improvement, compare two update procedures starting from the same fresh policy and evidence, including the cost of rejected changes. Check that the accepted procedure actually makes the next revision. Reserve a separate final set that never influences promotion. [Leakage audit and split rules](../task_leakage_20261222/README.md)

All eight-launch schedules above are proposals. No new machine, simulator result or change to the runner is implied.
