# Who made the search decisions?

23 December 2026 · [Primary study](../rsi_20261223/README.md) · [Original protocol](../rsi_20261223/protocol.md) · [Standalone replay](replay.zip)

**The program reproduced the choices. The two edits added zero solved groups.** The primary comparison measures the effect of changing a ranking rule inside an already engineered set of machines. It cannot assign a percentage of the historical progress to Codex.

| Decision | Evidence | What can be attributed |
|---|---|---|
| Which mechanical concepts to try | The [Lift series](../../code/scripts/flight_series.py) specifies follow-up heater gaps and radial frames. [Delivery variants](../../code/scripts/field_haul.py) target an earlier L4 near miss. | Codex-assisted development used earlier observations case by case. The pilot contains no learned rule that invents these families from the observations. |
| Which exact parameters to try | [Seeded proposals](../../code/scripts/recursive_trials.py) include radial frames in the deployment pools. All 96 Lift parameter vectors equal the first eight proposals per pool. All 96 Delivery vectors occur in their respective streams, which undergo additional screening. | Both Lift finalists came from the programmed generator. Membership alone does not revalidate the Delivery filters, blueprint export or game. |
| Which updater to try next | [Policy](../../code/scripts/recursive_policy.py) and [lineage](../../code/scripts/recursive_lineage.py) enumerate and score 15 legal edits per round. Five different groupings of the same archive give 10 nominations. | Software proposed every edit. The menu, numeric constants, feature definitions and tie order were authored in advance. No edit qualified. M1 and M2 remained experimental copies. |
| Which machines get credit | [Order commitments](../../code/scripts/recursive_experiment.py) were released at 08:29:40 UTC. The first deployment started at 08:30:14 UTC according to the [local audit](../rsi_20261223/audit.json). | The primary comparison used preselected orders. All eight candidates in each group were physically tested once. Local timestamps are evidence of sequence, with no external timestamp authority. |
| Which machines were confirmed | [Follow-up protocol](../rsi_20261223/confirmation_protocol.md) selected the best shared Lift choices after their scores were known. | The extra flights estimate repeatability of selected designs. They are separate from the prospective comparison. |

## What the records show

In grouping 81317 the first edit, `focus=regret`, won outright. The second edit, `merit=immediate`, and `reduce=optimistic` produced identical evidence on all 19 development probes. The first listed option won. Disabling the first change also nominated `merit=immediate`. Eight of twelve rankers tied at the top of Delivery calibration. The mechanical rule came first in the list. The [capacity analysis](../rsi_20261223/capacity.csv) shows all 216 available updater settings chose it on that calibration set.

For Lift, 15 of the 16 first-two choices were radial under the original and both edited rules. The best L3 and L2 flights came from proposal indices 1 and 4 in blocks 4 and 7 respectively, counting from zero. Each placed second under all three rules. The [pose comparison](../rsi_20261223/similarity.csv) found close relatives in prior work. Distinct parameters do not establish a new underlying mechanism.

In the [primary results](../rsi_20261223/results.md), the mechanical rule, M0, M1, M2 and the disabled control each solved 7/8 Lift and 4/8 Delivery groups within two attempts. Groups share levels. This supports a null result for the observed choices. There was no randomized comparison of assisted and unassisted engineering histories.

## Reproduce the decision stage

With Python 3.12, NumPy 2.5.4 and SciPy 1.18.1 installed, the ZIP runs directly from a separate directory. It contains the frozen policy and interpreter, original selection functions extracted by name, a small file adapter and 728 feature records. Only 536 historical and 64 calibration records carry outcomes. The 128 query records contain family, level, block, geometry identifier, part count and numeric design parameters. The runner reconstructs the two generations in a new temporary directory. It compares hashes of the edit traces, both calibration decisions and 720 full orders after computation. Add `--show-orders` to inspect every ordering.

```powershell
python -I -B replay.zip
```

To rebuild and check against the local study, from the nested research checkout run the following.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$d = 'reports/rsi_provenance_20261223'
& $py -B "$d/build_replay.py"
& $py -I -B "$d/replay.zip"
& $py -B "$d/check_proposals.py"
```

The [local proposal check](check_proposals.py) first reconstructs the proposal streams and then reads the saved scores for a descriptive breakdown. It is separate from the ZIP. The portable replay checks the decision procedure given the recorded features. It cannot prove the history of template invention, the integrity of the game, or generalization to unseen tasks.

## Proposed next comparison

1. Treat every inspected public level, including the [six priorities](../../code/configs/besiegefield_focus.json), as development for this project. Keep official results separate from new research variants. Reserve independently generated or externally withheld layouts, split by mechanism and level family before tuning. Use distinct validation instances for promotion. Keep final outcomes inaccessible to the development process.
2. Publish a frozen component vocabulary, legal edit operators, observations, budget, baseline, stopping rule and seeds. Log the code version, data, model and parent IDs for every proposed repair. A change made by a person or Codex after inspecting failures starts a new development version. Retire any exposed final cases.
3. Train a model on matched parent and edited machines, features from the parent trajectory and the observed change in success. Include failed repairs. Compare uniform legal edits, a frozen mechanical repair policy and the learned policy with the same starts, information and trial budget. Use a control that shuffles the trajectory inputs to check whether they matter. Handle ties using a predeclared rule and report their frequency.
4. Test recursion separately. Freeze the outer evaluation. Give the original and successor updaters identical fresh learners, evidence and budgets. Compare against a fixed updater trained on the same cumulative data, a matched ordinary parameter search and a version with the previous self-edit disabled. Require a change to the next update and a gain on fresh families. Report paired differences, uncertainty across independent tasks and seeds, and all costs. Separate per-task feedback from persistent learning by resetting state between test cases.

Learning a search heuristic for physical designs has precedent in [RoboGrammar](https://people.csail.mit.edu/jiex/papers/robogrammar/). Learning an optimizer also has precedent in [Chen et al.](https://proceedings.mlr.press/v70/chen17e.html). A possible research question is whether learning from paired physical interventions helps an updater teach a fresh solver to repair failures on unfamiliar mechanisms. This remains a hypothesis.
