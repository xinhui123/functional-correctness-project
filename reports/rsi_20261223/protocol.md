# Prospective test of two self-edits to a search updater

23 December 2026 · [Research definition](../../RSI_EXPERIMENT_PLAN_DRAFT.md) · [Earlier results](../overnight_20261222/README.md)

## Question

Can changing the rule that learns from small physical experiments improve the search policy acquired by a fresh builder? This is a bounded local algorithmic experiment. The editable program controls evidence selection and aggregation for two targets, a search policy and the updater itself. It cannot change the simulator, block limits, candidate pools, evaluation budget, outcome functions, input controls or reporting. No language model calls are needed.

## Prospective split

Use seed 312907 for generation and the unchanged BuildArena tracking seed 20261222. Use the current Windows Besiege observer and original scorers. Before each batch, check construction and exclude earlier exact geometry signatures from the overnight trial history, selected reference inventories, the two supplied Lift blueprints, and all previous blocks of the same experiment. Log each native start separately. An interrupted, incomplete start consumes an attempt and remains missing. A completion claim requires raw verification.

| Domain | Fresh evidence, blocks 0–3 | Future deployment, blocks 4–11 | Primary success |
|---|---|---|---|
| BuildArena Lift | L3 and L2 rail assemblies of half-length 1 or 3 | L3 and L2 rail assemblies of half-length 0, 2 or 4 and radially mounted engines | Official pass with no analyzer flag |
| BesiegeField Delivery | L1 and L3 vehicles with equal front and rear beam lengths | L2, L4 and L8 asymmetric chassis | Actual level win |

Use eight builds per block. This totals 64 new acquisition measurements and 128 prospective query measurements across two benchmarks. All designs in an evaluation pool are physically measured once in a common order. Each solver receives credit only for its precommitted choices. This removes simulation noise between policies selecting an identical machine. It also means that the physical budget is shared. The virtual budget charges each method for the same opportunities. The common order is generated independently of the learned ranker.

The application programs must choose their order before query physics. None can read the query receipts to decide an order. A separate controller checks plan and decision hashes before starting the tests. Keep all versions frozen for the main query. The complete pools provide the attainable ceiling at eight. Primary comparison uses only the first **two** choices per block. Report one and four choices as secondary analysis. Eight choices saturate the common pool by construction.

## Development and qualification

Use only previously captured, verified development measurements to propose changes to the updater. Use the same versioned interpreter to select a builder policy from physical evidence and to select an edit to the updater from outcomes of updater probes. Record the parent, the proposed changes, probe evidence, changes executed in the next generation and the result if the changed branch is disabled. Check the structural behavior even if a promotion fails, explicitly labeling such descendants experimental. The predeclared parents of experimental successors are never overwritten. No weak result can change the final comparison.

The two fresh calibration sets teach each frozen version independently how to rank the new problems. Start each version from scratch with identical candidate policies, physical features and labels. Include random order and a fixed mechanical prior, a fixed learner and direct similarity to previous successful examples as comparators. Keep literal copying of training programs out of query pools. These are fresh machine families and layouts on familiar released tasks. They do not constitute a blind sample of previously unknown game levels.

## Decision

Report the equal-weighted average of per-domain fractions of blocks with at least one complete success by two attempts. The paired unit is a block. Treat uncertainty as descriptive because the eight blocks per domain share settings. Also report eligible Lift height and Delivery performance. Prefer paired counts, explicit wins and losses and exact paired sign tests to unpaired launch totals. Require an exercised lineage, a verified positive change against the fixed updater and the preceding version, and no domain success loss for a positive pilot. A tie or a negative outcome counts as inconclusive or worse. No production replacement is permitted by this pilot. There is no wall-clock cutoff. The fixed block counts bound the experiment.

## Analysis choices before the deployment runs

The primary archival permutation is 81317. Four additional permutations, 81318 through 81321, check sensitivity to how archived machines were grouped. They reuse both the archive and deployment cases and are not independent experiments. Each historical domain is shuffled separately into full blocks of eight. The remainder is left out. For each block use the preceding four blocks cyclically to teach a fresh builder. The overlapping historical episodes are development data. The first round uses Lift L3 to propose an edit and Lift L2 to check it. The second uses Support L3 and Movement to propose, then other Support levels and Transport to check. These archival checks have been used in earlier research. They do not replace a fresh qualification study.

Each parent chooses among 15 one-operation rewrites. The unchanged qualification rule requires average success@2 gain of at least one percentage point and no regression in any check domain. Rejected changes can only run in a separate experimental copy. The disabled control replaces the first changed operation with its original implementation when choosing the second edit, using the same 15 second-round options and measurements. The resulting program is used for the disabled control at deployment. The three versions and this control use four-fold leave-one-block-out evaluation on 32 fresh calibration builds per family to choose one of twelve rankers, then refit on all 32. Other controls use an independent seeded permutation per pool, the mechanical prior, proximity to the strongest calibration cases, fixed ridge regression or a ranker chosen once from archival development cases. No version gets extra physical observations. CPU effort can differ between versions.

Evidence per block consists of success at attempts one and two and the best quality so far at each budget. Quality is clipped to the unit interval. Divide unflagged passing Lift height by 15,000 m, eligible Support score by 1,500 and Delivery displacement by 46 m. Displacement provides partial credit for training even when delivery fails. Movement uses 120 m for scaling and a 40 m auxiliary target. Transport uses eligible route progress and route completion within two units. None of these training choices substitutes for the primary success label.

For the primary comparison of M2 against M0, count wins, ties and losses across 16 deployment blocks. Report the two-sided exact binomial sign test on discordant blocks as a descriptive check. Show M1 against M0, M2 against M1, and M2 against the disabled control. Record how many two-choice sets changed. Secondary measures include individual successful attempts, best eligible raw value per block with failure counted as zero, and the best individual machine. A pool maximum across eight attempts is available to every method. It cannot establish that an updater found the best machine earlier. None of these secondary results can reverse a rejected qualification or the primary decision.
