# Can the search learn how to improve itself?

22 December 2026 · Design proposal for the existing machine search · [Experiment queue](README.md) · [Lift ranking audit](lift_ranking_audit.md)

**First test whether changing which candidates survive improves the next eight physical trials.** Then test whether a revised procedure can discover better selection rules on fresh problems. The second test is the evidence needed for recursive self-improvement (RSI) under the [project definition](../../RSI_EXPERIMENT_PLAN_DRAFT.md).

## Current implementation

The fast planner uses independent machine-specific heuristics. It has no chess positions, alternating opponents, alpha–beta search or Stockfish neural network. The relevant borrowing is how to allocate effort under a budget.

| Mechanism | Current implementation | Limitation |
|---|---|---|
| Selective evaluation | [Grid and shortlist](../../code/scripts/mechanism_search.py#L251) score inexpensive tuples and retain representatives. Only finalists go through native construction and physics. | The early screen can discard entire kinds of motion. |
| Candidate ordering | Lift estimates thrust, heat alignment, mass and a structural penalty. Support estimates stiffness, bearing and load sharing. Movement uses wheel count, balance and wheelbase. [Mixed selection](../../code/scripts/machine_campaign.py#L196) also inserts predefined candidates. | No direct simulation of flight stability, load redistribution, terrain contact or slip. |
| Reuse of computation | The [bridge generator](../../code/scripts/mechanism_search.py#L138) caches repeated stay patterns. The planner checks duplicate programs and exported geometry. | There is no general evaluator that updates only changed features after every edit. Resume reuses saved trials. |
| Refinement | [Optional refinement](../../code/scripts/machine_campaign.py#L142) proposes a fixed list of edits around one measured candidate from a specified earlier plan. | The saved flight, sky, r1 and cars plans had no refinement parent. A simulation does not automatically revise the ranking policy. |

The [planner](../../code/scripts/machine_campaign.py#L239) shortlists candidates first. The [learned estimate](../../code/scripts/machine_campaign.py#L272) is recorded later. It has no vote in that shortlist. The eight original [flight entries](../../outputs/fast/flight/plan.json) were outside the estimator's archive range. The [archive loader](../../code/scripts/machine_estimator.py#L119) reads older manifests. New fast-search receipts need explicit ingestion and scene validation before training.

## A concrete failure the system could learn from

I checked the saved exports with the [existing feature extractor](../../code/scripts/machine_estimator.py#L60). It computes torque about the estimated center of mass, then retains its magnitude divided by mass. Separating out the vertical component before taking the magnitude gives the following model estimates.

| Pair | Estimated vertical torque per mass at +4° | At −4° | Current 11 features |
|---|---:|---:|---|
| L3, `lh2` / `lh3` | −0.267548 | +0.267548 | Exactly equal |
| L2, `lm2` / `lm3` | −0.219076 | +0.219076 | Exactly equal |

These values estimate torque from geometry. Whether spin direction affects actual flight requires repeated measurements. The current features cannot learn a preference between the two directions even if repeated tests establish one. Separately, the ordinary ranker removed every tilted L3 candidate. Any change intended to preserve tilt must occur before the per-layout maximum is taken.

## Proposed sequence

1. **Make the comparison possible.** Use the same expanded legal parameter pool in both arms. Include signed tilt and matching heater offsets. Exclude exact archived winners from the evaluation pool. Freeze controls, level, game build, scorer, part limit, tracking schedule and physical budget. Use a separate seed for generating proposals. Keep relatives of each design together when splitting data.
2. **Check the search policy.** Give both arms eight launches on the same fresh Lift L3 problem. The first keeps the existing ordering. The second reserves two of its eight choices for a matched pair of opposite tilts, with the corresponding neutral layout among the other six. Choose the layout by a fixed rule before seeing results. Compare best eligible 30-second peak after 1, 2, 4 and 8 launches, invalid proposals, flags and elapsed time. Sixteen launches are a feasibility check. Test several fresh layout groups before adopting a rule.
3. **Learn a search policy.** Save complete measured outcomes, losing siblings, competing predictions and the reason each slot was allocated. Treat untested designs as unknown. Fit or revise the selection rule using development groups only. Allow the rule to choose a mix of high predicted scores and informative comparisons. Compare against the hand-set exploration quota. Changing a machine is design optimisation. Changing a reusable selection policy is search learning.
4. **Learn the updater.** Adapt [the existing self-edit interface](../../code/scripts/rsi_improver.py#L94) to select search evidence instead of only repair evidence. A candidate update might require testing counterexamples from a different layout before increasing a family's allocation. The active updater proposes that change to its own evidence-selection procedure. An independent test accepts or rejects it. Record parent and child hashes, executed operations, selected evidence, search policies produced and costs. The accepted successor must use the changed procedure when proposing the next revision.
5. **Test recursion independently.** Give the original and successor updaters identical fresh starting search policies and evidence. Match total development resources, including discarded candidates, model calls and physical tests. Compare the resulting policies on untouched layouts. Repeat after a second linked self-edit. Disable the new operation in a control to check whether the improvement depends on it. Keep the old updater when the gain is inconclusive. Use a final test set once, separate from repeated promotion decisions.

The existing [self-edit tests](../../code/tests/test_rsi_learning.py) exercise successor execution and rejection using test fixtures. Search-policy edits, fast-receipt ingestion and physical qualification still need integration. The independent scorer and eligibility checks must remain outside the editable procedure.

For Support, the equivalent first comparison would preserve bridges with explicit central load paths at matched span and part budget. For BesiegeField Movement, compare wheel layouts across the supplied terrains. These extensions should each follow their own scoring rules.
