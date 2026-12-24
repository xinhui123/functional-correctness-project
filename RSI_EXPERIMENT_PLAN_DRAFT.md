# Recursive self-improvement for 3D construction

Research design draft · 27 November 2026

## Current experiment priorities

Updated 24 December 2026. Use the [remaining setting IDs](reports/field_free_20261224/remaining.json) after checking newer wins. Skip BuildArena, Fly L1 and every [verified success](reports/field_free_20261224/verified/index.json). Keep Free Build enabled in the Level Editor and retain the version and placement evidence. Preserve the earlier configurations for replay. The [completed study](reports/field_free_20261224/README.md) found four new successful designs. The original updater was retained after both proposed updates failed qualification. Only Gearing L0 is open, pending a reference protocol check.

### Historical discovery priorities

The [A to E implementation plan](reports/field_autonomy_20261223/README.md) describes a proposed one-launch, fully local controller for the six weak levels. The [offline checker](reports/field_autonomy_20261223/check_plan.py) can already verify the historical inputs and proposed budget.

Updated 23 December 2026. The user paused BuildArena and repeats of successful settings. For new experiments, start with [these six BesiegeField levels](code/configs/besiegefield_focus.json). Each has a native win condition and no observed win. Recheck newer results before scheduling and remove any level that has since won. Historical runners still have broad defaults. Pass the selected level IDs explicitly when preparing a new batch.

| Priority | Setting | Native wins / discovery trials | Next question |
|---|---|---:|---|
| 1 | Delivery L9 | 0/47 | Can a steering or timing change get the ball around the turn and across the goal? |
| 2 | Fetch L1 | 0/29 | Does the machine fail to engage the object, retain it, or carry it to the target? |
| 3 | Fly L1 and L2 | 0/15 and 0/3 | Where does the flight path first miss the objective? |
| 4 | Gearing L0 and L1 | 0/2 and 0/3 | Does rotation reach the target gear? |

The [field survey](reports/overnight_20261222/field_best.csv) distinguishes native wins from score-only tasks. Leave score-only levels outside this first pass. Delivery L4 and L8 scored 1/24 and 3/24 in the [later deployment trials](reports/rsi_20261223/trials.csv). Keep them in reserve for a separate reliability study.

For the next RSI comparison, let the learner choose a physical change to a new machine. Compare it against a fixed repair using the same starting layouts and number of trials. Use native wins as the outcome and record intermediate failures for diagnosis. Use the historical results for prioritization only. Keep evaluation layouts out of learning and promotion.

## Original research design

**Research question.** Can a construction agent learn from simulated repairs, then learn a better procedure for discovering and validating the next set of construction skills? Test the second claim by giving old and new improvers the same fresh builder, evidence and budget. Test portability by deploying the learned skills and transferring the improver itself to new 3D tasks.

## Starting point

Start with direct GPT-6.1 Sol iterative repair. The Windows BuildArena construction-tree pilot went from 6/15 initial passes to 14/15 with repairs across Lift, Support and Transport L3. The Windows BesiegeField suite went from 6/25 initial to 14/25 final native wins across five settings. These figures establish working repair pipelines under their respective local protocols. In the experiment, use the same provider, model, native construction format, observations and repair limit for each paired comparison. [BuildArena pilot](LOGS/2026-W48.md#exp-2026w48-001) · [BesiegeField pilot](LOGS/2026-W47.md#exp-2026w47-016)

The research target is **learning which physical experiments will establish that a repair generalizes**. A successful local edit gives a candidate hypothesis. For example, an anchor-relative mount adjustment may improve actuator alignment on a lifting machine. The learner uses paired tests across clearance, load and attachment geometry to discover the conditions under which that adjustment is worth reusing. The recursive system can subsequently change how it chooses those tests and recognizes a failed generalization.

## Mechanism

### From repair traces to executable skills

1. **Build and repair.** Use the current one-shot Sol generator, deterministic construction checks, native simulation and up to three direct repairs with early stopping. Record constraint and score results, the actual exported geometry and per-phase observations at each revision. Preserve construction failures and successful pairs.
2. **Isolate an intervention.** Compare a parent with one feasible edit on the same scene and replay settings. If the repair bundled several changes, generate legal single-change or grouped ablations and retest. Record the intended edit, realized poses and connections from the export, observed trajectory changes, and complete-task outcome. Label physical explanations as hypotheses until tested. Mark absent telemetry as unobserved. The shared extractor exposes phase timings, and the BesiegeField monitor maps samples to exported parts. Runtime joint connectivity remains unavailable in the current trace. [Phase extractor](code/scripts/phase_evidence.py) · [Archived trace audit](LOGS/2026-W48.md#exp-2026w48-010) · [Windows monitor](BESIEGEFIELD_SUITE.md)
3. **Write a parameterized procedure.** Represent a skill as a scope predicate, typed arguments in a local attachment frame, a bounded plan-edit program or abstention, a measurable expected effect, and validation and counterexample records. For a lifting skill, the arguments can be the attachment frame, component envelope, target corridor and allowed parts. The procedure selects a valid mounting pose that preserves the specified clearance and emits operations for the benchmark's native compiler. Test the predicted change in the simulator.
4. **Test scope and composition.** Check positive cases, boundary cases, one change expected to be irrelevant, and full assemblies that combine the skill with other components. Replay parent, candidate and a matched no-op where appropriate. Record negative transfer whenever a skill degrades the complete task. The improver chooses which development probes to run. An independent qualification batch checks complete-task success and prespecified retention and part constraints before promotion.

Reuse the existing BuildArena tree compiler and BesiegeField task adapter for execution. Put the common representation above them. It should describe part roles, world and local poses, attachment edges, actuator commands and phase order, quantities with units, and observable goal predicates. Give each comparison arm the same adapter and geometric primitives. Resolve unsupported operations before simulation and log abstentions. [BuildArena compiler](code/scripts/buildarena_tree.py) · [BesiegeField adapter](code/scripts/besiegefield_core.py)

### A self-applicable improvement procedure

Version the system as $S_g=(B_g,K_g,M_g)$, where $B$ is the builder and repair policy, $K$ is the skill library, and $M$ is the procedure that extracts hypotheses, chooses experiments, revises candidates and nominates an update. Use the same typed procedure interface for improving a skill, a builder policy or an improver. Start $M_0$ with a simple reference policy that clusters controlled repair pairs, validates the proposed scope on nominal and boundary cases, then tests whole-task outcomes. All targets go through the same editable sequence of proposing candidates, selecting probes, revising from results and nominating one child. The subject determines the available probes. A skill probe runs a candidate edit in a scene. An improver probe gives the candidate procedure a fresh acquisition task and measures what it learns.

~~~mermaid
flowchart LR
    A["Builder and skill library"] --> B["Paired simulation evidence"]
    B --> C["Current improver M(g)"]
    C --> D["Builder or skill update"]
    C --> E["Revision of its own procedure"]
    D --> F["Independent qualification"]
    E --> F
    F --> G["Accepted system version"]
    G --> A
    G --> H["Successor improver M(g+1)"]
    H -->|"Applies the next update"| C
~~~

The current improver reads its own executable policy as a candidate target and proposes a behavior-changing edit to its proposal, experiment selection or revision logic. Express the edit in a bounded program over the existing primitives so it can change control flow, candidate ranking and budget allocation between probes. For example, it could discover that selecting a probe where two failure hypotheses predict opposite outcomes identifies useful repairs faster than testing the nominal case first. If qualified, the new procedure takes over both skill acquisition and the next round of self-editing. The same interpreter, allowed operations, official scorers, qualification criteria, sealed tasks and budget ledger apply to all versions. The current improver runs the search and nominates the child. Qualify builder and skill changes on fresh whole-task and retention cases. Qualify improver changes against their parent with the fresh-builder procedure below on a new qualification batch and a prespecified improvement margin. Release the qualification decision to the lineage, retain the parent for replay and seal final study queries until analysis.

| Level | State changed in this system |
|---|---|
| L0 | Repair the current design |
| L1 | Retain a scoped account of an earlier result |
| L2 | Add or revise a reusable executable skill |
| L3 | Let a fixed improver change the builder's proposal or repair policy and its skills |
| L4 | Let the active improver revise its own procedure and let the resulting version produce another improver |

**Structural demonstration.** Require an autonomous chain $M_0\rightarrow M_1\rightarrow M_2$. At each transition, record the running improver hash, self-edit target hash, candidate diff, probes, budget, qualification result and the exact successor loaded. For the second transition, record a branch introduced by $M_1$ executing during the search that proposes, tests or selects $M_2$. Replay the search with that edit disabled under the same initial evidence and cached responses to identical requests where possible. For instance, if $M_1$ adds disagreement-based probe selection, trace its choice of an acquisition challenge on which two candidate improvers are expected to learn different skills. This tests whether the new procedure participated in producing its successor. The chain establishes self-application within the versioned harness with frozen foundation-model weights.

### Judge the ability to improve a fresh builder

Define an improvement challenge $e$ with a common builder and skill checkpoint $(B_e,K_e)$, the same initial evidence and allowable development cases, and a sealed query set $H_e$. Give each frozen improver version the same acquisition cap $b$ over model tokens, calls, probes and physics trials. Let it nominate a builder or skill update using its own procedure and development scores. Run the resulting builder on $H_e$ at the same per-task deployment cap. Use the original checkpoint whenever a challenger produces no qualified update.

$$
I_b(M)=\mathbb{E}_e\left[V_{H_e}(B_e^{M,b},K_e^{M,b})-V_{H_e}(B_e,K_e)\right].
$$

Here $V$ is the family-balanced fraction of complete tasks passed. This adapts Hyperagents' improvement@k from a variant count to an explicit resource budget, with a fresh checkpoint and sealed query set per challenge. The primary comparison swaps only $M$. Name the analysis set and caps before the trial. Compare $M_1$ with $M_0$ and $M_2$ with $M_1$ on the same challenge set. Also compare the whole L4 lineage with the L3 system at the same cumulative budget. The L3 arm may spend its full allowance improving the builder and skills. Report all attempted self-edits and the resources per qualified successor across independent lineages. Run the final swap tests with the chosen improver frozen so each measures its capacity to acquire a new capability. [Hyperagents, § 5.2 and Appendix D](https://arxiv.org/pdf/2603.19461) · [STOP](https://arxiv.org/abs/2310.02304)

## Transfer tests

Define a scene by its geometry, mechanism family, part limits and initial conditions. Keep all seed repeats, revisions and near-duplicate geometries together in the split. Vary held-out parameter ranges and mechanism combinations at the scene level. Use distinct development sets for gathering experience, qualifying candidates and checking retention, plus a final sealed set. For qualification and final improvement challenges, create disjoint adaptation and query scenes. Predefine and hash the split, variant generator, adapters, feasibility controls and evaluators before running the study. Old campaigns inform setup and development. Implement and validate the new scene variants and the independent adapter before the corresponding study. The existing Windows runners cover their documented settings.

| Setting | Proposed task split | Test |
|---|---|---|
| New BuildArena scenes | Learn on Lift and Support variants. Hold out mounting orientations, spans, loads, clearances and their combinations. Include harder tasks that require two skills in one assembly. | Reuse and composition under spatial and physical changes |
| BuildArena to BesiegeField | Learn from BuildArena only. Use the known Windows scenes to check the adapter, then test on unseen Lift L5-style approach-and-lift variants and Jump L1-style timing and clearance variants. Freeze part-role mappings before test runs. | Transfer across task suites with a shared Besiege engine |
| Independent 3D assembly | Use a small frozen MuJoCo task set with a different part library. Assemble a stable payload support or fit an actuated module through an offset opening. Vary anchors, gravity-relative poses, obstructions and feasible assembly order. | Transfer across physics backends and action libraries |

For the independent probe, give the builder measured 3D part and anchor poses and ask it to emit an ordered executable plan. Score attachment and orientation tolerances, collisions, intermediate stability and final task completion with the independent evaluator. In a second probe, ask it to predict the effect of one specified change, such as narrowing a clearance or shifting a support, before simulating either member of the pair. Score the direction and occurrence of the measured effect. This gives direct behavioral evidence about spatial planning and physical prediction. Use frame transformations as a separate sanity check where geometry, controls and physics are equivariant. Hold out genuinely different geometries and constraint combinations for the primary test. [ASAP assembly sequence evaluation](https://arxiv.org/abs/2309.16909) · [MuJoCo](https://mujoco.org/)

Run two conditions on each target. **Skill transfer** freezes the source-trained skill library and evaluates first-attempt and capped-repair success with target learning disabled. **Improver transfer** starts both improvers from the same fresh target builder and skill library, gives them equal few-shot target evidence and measures $I_b$ on disjoint target query scenes. In both conditions, test an equal-budget target-only baseline using the same tool access and scoring. A skill-only swap holds $B$ constant. An improver-only swap holds both $B$ and $K$ constant. [Hyperagents transfer component ablation](https://arxiv.org/pdf/2603.19461)

Keep the local official BuildArena score and BesiegeField native wins as benchmark outcomes. Use a separately pinned functional contract for the proposed transfer variants. For example, the local BuildArena Transport L3 scorer checks displacement and a height guard. A delivery-and-return task additionally needs target arrival, payload retention and return within the time limit. Set full task predicates and tolerances before revealing query scenes. [Transport scorer audit](LOGS/2026-W47.md#exp-2026w47-006) · [BuildArena](https://arxiv.org/abs/2510.16559) · [BesiegeField](https://arxiv.org/abs/2510.14980)

## Experiment sequence

| Study | Main comparison | What would support the hypothesis |
|---|---|---|
| 0. Evidence and replay | Known valid and invalid designs, repeated physics runs, and replay of stored parent and repair exports | Observed pose changes match submitted edits, failure phases can be measured, and infrastructure failures can be isolated from task outcomes |
| 1. Skill acquisition | Direct iterative repair, same-budget fresh retries, a fixed learner with scoped textual memory, and the same learner with executable skills. In a focused ablation give the text and skill arms the same evidence. | Executable skills improve complete-task success on fresh geometry or reach a prespecified success level with fewer simulations or parts |
| 2. Value of selecting physical tests | Equal-budget fixed nominal and boundary probes, a development-tuned fixed contrastive selector, and candidate-selected probes. Audit both on the same blinded full-retest sample. | The selected tests produce more useful accepted skills per trial while preserving complete-task success and keeping false acceptances within a prespecified margin |
| 3. Recursive improvement | Freeze $M_0$ for L3 and let $M$ self-edit for L4. Match total resources and scene exposure. Run the two successor swaps and the changed-branch ablation. | Two linked self-edits with exercised changes, improved acquisition on sealed challenges, and an advantage over fixed $M_0$ at the same total budget |
| 4. Transfer | Frozen skill swap and fresh-builder improver swap on held-out BuildArena, BesiegeField and independent 3D tasks | Complete-task gains on unseen scenes. Improvements in executable planning and intervention prediction support the stronger spatial reasoning claim |

**First pilot.** Build evidence cards for archived BuildArena Lift and Support repair pairs. Choose one testable failure class, such as bad actuator alignment or premature interference with the motion corridor. Check designed and exported attachment poses and run a known positive and negative fixture through the scorer. For the first live comparison, use 12 independent held-out BuildArena variants and a single failed start per variant, shared between direct Sol repair and skill-augmented repair. Allow one additional solve and one evaluation per arm for this pilot. That is at most 24 post-start model calls and 24 candidate simulations, plus common starts and development validation. Estimate recovery conditional on the failed start. For end-to-end estimates in the main study, start from the same fresh scene for each arm and count every initial generation. Check whether the proposed skill applies, changes the intended geometry and improves the whole task. Use more than one acquisition seed before drawing conclusions about the learner.

**Inference and cost.** Use the paired task instance as the deployment unit and the independently generated lineage as the learning unit. Interleave arms on the same provider. Block by task family and difficulty. Estimate paired differences and confidence intervals with clustering for related scenes and repeated lineages. Use the pilot to estimate discordance and cost and power the main study for a minimum meaningful effect. As a planning illustration, a ten-percentage-point paired gain with 30% discordant outcomes needs roughly 230 independent pairs for 80% power at a two-sided 5% level before clustering. Prespecify the order of the successor and transfer tests, performance margins and the primary comparison in each study.

Track first-attempt success, capped-repair success, learning curves versus cumulative acquisition compute, and the fraction of successes under a fixed part cap. Compare parts among paired successes as a secondary measure. Count input, output and reported reasoning tokens, API calls, construction actions, simulator trials, elapsed time, and failures in the budget ledger. Count invalid output and construction failures in task denominators. Apply the same preregistered replay rule for verified infrastructure interruptions and report unresolved cases. Charge discovery, rejected candidates and qualification to development. Report both deployment spend and total spend per successful deployment at fixed task volumes. [Agent Plasticity](https://arxiv.org/abs/2610.08902)

## Contribution and decision gates

Auto-Robotist distills robot design search into transferable natural-language rules. ASPIRE accumulates reusable skills from execution feedback, and EvoTER checks proposed skill changes on complete tasks. STOP, Hyperagents and AIDE² give precedents for making the resulting improver the editor in a subsequent round. The investigation here is whether **learning to choose and interpret controlled physics tests improves the next round of skill discovery, and whether that procedure transfers across 3D construction tasks**. The robotics study of 123 improvement rounds supplies a direct reason to insist on complete-task verification. It reports working new capabilities while the target household task remained unsolved. [Auto-Robotist](https://arxiv.org/abs/2605.25832) · [ASPIRE](https://arxiv.org/abs/2607.00272) · [EvoTER](https://arxiv.org/abs/2611.27797) · [What Stops Recursive Self-Improvement in Robotics?](https://arxiv.org/abs/2609.31760) · [AIDE²](https://arxiv.org/abs/2609.26457)

Advance from the skill pilot once a learned procedure has an observable effect and shows benefit on fresh assemblies. Advance from the recursive pilot once the recorded descendant chain and fresh-builder comparison both support improvement. If the chain executes but the fresh-builder comparison is inconclusive, the result is evidence of self-application with uncertain learning benefit. If target gains are confined to BesiegeField, the supported transfer claim is cross-benchmark within Besiege. A finding of gains in the independent probe supports a broader claim for the tested classes of 3D tasks.

The project timeline flags repeated inconclusive work on baseline reproduction and adaptive routing. Use the verified Windows baseline as the reference for this design. A future paper-reproduction claim depends on one fidelity run with the original evaluation conditions. Settle the research comparison with paired direct-repair starts and a fresh-builder improver swap. [Project timeline](TIMELINE.md) · [Earlier research draft](RESEARCH_PLAN_DRAFT.md)
