# Autonomous improvement on six BesiegeField levels

**Completed pilot** · [Results](results.md) · [Control corrections](controls.md) · [Physical diagnostics](diagnostics.md) · [Replay instructions](REPRODUCE.md)

The sections below preserve the initial proposal. The corrected driver and final group counts are documented in the linked results.

Implementation proposal • 23 December 2026 • [Budget and seeds](plan.json) • [Archive check](archive_audit.json) • [Why the previous ranking study tied](../rsi_provenance_20261223/README.md)

**Objective.** After one launch the program generates, tests, learns, compares, keeps or rejects changes, and stops. The only simulation feedback comes from the pinned Windows BesiegeField evaluator. All model fitting is local. No Codex, other LLM, hand-picked repair or mid-run edit enters a scored run. This was the initial proposal before the live pilot.

**Two deliverables must stay separate.** The engineering result is the number of these six previously unsuccessful levels solved, with the first winning blueprint and its cost. The research result is the change in the decisions and performance of a fresh solver caused by a learned updater. A new machine record alone cannot establish the second result.

## What the next version can use

The [allowlist](../../code/configs/besiegefield_focus.json) is the only source of live levels. Reconcile newer completed receipts before launch and retire any verified winner. Exclude BuildArena, other BesiegeField levels, old solution libraries, generated hints, Sol answers and best-design retrieval. Start every learner from a specified seed. Use the old survey for diagnostics, duplicate exclusion and a disclosed development-only initialization of B. Compare with a cold start offline when the data support it.

The archive checker found **0 wins in 99 attempts with 95 distinct geometry IDs**. Prevent duplicates and near relatives crossing splits by grouping by ancestry, template and geometry before assigning partitions. Existing measurements are familiar development data. They cannot establish transfer to unseen benchmark tasks.

| Priority and evidence | First diagnostic from saved trajectories | Permitted construction changes to enumerate |
|---|---|---|
| Delivery L9, 0/47, five seconds | Project the **ball** onto ordered track segments. Track continuous forward progress, departures and loss of contact. A shot through a wall or skipping the bend gets no extra progress. | Vary axle offsets, left vs right wheel counts, track width, mass distribution and the shape of the guide around the ball. The prescribed controls have no steering command. |
| Fetch L1, 0/29, 22 seconds | At the end of approach, record tip-to-well alignment. During release, lowering and retraction, record grabber-to-ball distance, coordinated motion, rise and retention. The maximum recorded ball rise was only 0.096 m. | Vary reach, mast height, counterweight, release joint, grabber socket and one versus two winches. Preserve the UpArrow, V, M, N schedule. |
| Fly L1, 0/15, 14 seconds | Verify the O event, exported type 14 axes and root response. Reward sustained ascent within the target corridor at 160 m. | Test mirrored orientation, count, spacing, frame mass and legal wing combinations. |
| Fly L2, 0/3, 24 seconds | Same diagnostic with a 140 m destination and positive-Z wind. Measure drift after takeoff. | Use the same vocabulary with asymmetric mounting, wing placement and balance. |
| Gearing L0, 0/2, four seconds | Measure continuous target rotation relative to the board, through the original type 51 gear and pole. Check source spin and where transmission stops. | Keep the original board unchanged. Enumerate pairs of legal tabletop sockets for exactly two added type 38 cogs. Deduplicate permutations. |
| Gearing L1, 0/3, four seconds | Same measurement. Separate board motion and brief jitter from transmission. | Preserve the board. Build a graph of potential contacts for types 38 and 51. Enumerate connected paths in increasing mesh error, including detours. |

Fly has a diagnostic priority. Across all 18 trials the maximum rise above the root's height at the scheduled O press, tick 100, was under 0.001 m. The control logs record O. A key event does not establish thrust. All 18 used flying blocks and none used the permitted wing. First check the compiler's output and signed response with legal opposite orientations. If the event, asset, or scoring check fails, quarantine the level. Valid but flat responses are learning data. Do not modify bindings, physics or the official time window to manufacture lift.

Keep the original score and native win in separate columns. Compute auxiliary progress in [0,1] from a versioned task adapter. Use ordered route fraction for Delivery, the sequence of approach, capture proxy and lift toward the rim for Fetch, vertical progress with lateral error for Fly, and sustained signed gear motion relative to the board for Gearing. Use the immutable original target index for Gearing L1 even when adding more large gears. Fit any scale or clip from training data only. Validate each adapter on synthetic counterexamples and archived traces before use. Missing observations carry a mask. A proxy cannot turn a failure into a win.

## One executable loop

Implement a separate package under `code/scripts/field_autonomy/`. Preserve the earlier study and its frozen hashes. The proposed single entry point is `field_autonomy run --plan ... --run-dir ...`. This command does not exist yet. No external scheduler, paid inference, desktop agent or separate prompt between stages is required.

| New module | Implementation responsibility |
|---|---|
| `contract.py` | Read the six IDs, reject unlisted IDs and missing scope, bind seeds, splits, code and data hashes, interpreter and package versions, assets, controls, scoring, game version and budgets. Refuse conflicting resumes. |
| `designs.py` | Generate a typed graph with part IDs, sockets, orientations and joints. Attach or remove a branch, swap a legal block, mirror or move a mount, or connect sockets. Define a paired symmetric edit as one logged operation. Compile to the original construction JSON. |
| `evaluator.py` | Reuse the native catalog, validator, compiler, scene switcher and monitor. Persist each launch before the start click. Verify one machine, one asset, one execution record, and complete evidence. |
| `features.py` | Convert poses and time windows to machine, edit and trajectory features. Use target-relative axes, connection depth, symmetry, offsets and mass proxies. No setting ID, filename, historical rank or receipt path as a predictive feature. |
| `learn.py`, `policy.py`, `updater.py` | Implement B and C estimators, D experiment selection and E self-application. Store parameters, training row IDs, feature versions and seeds for every checkpoint. |
| `runner.py`, `ledger.py`, `replay.py` | One controller owns the game. Use SQLite transactions plus immutable per-attempt artifacts. Independently replay decisions before attaching outcomes. Generate a report even when all proposed improvements fail. |

Reuse [Frame and gear generation](../../code/scripts/field_generation.py), [Fetch](../../code/scripts/field_fetch.py), [Fly](../../code/scripts/field_motion.py) and [Delivery](../../code/scripts/field_haul.py) as constructors available to every method. Replace hand-ordered experiment lists with seeded sampling of legal parameter values and edits. Include a generic socket-edit stream so the search is not restricted to a single family of templates. In Gearing L0, use exact enumeration where feasible. Report exhaustion of a bounded generator separately from exhaustive coverage of the full legal space.

Use [catalog and score](../../code/scripts/besiegefield_windows_tasks.py), [validate and compile_candidate](../../code/scripts/besiegefield_tasks.py) and only the [Game.evaluate](../../code/scripts/besiegefield_online.py) evaluation interface. Follow the [field runner](../../code/scripts/field_study.py) for the exclusive game lock, stopped-state checks and native evidence checks. Its default sweep covers other settings and its planner can retain historical overlaps. Implement explicit scoped dispatch and strict duplicate rejection in the new runner. Bind all six supplied .blv files by digest in the Level Editor. Keep the existing effective part limit, control timeline, immutable board prefix and upstream collision checks.

## Implement A through E in dependency order

### A • Fixed baseline and the first real training pairs

Use a locally seeded sampler plus a fixed mechanical ranking and a uniform legal-edit control. Both get the same component vocabulary and observation budget. Include inactive or low-progress designs when legal. First establish that each action does what the compiler says. For every group, measure one fresh parent and up to three different single-edit children. Match parents and children on level, scene, controls and tracker. Randomize physical order among children independently of model predictions. Every branch records its parent and deterministic graph diff.

Before launching, generate a legal edit pool, deduplicate by graph and pose, and save the entire pool, proposals rejected by the validator and the tie-breaking seed. Generate up to 2,048 cheap proposals per group. Exhausted families yield a logged partial group or end that task. No automatic recycling of old blueprints. With fewer than four fresh designs, especially on L0, exact search can finish before any learning is possible. Such levels contribute engineering results only.

**Unit of evidence** is a parent with its observed trace, the edit, the verified child and its measured outcome. The 99 historical trials lack this controlled pairing. Never infer a counterfactual by treating two unrelated previous designs as parent and child.

### B • Learn to score an untested machine

Input is the candidate graph and public goal geometry. Fit 16 bootstrap ridge regressors, resampling whole parent groups. Normalize features on training rows. Start with a shared feature vector and family-specific output terms for the normalized progress diagnostics. Compare to a family-only model. Estimate the mean and spread of predicted progress. Only fit a separate win classifier when both classes occur with adequate independent support. Otherwise mark it unavailable. This pilot may never have enough positive examples because winning levels retire.

Use the survey as a separate development source with provenance tags, deduplicated and excluded from qualification. For the initial learned ranker, require four complete prospective training groups, two parent families and varying targets. If unavailable, fall back to A while logging B as unsupported. Before measuring each new sibling set, record A and B's predictions. Evaluate ranking regret on whole unseen sibling groups, the gap between the best available progress and the chosen child's progress. Also report exact ties and the number of different decisions. B never sees a candidate's own outcome.

### C • Learn which change repairs a failure

For each matched pair, log `(parent_graph, parent_trace_features, goal, edit, graph_delta, child_progress - parent_progress)`. Train a second regularized ensemble on that difference. Retain regressions and no-change results. Apply C only to legal children of a measured parent. Rank by predicted change. Use B where no parent trace exists. Include a control that permutes parent traces within an adapter while keeping the graphs and edits unchanged. Improvement over that control tests whether motion evidence adds anything beyond shape.

For instance a Fetch parent can reach the well but miss during retraction. The code enumerates changes to the gripper socket, winch attachment and boom length. It predicts their effects from measured pairs. No instruction tells it which of these edits will fix that case. Rewarding ball displacement alone could teach the system to knock the ball sideways.

### D • Learn which experiment is worth spending a launch on

Keep the six-level budget allocation fixed and balanced. Within a setting, use a contextual linear bandit over legal edit families and fresh mechanism families. Its context includes the failure diagnostics, past attempts on that operator, recent progress and B/C uncertainty. Log action probabilities. Reserve one in four child slots for seeded uniform exploration. Otherwise choose the arm with the highest predicted progress gain plus an uncertainty bonus, then use C to pick the edit inside that arm. Use the measured change relative to the parent as the reward and count all charged attempts. Fit only after each group's orders are committed and observations complete.

Compare against the same C ranker with a fixed sampling distribution. If repeated operator choices yield no progress, the fixed exploration slots continue sampling alternate legal families. Stop when the budget or valid set runs out. Exhaustion or a plateau is not proof of optimality.

### E • Test whether the updater improves its own next update

Implement a small serializable learning procedure `U` with operations governing how it weights training groups, chooses a regression penalty, prioritizes uncertain edits and allocates exploration. A fixed interpreter maps each legal program to the same fit and select interface. Never let this procedure edit the runner, objective, stage gate, split, validator, inputs or observation budget. No generated Python or prompt rewriting. For example, an updater may switch from weighting each repair equally to weighting each parent equally. It must apply the same rule when learning from physical edits and when learning from candidate updater edits.

1. Build development episodes from **complete** groups. Each episode offers the same training prefix, a fresh untrained B–D solver, a parent trace, legal siblings and a fixed selection budget. Hide each sibling's outcome until its choice is recorded.
2. Enumerate up to eight one-operation changes to the current updater. On development folds, reset every solver and measure how well each candidate updater teaches it. Encode an updater edit by the operation changed, its old/new values, and the distribution of gains over earlier folds. Train and select among these edits with the **current updater's own weighting, fitting and selection procedure**. Use nested folds so the score being predicted cannot be a feature for that same prediction.
3. In E1, U0 selects U1. Serialize U1 and reload it. In E2, U1 selects U2 on a fresh development fold. Give U0 the identical second-round menu and evidence as a counterfactual. Also try equal-budget ordinary parameter search. A rejected U1 may only have a research copy. A rejected lineage never replaces the incumbent.
4. Both generations must be proposed from development only. Use separate sealed qualification partitions for E1 and E2. Save proposed and retained versions, hashes, scores, ties and decisions even when nothing is promoted. If identical choices result, label the mechanism inactive for that comparison. Never resolve a scientific tie by menu position.
5. For the proposed pilot gate, require at least two adapter families with at least two complete groups each, a change in first choice, higher mean native success at one child per group and no adapter losing native successes on the matched groups. Compare U2 to U0, U1, the disabled control and ordinary tuning. Missing support, incomplete outcomes or all-zero native results mean **insufficient evidence**. Progress alone can prioritize further development. It cannot qualify an updater. This conservative pilot gate is a proposed decision rule, not a statistical significance test.

The stages answer different questions. Better training data can improve a fixed updater. A different second choice under the disabled control shows that the first change affected the next update. A further improvement on independent data at equal cost is needed to attribute performance to recursion.

## Proposed pilot budget and autonomy

A group costs at most four physics starts, one parent plus three alternatives. This is a ceiling chosen for a small engineering pilot. All six levels participate in the initial balanced rotation, starting with Delivery and Fetch. Unused starts expire. There is no 20-hour schedule.

| Wave | Groups per active setting | Maximum new starts across six | Controller |
|---|---:|---:|---|
| A | 4 | 96 | Establish fixed and exploratory groups. Collect up to 72 prospective repair pairs. |
| B | 2 | 48 | Test geometry ranking before seeing new traces. |
| C | 2 | 48 | Test repair ranking using parent feedback. |
| D | 2 | 48 | Adapt the sampling policy within each level. |
| E1 | 2 | 48 | Check the first updater against U0. |
| E2 | 2 | 48 | Check the second updater and counterfactual against fixed controls. |
| Sealed audit | 2 | 48 | Evaluate frozen policies on withheld parent families once. |
| **Total** | **16** | **384** | **64 starts per level at most.** |

**Separate the search loop from the comparison.** During A–D the active policy proposes a pool and all supported baselines log choices before the child outcomes. Train on completed development evidence only. At the end of D, freeze that evidence. In E1, E2 and audit a seeded independent sampler fixes the three siblings per parent. Each method sees the same parent and has one virtual child choice. Run the siblings once in independent order and credit identical picks from the same measurement. A method cannot use the observation of an unchosen sibling to make another choice. This evaluates repair selection on common opportunities. Testing D's unrestricted ability to invent opportunities needs separate matched searches on fresh research instances.

**First verified win always retires the setting.** Stop remaining siblings and later waves on that level, including controls. Count the win in engineering coverage. Never fill unmeasured cells with losses or drop the partial group to improve the comparison. For qualification compare precommitted choices only. A shared unmeasured choice has zero paired difference. For different unmeasured choices, report the worst and best possible difference using [0,1] bounds, and require the gate to pass at the lower bound. If the parent wins, there was no repair opportunity. Report attrition, denominators, wins, ties, losses, uncertainty by parent family and charged starts. Do not compare raw wins across waves with different surviving levels.

Solving every level in A is a successful engineering outcome and leaves no evidence for E. If the gate lacks evidence, keep the old version, save experimental copies and finish the audit on eligible levels. Do not extend the budget to find a favorable result. All six tasks have been inspected previously. New parent families test transfer within familiar levels only. A later broad RSI claim needs fresh, independently withheld task instances and a frozen external evaluator. No such extra levels are authorized by this pilot.

### State machine and recovery

```text
verify contract, environment, previous receipts and run lock
for wave in A, B, C, D, E1, E2, audit:
    prepare supported policies from permitted evidence, or log fallback
    for each allocated group in a balanced rotation of active settings:
        sample a legal novel parent from this split
        measure the parent once and verify its evidence
        if verified win, retire setting immediately
        enumerate legal edits and save the shortlist and policy choices
        measure scheduled children until win, budget, STOP or fault
        if development, update eligible models from valid completed pairs
        checkpoint model, sampler, seeds, ledger and next action atomically
    replay all saved choices without child outcomes
    if qualification, run the fixed gate and record accept or retain
freeze report and exit with a machine-readable reason
```

* **Exactly-once accounting.** Persist `proposed → valid → prepared → start_pending → scored | quarantined`. Write and flush the pending record before a start is possible. On restart, recover a complete matching capture or charge and quarantine the ambiguous attempt. Never silently relaunch. Limit retries to two before a start and only in a verified stopped scene. Invalid candidates spend the offline proposal allowance. Log wall time, failed preparations and simulator starts separately.
* **Bounded recovery.** Respect the existing STOP signal, user activity and exclusive runner. If the app cannot be verified stopped and safe, stop the run with its checkpoint. Quarantine mismatched assets, controls and corrupt telemetry. Never convert them into negative training labels. No autonomous game installation, source patching, metric changes or escalation of permissions.
* **Data isolation.** Assign all descendants to their parent's split before results. Use distinct training, qualification 1, qualification 2 and audit roots. Do not split almost identical variants across roots. If a family cannot supply distinct groups, mark it insufficient. Give the evaluator exclusive access to sealed outcomes and pass only permitted feature rows to the learner. A separate read-only reporter joins committed order hashes with receipts. No best-of-seed selection. Any post-freeze change starts a new version, and exposed evaluation rows become development-only.
* **Reproducibility.** Store run, task, group, split, seed, code version, policy version, parent, edit, program, BSG hash, sampled alternatives, prediction, uncertainty, selection probability, launch and outcome in the ledger. Preserve the original native win even if trajectory plausibility is flagged for separate reporting. Package unlabeled decision inputs and expected choice hashes like the [prior replay](../rsi_provenance_20261223/README.md). Same decision inputs must reproduce the same actions. Fresh game trajectories may vary.

## Implementation and acceptance order

1. **Offline first.** Build the scoped ledger, legal edits and replay backend. Round-trip all six task adapters and exercise the entire state machine on synthetic rewards where the correct edit is known. Test all-zero labels, tied actions, unreachable cogs, corrupt inputs, injected evaluation labels, crash before and after launch, and resume. Fail any run that touches a provider or an out-of-scope setting.
2. **A then B/C.** Build trajectory features and pair storage, then the local learners. Compare the same predictions before and after restarting from a checkpoint. Require training provenance for every pair. A new graph must pass validate and compile before any launch.
3. **D then E.** Add adaptive sampling, two-generation updater proposals, the disabled control and isolated qualification. Use one synthetic task where a changed updater helps and one where it hurts. Verify the latter stays rejected even when a later result looks promising.
4. **One unattended pilot.** Only after those tests pass, freeze the manifest and execute through the normal game runner. Publish the ledger, failure reasons, best verified machines, stage comparisons, code/seed manifest and replay together. Report inconclusive stages explicitly.

## Original planning check

From the nested research checkout, this command audits the existing survey and the proposed budget. It never starts Besiege, trains a model or launches a campaign.

```powershell
& .\baseline\BuildArena\.venv\Scripts\python.exe -B .\reports\field_autonomy_20261223\check_plan.py
```

The [checker](check_plan.py) verifies the saved level and trace hashes against the survey and recheck table, matches the stored analysis and blueprint identifiers, checks the scope and budget, and recomputes the two rise diagnostics from raw samples. It does not verify new game state or replace the future live preflight.
