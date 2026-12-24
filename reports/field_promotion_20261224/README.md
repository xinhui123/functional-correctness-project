# Did a better promotion rule identify a better updater?

24 December 2026 · EXP-2026W52-032 · Offline analysis

**Keep U0.** Both candidate rules and the original procedure retained the incumbent in both campaigns. In the Free Build campaign, U2 selected designs that made more progress in Delivery. Ordinary tuning and the updater with recursion disabled selected exactly the same designs. Neither a native success gain nor an efficiency advantage over U0 was demonstrated.

[Per-policy decisions](rankings.csv) · [Metrics, controls and decision reasons](results.json) · [Replay code](../../code/scripts/field_promotion_eval.py) · [Tests](../../code/tests/test_field_promotion_eval.py)

## Free Build

The [five-setting study](../field_free_20261224/README.md) had three settings still represented in qualification. Each wave used two groups per setting. Each group tested one parent and all three fixed edits. Gearing L1 retired after its stage A win. Gearing L0 had no qualifying slate here. Its rejected placement diagnostics are excluded.

| Phase | Comparison | First choices changed | Native wins among first choices | Simulations to first win | Mean progress difference |
|---|---|---:|---:|---|---:|
| E1 | U1 vs U0 | 0/6 | 0/6 vs 0/6 | Neither won in 8 per setting | 0.00 pp |
| E2 | U2 vs U0 | 3/6 | 0/6 vs 0/6 | Neither won in 8 per setting | +1.11 pp |
| E2 | U2 vs ordinary tuning | 0/6 | 0/6 vs 0/6 | Neither won in 8 per setting | 0.00 pp |
| E2 | U2 vs recursion disabled | 0/6 | 0/6 vs 0/6 | Neither won in 8 per setting | 0.00 pp |
| Audit only | U2 vs U0 | 2/6 | 0/6 vs 0/6 | Neither won in 8 per setting | +4.17 pp |

The 72 physical starts were shared across policies. There were no wins, including among parents and lower-ranked alternatives. A group contributes one first choice per policy. The audit is descriptive and has no vote in promotion. The original audit compared U2 with fixed stage A, which gives +10.54 pp. U0 is the adaptive incumbent, so the appropriate comparison here is +4.17 pp.

### Why the positive average is weak evidence

| U2 minus U0, percentage points of normalized physical progress | E2 | Audit |
|---|---:|---:|
| Delivery L9 | +3.3236 | +12.5062 |
| Fetch L1 | +0.0002 | −0.0002 |
| Fly L2 | 0 | 0 |
| Equal weight per setting | +1.1079 | +4.1687 |

One Delivery edit improved by 7.31 pp and another fell by 0.66 pp in E2. A single changed Delivery choice gave +25.01 pp in the audit. Excluding Delivery leaves a mean change under 0.001 pp in magnitude in each phase. These numbers describe the recorded [physical proxy](../../code/scripts/field_proximity.py). They do not estimate the probability of winning.

U1 increased the sample focus parameter from 0 to 3. Its six first choices were unchanged, though it reordered two lower-ranked edits in one group. U2 raised exploration from 0.3 to 0.9. U2 improved the mean proxy against U0 and U1. It failed the requirement for a promoted predecessor. Disabling the first edit during nomination produced the same second proposal. Direct tuning also recovered the U2 settings. All three policies produced identical full rankings in E2 and the audit. Even giving progress enough weight to overrule a tie in winning outcomes cannot separate these policies.

## Tests with recorded winners

- The [earlier corrected pilot](../field_autonomy_20261223/results.md) has a different setup and feedback function. It was evaluated separately. E1 and E2 recorded 0/32 and 0/32 native wins. U2's E2 mean progress fell by 1.04 pp against U0. Both rules kept U0.
- The earlier pilot's audit contained one Fly L1 win in 28 physical starts across four settings. In that Fly L1 group, the actual order was parent, edits 1, 2, 0. Edit 0 won on start 4. Replaying the committed rankings puts it on start 2 under U0, U1 and U2, and start 3 under policy B. The replay detects a one-start difference against B and zero against U0. These are counterfactual ranks on a fixed list, with no new physical measurements.
- As a separate check of chronological counting, the [independent refinement](../field_free_20261224/README.md) reached its first eligible wins on starts 5 for Delivery L9, 2 for Fetch L1 and 10 for Fly L2. Those 17 starts used a different design bank and search algorithm. They cannot supply evidence for an RSI promotion.

## What was tested

The three metrics were specified by the user. The following aggregation and decision rules are retrospective choices for this test. No coefficients were fitted to outcomes.

1. **Functional success.** Within each setting, count the fraction of groups where the policy's first edit obtained a native scene win. Weight settings equally. Every candidate in each included group had a real observation.
2. **Search efficiency.** For each setting and wave, preserve group order. Count one shared parent then the three edits in each policy's saved score order until a native win. A first-ranked winner in the first group costs two simulations. If no edit wins, record the budget and a null first-win time. No elapsed-time advantage is credited on such a setting. This estimates the effect of ordering within the observed candidate bank. It cannot predict an adaptive search that produces different future machines.
3. **Physical progress.** Subtract each parent's recorded normalized progress from the first edit's progress. Average within each setting, then across settings. Multiply differences by 100 for percentage points (pp). No normalization uses test maxima.

**Primary rule.** Against each required control, require a different ranking, no lower win rate on any setting, no later first win on any timed setting, and no lower mean progress. Require a strict improvement in wins or first-win time somewhere. The numerical tolerance is 1e−10. **Sensitivity rule.** Also allow a strict mean progress gain when the other metrics provide no advantage. U2 passes this weaker comparison against U0 on Free Build, yet fails against both ordinary tuning and disabled recursion.

Both rules require two complete groups in each of at least two families and unique nominations. E1 must beat U0 and ordinary tuning. E2 must also beat U1 and the disabled control, follow a successful E1 and exercise recursion. A lower-rank change can qualify only if it moves a winner earlier when first choices are unchanged. The original rule required a strict native gain. It was replayed unchanged and its saved decisions matched exactly, including the original audit comparisons.

The evidence covers 41 groups and 164 physics starts across the two separate studies, plus the 17 refinement starts used solely to check timing. The 450 rows of policy rankings reuse those 41 groups. They are not independent trials. Development rounds, rejected trials, user blueprints and refinement runs do not enter either promotion decision. No new game sessions, training, model calls or changes to the active controller were made.

## Reproduction

From the nested research directory in PowerShell run

~~~powershell
& .\baseline\BuildArena\.venv\Scripts\python.exe -B .\code\scripts\field_promotion_eval.py
& .\baseline\BuildArena\.venv\Scripts\python.exe -B -m unittest discover -s .\code\tests -p 'test_field_promotion_eval.py' -v
~~~

All 13 replay tests passed, including three using real ledgers. The broader offline selection passed 141 tests in total.

The script opens the completed free2, fa2 and free4 SQLite ledgers in read-only mode. It verifies logged choices preceded child trials, parent and candidate digests match, scores reproduce every top pick, and each recorded child has a corresponding start and outcome. It rejects incomplete groups and inconsistent Free Build records. Results include input digests and per-setting counts. In results.json, passes denotes the primary rule and relaxed denotes the sensitivity rule. Audit comparisons never promote even when a comparison alone passes.

**Recommendation.** End promotion testing on these ledgers. Keep U0 for production. Before collecting new evidence, freeze the rule, equalize simulation budgets and use new instances with distinct candidates nominated by the recursive, disabled and tuned controls. A promotion claim requires a reproducible win or speed advantage against each control. Keep successful benchmark levels retired.
