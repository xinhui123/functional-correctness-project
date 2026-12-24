# Machine search results for publication

24 December 2026 · Windows Besiege 1.90-25333

[Three-page report](output/pdf/benchmark-results.pdf) · [LaTeX tables](tables.tex) · [One row per setting](results.csv) · [Source trials](observations.csv)

## Suggested reporting language

The search and engineering campaigns produced at least one eligible BuildArena result on each of nine settings. Across the two high-altitude settings, five fresh tests per selected design gave median heights of 14,857.43 m and 14,527.62 m. All three bridges attained the load cap, while one of 41 bridge retests qualified and maintained clearance for the full test. Separate braking designs completed all nine Transport retests.

On the 19 local BesiegeField settings with win or progress events, we observed at least one eligible native win on 18. Four of these settings first produced wins in a separate Free Build cohort. Three Catapult wins had incomplete evidence for the intended ring sequence. Counting them as unresolved leaves 15 settings with a win. The 11 remaining levels have continuous scores only. The observations describe the best machines found across familiar tasks under varying search budgets. They cannot identify the independent contribution of recursive self-improvement.

## Reading the files

- The table source works with booktabs and graphicx. Each table can be included separately. The second table uses the highest qualifying displacement in each subset. The last column counts retests on separately selected braking designs.
- In the results file, best_discovery excludes retests. best_including_repeats includes only eligible results or native wins on settings with an event. best_failed_or_flagged includes the best losing or flagged discovery score. A blank on a score-only level means no failure criterion applies. Smaller is better only for terminal boulder gap. Relative receipt paths start from the nested research directory.
- A BuildArena eligibility decision requires passing without an analyzer flag. The load at threshold is a peak under the supplied test. Only one unflagged repeat stayed above 4 m for the full 17 s. The stricter Transport checks require reaching the target, returning for L3, and, in the stopped column, ending within 2 m.
- For BesiegeField the native game outcome takes priority over displacement, height and terminal gap. Of 873 event-setting discovery observations, 99 were wins. This fraction mixes unequal trial budgets, interventions and stopping on first success. It cannot estimate the probability of solving a new task. The additional 275 score-only observations have no binary outcome.
- The first 14 event-setting wins came from the earlier campaigns. The four further wins were on Delivery L9, Fetch L1, Fly L2 and Gearing L1 in Free Build, with bounding limits disabled. No causal effect of the mode can be inferred because the designs changed too. Restricting to earlier campaigns and withholding credit for Catapult L9 to L11 gives 11 of 19. The archived GPT-6.1 Sol results used other budgets and controls.
- The versioned pilot corrected flight and winch key bindings. Treat early failed designs with caution. The independent refinement and earlier engineering experiments used hand-specified design families. The [updater analysis](../field_promotion_20261224/README.md) found no promotion. No global optimum, blinded test result or benchmark record is claimed.

## Accounting

| Source | BuildArena discovery | BesiegeField discovery | Retests |
|---|---:|---:|---:|
| [Search and engineering survey](../overnight_20261222/README.md) | 501 | 573 | 96 BuildArena and 54 BesiegeField |
| [Ranker experiment](../rsi_20261223/README.md) | 96 | 96 | 10 BuildArena |
| [Corrected pilot](../field_autonomy_20261223/results.md) | 0 | 233 | 0 |
| [Free Build](../field_free_20261224/README.md) | 0 | 246 | 0 |
| Total | 597 | 1,148 | 160 |

These totals are observations used in the tables. They exclude calibration of the environment, alternate placement controls, rejected inputs, unstarted jobs, sustained-drive diagnostics and baseline replays. The corrected pilot includes the 40 carried observations once. Free Build includes 27 ordinary probes, 202 A-E trials and 17 refinement trials. The two ineligible overlap-related win events are excluded. Sol peaks in the BesiegeField CSV are raw numeric scores and can come from uncompleted attempts. The paper tables report only whether Sol won on event settings.

## Published context

- [BuildArena, version 7, Table 2](https://arxiv.org/html/2510.16559v7) reports means across 64 samples per model and setting. The highest published model mean in each row serves as context only. Search maxima should never be used to compute a model-performance improvement over these means.
- [Agentic Design of Compositional Machines, version 1, Table 1](https://arxiv.org/html/2510.14980v1) provides Car and Catapult comparisons for the original agentic systems. The [revised paper](https://arxiv.org/html/2510.14980) reports a different family-level evaluation and omits Picking from its main agent benchmark. Neither table supplies a matched 30-level local comparison.

## Reproduce

Run make_tables.py from this folder with Python 3 to rebuild the CSVs from the project reports and verify the peak receipts. Then run publish.py with ReportLab available to generate the PDF and LaTeX. The code reads saved results only.
