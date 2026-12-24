# From machine search to recursive improvement

Proposed implementation order for BuildArena and BesiegeField · [Saved queue and commands](README.md) · [Evaluation audit](../environment_audit_20261221/README.md) · [Leakage controls](../task_leakage_20261222/README.md)

**First milestone** — With eight Besiege launches, does mechanical ranking find a better working machine than uniform sampling from the same design space? Start on Lift L3 and Support L3. Test the added value of feedback, learned physical reasoning and recursive improvement separately.

## What the existing evidence supports

The [nine-setting BuildArena replay](../all1_20261222/README.md) passed six settings. The 7,347.13 m Lift L3 machine came from a hand-written spin variant. The [ordinary ranking](lift_ranking_audit.md) retained zero tilted winners among 130 layouts. The [old MCTS](search_depth_and_testing.md) had two launches per search, averaged 1.53 tree decisions before rollout and could not express that eight-cannon design. Configuration, budget and environment changed together. The results leave the relative value of the search policies open.

## 0. Protect the comparison before tuning

- Treat previously inspected settings as development. Group related worlds, machines, edits and derived skills together. Create new, validated challenges for qualification and a sealed final test. Include unseen geometry and reserve a genuinely new mechanism or task family where possible. Label custom tasks separately from official scores. New seeds on a familiar scene measure repeatability.
- Pin the game build, task assets, controls, scoring code and scene routing. Use Barren Expanse for BuildArena Lift and Transport, the matching supplied level for Support, and each BesiegeField task's prescribed setup. Record the local version difference from the historical BuildArena release. Use the same predeclared tracking schedule per method, independent of design generation.
- The [26 prepared launches](queue.csv) cover 12 designs. Run the eight `sky1` flights, eight `sky17` tracking checks, two ranked bridges and eight Movement tests in that order. These are separate diagnostics. Seed 63 was chosen for cannon visibility. Seed 17 limits observable activation on seven of eight designs. Keep the flags. Skip stale editor Lift jobs.
- Build a common trial log with problem, design and parent IDs, allowed parts, candidate pool, edits, pre-launch features, predictions, selection reasons, simulator outcomes, costs and failure category. Keep alternatives and failures. Untested designs have unknown outcomes. Block retrieval of old solutions and isolate each run.

## 1. Establish what the search contributes

Use the same legal pool and resource limits within each comparison. Uniform and ranked must both be able to select any permitted design before pruning. Exclude archived winners and hand-inserted recipes from autonomous discovery. Preflight at least eight unique buildable options per setting and check that the intended alternatives survive generation.

| Order | Change to implement or compare | Added launches across both L3 settings |
|---|---|---:|
| 1 | Sample uniformly versus the current mechanical ranking and diversity rule on the original grid. Use the existing policies with a common candidate and validation protocol. | 32 |
| 2 | Broaden the generator. Repeat uniform and ranked. For Lift vary signed tilt and heater offset independently. For Support vary the central ties, deck geometry and load paths. | 32 |
| 3 | Change the ranking before per-layout elimination. Keep the broader pool and diversity rules fixed. Compare against step 2. | 16 |
| 4 | Run four common opening designs, then select two and two more using measured feedback from multiple parents. Compare with continuing the frozen eight choices from step 3. | 16 |

**Up to 96 new launches** for this initial screen if previous controls remain comparable. A shared frozen four-launch prefix can save eight actual launches in step 4. A changed setup requires fresh controls. The 26 diagnostics, further baselines, confirmation repeats, training and final tests have separate budgets.

To compare algorithms directly, give MCTS the same complete starting designs, legal edit graph, reward, tracking and launch budget as its comparator. One extra arm costs 16 launches across two settings if the existing comparator can be reused. Otherwise rerun both. Use edit count as depth and report cheap evaluations separately.

## 2. Learn what to build and how to rank it

1. **Generator.** Read each task's allowed inventory and physical descriptions. Propose components, connection layouts, geometry and control edits. Test alternative mechanisms alongside parameter changes. BesiegeField Movement is a useful check because the original generator covers five of ten permitted block IDs on levels 1–4. Add terrain features and test whether parts such as suspension help. BuildArena Transport and Lift L1 still need dedicated fast generators.
2. **Evaluator.** Start with a small ranker trained on verified development outcomes. Include informative failures. Exclude ceiling-affected Lift labels from Barren height training. Apply the model before pruning. Progress to a shared model of parts, connections, motion and task goals if the data justify it. Keep each benchmark's scorer fixed.
3. **Separate the effects.** Cross original and expanded generators with handwritten and learned ranking. Reuse the matched handwritten controls only if identical. Compare on fresh groups. Keep the selection schedule fixed. Then compare frozen selection with the same model using within-search feedback.
4. **Test physical understanding.** Predict the direction of an edit's effect before simulation. Change one relation at a time where possible, such as the location of a brace attachment at a fixed span. Repeat on a new layout. Track directional accuracy alongside measured task performance.

## 3. Decide what should improve across searches

| Method | What changes | Test |
|---|---|---|
| A. Handwritten | Fixed formulas and order | Establish the baseline against uniform sampling |
| B. Learned evaluator | Train on development data, then freeze | Does it rank fresh designs better than A? |
| C. Adaptive search | Use this episode's observations to choose the next edit | Does it beat B with the same initial choices and budget? |
| D. Evolving search | A fixed learning procedure updates the evaluator and search policy across development problems | Do updates help on fresh problems after resetting local memory? |
| E. Recursive self-improvement | The procedure that proposes future updates can itself change | Does a successor improve a fresh solver better than the original updater at equal total cost? |

**Search as teacher.** Save parent, sibling and outcome data from the start. Once a reliable search advantage exists, compare a student trained on search-selected examples with one trained on equally many uniform examples. Compare students at matched budgets and test whether one or two launches retain the benefit of an eight-launch teacher. Include the cost of collecting labels.

**Recursive improvement.** Follow the [updater proposal](rsi_for_search.md). Require two linked, executed changes to the improvement procedure. Compare against a fixed updater using identical initial solvers and evidence. Disable the changed operation as a control. Count rejected revisions and all compute. Keep scoring, budgets, isolation and the independent acceptance test outside the editable system.

## 4. Decide when to advance

- Record best eligible performance after 1, 2, 4 and 8 attempts, pass rate, actual task completion, flags, invalid builds, time and total cost. Keep height, load and distance separate. Compare Transport route completion alongside the native score. A missing trace consumes its launch and remains missing.
- Stop each discovery arm at eight. Repeat finalists separately under identical conditions. Confirm promising results on fresh paired groups and report uncertainty. An inconclusive comparison earns no promotion. A budget winner does not establish global optimality.
- If only expansion helps, prioritise structure generation. If ranking or feedback helps, pursue search efficiency and the teaching comparison. Pursue recursive improvement only after demonstrating that the fixed learner can improve search.
- Use development for learning, fresh qualification groups for promotions and a sealed final group once after freezing all methods. Reset local feedback between problems. Compare with direct reuse of a development design to quantify how much simple copying or adaptation explains.
