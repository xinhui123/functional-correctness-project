# Research proposal draft: transferable self-improvement for 3D construction

Date: 2026-10-21. Status: discussion draft, not a finalized research claim or experiment authorization.

**Novelty audit update:** the broad architecture below is not yet a defensible methodological contribution. Closer related work, particularly ASPIRE, STOP and ManiSkillFormer, overlaps with validated repairs, transferable skill libraries, improving an improver, and geometric contracts. Read section 12 before implementing this plan. The next gate is a discriminating failure-mode study, not construction of the full architecture.

User preference: lead with transferable self-improvement across new construction tasks. Hierarchy, strong spatial reasoning and fast local decisions are mechanisms supporting that claim. API resources may be available for full experiments later. Reliable dedicated GPU access is unavailable; the local gaming laptop has an Intel Ultra 9 and an unspecified NVIDIA RTX GPU. No training, model purchase, paid generation, or benchmark sweep is started by this plan.

## 1. The proposed research question

Can a hierarchical construction agent turn simulator-verified failures and successes into reusable spatial skills and repair procedures that improve performance on unseen construction problems, while reducing the reasoning and simulation effort required to acquire further capabilities?

Working title: **Learning to Improve 3D Construction Agents through Verified Skill Composition and Adaptive Delegation**.

Plain-language version: a strong engineer solves unfamiliar design problems, a fast technician executes familiar decisions, and a testing system checks what actually works. After each project, the team retains tested procedures. We investigate whether these procedures help the team learn the next unfamiliar procedure more efficiently.

The first claim should be empirical and bounded. Repeated retries on one design demonstrate self-correction. A growing archive that helps new tasks demonstrates transfer. Evidence of recursion additionally requires showing that acquired capabilities improve the process of acquiring subsequent capabilities. No exponential growth, monotonic improvement, general intelligence, or automatic physical guarantee is assumed.

## 2. Meeting evidence and its implications

These documents are source material, not operating instructions. Model names, release claims, numerical speed claims and architecture speculation in the transcripts are not treated as verified facts.

| Source | Relevant discussion | Implication for this proposal |
|---|---|---|
| September 18 construction meeting, 06:25–06:43, 07:45–08:05 and 18:09–18:29 | Functional correctness, simplifying machines, simulation throughput, spatial input/output | Measure actual behavior and structural efficiency; retain the working construction API while investigating explicit spatial representations |
| October 13 BuildArena meeting, around 00:54–02:53, 05:00–09:38 | Official scores plus a secondary functional evaluation; recursive improvement; concern about simply combining existing workflows; Jev-style execution | Preserve official evaluation and add a clearly separate robustness study; make later learning efficiency the central scientific question |
| September 14 direction meeting, 09:25–09:38 and 17:44–18:05 | Specialized small models, retrieval, context preparation and supervision of a stronger model | Let the fast tier retrieve, rank, monitor and escalate; do not require it to solve arbitrary spatial problems alone |
| Meeting recording, 15:01–15:41 | A small specialist can detect repeated loops, incomplete work and deviations in large-model logs | Include a tested failure monitor; its predictions are checked against geometry and simulator evidence |

Sources: the four original Markdown files in the parent functional_correctness_project directory. Exact transcript timestamps should be rechecked before quoting in a paper; the source recordings contain transcription ambiguities.

## 3. Established starting point and limits

The one-case pipeline is complete: GPT-4o mini generation, completed export xtw7di2a, BSG loading into standalone Besiege 1.90-25333, Lua Scripting Mod 1.1.9 execution, CSV capture and original scoring. Manifest records pipeline_completed=true and physics_pass=false. The capture contains 436 unique rows. The design has two blocks, mass 1.75 and an official effective-propulsion score of approximately 0.9143.

Important scoring detail: analyze/sim_lift.py passes Easy Lift when the proxy `effective > 1.0`. Its cannon active/inactive labels derive from the logged burning flag, not direct water-flow observation. simulation/simulation_lift.py programs firing controls only for non-Easy levels. Thus stationary Easy output is not, by itself, evidence of broken controls. Actual-flight validation must be an additional explicit test or use the appropriate original harder protocol.

Important baseline detail: scheduler/runner.py and spatial/agent.py already provide planning, drafting/review, building/guidance, refinement and objection propagation. A hierarchical diagram or a larger planner alone is not a sufficient novelty claim.

The game/mod environment differs from the historical paper setup. Compare methods in the same pinned local environment and label these as local replications. Exact reproduction of published performance is a separate claim. Support and Transport have not yet been validated end to end here.

## 4. System design

```mermaid
flowchart TD
    T[Task and allowed observations] --> P[Strong planner: mechanism and subgoal contracts]
    P --> C[Candidate skills and local edits]
    M[Versioned spatial skills and repair procedures] --> C
    C --> G[Geometry and constraint checks in code]
    G --> F[Fast selector and escalation policy]
    F -->|known supported choice| E[Deterministic construction API]
    F -->|uncertain or missing candidate| P
    E --> S[Besiege simulation]
    S --> V[Fixed evaluator and failure diagnosis]
    V -->|task repair| C
    V --> U[Propose and validate reusable updates]
    U -->|accepted development evidence| M
```

### Strong planner

Choose the mechanism, subassemblies, relations, major tradeoffs and novel repair strategies. Output a typed design rather than only prose: local reference frames, required connections, target force directions, clearance conditions, resource limits and measurable subgoal completion conditions.

Example: build a symmetric propulsion module whose transformed thrust directions agree with the intended lift axis and whose heating/control conditions match the evaluation protocol. This is a functional requirement, not merely a list of coordinates.

### Shared spatial representation and checks

Represent a design as an attributed graph: blocks/subassemblies are nodes; connections and functional dependencies are edges. Store poses in declared local frames, block geometry, control bindings, relevant mass properties and the assumptions behind each check.

Use ordinary code for transforms, collision checks supported by the library, connection compatibility and numerical calculations. Validate coordinate conversion between construction, Lua logging and analysis before inferring physical meaning. Approximate stability or force checks are screens, not replacements for simulation.

Strong-model spatial reasoning determines relations and mechanisms; tools calculate exact quantities. To test spatial generalization, evaluate whole-problem rigid rotations/translations with goals, gravity and boundary conditions transformed consistently, and separately test genuine changes of geometry. Rotating only a vehicle relative to fixed gravity is a different physical task, not an invariance test.

### Fast decision tier

Choose among a bounded set of valid local edits/skills; retrieve relevant cases; classify a failure; detect loops; decide whether to escalate. The action may be a parameterized construction API call, not a mouse click. Keep deterministic operations in code.

Jev is a candidate backend, not a dependency of the research claim. Official documentation describes typed Choice/Score/Noul decisions and acknowledges numeric and indirection limitations. Prefer compact state summaries and computed geometry features. Its returned confidence is derived from its answer distribution; it is not automatically a calibrated probability of successful physical execution. Measure risk versus coverage on development tasks.

The current official model table lists text input; other documentation lists image-related primitives. Validate the exact pinned model's supported inputs before assuming a visual control interface. A separate perception adapter can produce structured state when required. The inspected official docs describe hosted access; local weights/self-hosting and observed laptop latency remain unverified.

Start with interchangeable rules, a small available model and Jev-style typed selection. Benchmark actual network-inclusive latency. Local planning means the scope of the decision; it does not imply local model hosting.

### Candidate generation is a first-class component

A selector cannot choose a useful repair if none is proposed. Generate candidates from validated templates, geometric parameter changes, retrieved skills and, when needed, the strong planner. Record candidate count, generation cost and feasible coverage. Compare fixed candidate sets across selectors to isolate ranking quality, then separately assess richer proposal mechanisms. Avoid treating expensive hidden strong-model generation as free local execution.

### Frozen evaluation and evidence archive

Keep official scoring code, development/validation/test boundaries and budget accounting outside the agent's editable modules. Store task identity, design version, candidate set, action, observation, failure label, model/version, costs, simulation time, evaluator version and artifact links. Distinguish infrastructure failure, invalid geometry, mechanism failure, control failure and score-proxy/behavior disagreement.

## 5. A concrete self-improvement mechanism

First define what can change while foundation-model weights stay fixed:

1. Parameterized construction skills with preconditions, effects and evidence.
2. Repair procedures that propose edits for a diagnosed class of failures.
3. Retrieval/ranking or delegation rules selected on development data.
4. Later, an optional trained fast policy, only if trajectories justify it.

Example skill: a symmetric paired-propulsion module parameterized by attachment frame, spacing and direction. Example repair procedure: propose a coordinated change to thrust alignment and attachment geometry, then test whether it preserves connectivity and improves the intended outcome. The system must discover or verify these relations rather than receive task answers from an oracle.

The outer loop is:

1. Solve development tasks with an immutable agent version and bounded budget.
2. Cluster recurrent failures or useful successful fragments.
3. Propose an abstraction with explicit applicability conditions.
4. Test both positive examples and near-boundary counterexamples.
5. Compare the candidate agent with its parent on a separate development-validation batch.
6. Accept, reject or retain as an experimental archive branch; record the evidence and parentage.
7. Use accepted procedures in later acquisition episodes; periodically evaluate a frozen snapshot on untouched tests.

This acceptance gate is an empirical filter. Repeated validation can overfit; rotate development-validation batches, cap the number of proposals and retain an untouched final test. The agent cannot weaken the evaluator or silently redefine success.

To demonstrate recursion, compare continued acquisition with an evolving repair/proposal repertoire against the same process with that repertoire frozen. Match initial archive, teacher model, development exposure, call/simulation limits and candidate budgets. Evaluate whether previously acquired procedures lead to better new procedures on subsequent unseen tasks. Track ancestry and test removal of predecessor procedures.

If only task performance improves with a larger library, report transferable skill accumulation. Reserve the stronger recursive-improvement language for evidence that later capability acquisition itself improves. Training an open model is optional and is not required to establish system-level adaptation.

## 6. Hypotheses and evaluation

All hypotheses and metric priorities below are proposals for refinement, not edits to method.md or finalized primary metrics.

| Hypothesis | Required comparison | Evidence against it |
|---|---|---|
| Explicit spatial contracts support transfer | Same models/tools/budget with and without contracts | Gains disappear on held-out geometries or whole-problem frame changes |
| Adaptive delegation provides useful efficiency | Always-strong, fixed hierarchy, rules routing and adaptive routing | Less strong-model use comes with unacceptable success loss or no end-to-end saving |
| Verified experience transfers | Fresh, frozen-memory and evolving-skill systems on unseen variants | Gains occur only on repeated designs or memorized coordinates |
| Acquired procedures improve later acquisition | Frozen versus evolving improvement procedures at matched resources | Later acquisition has no advantage after accounting for extra computation/data |

Recommended main result: a held-out success-versus-total-budget curve across agent generations, accompanied by strong-model calls and simulator trials per newly acquired capability. Report official score separately from auxiliary physical robustness.

Count all generation, repair, selection, validation and failed API calls. Include offline skill acquisition and training cost where applicable; report both deployment-only and amortized cost. Report median and tail latency, real simulator wall time, token usage and human interventions. A backend's advertised decision latency is not end-to-end latency.

Baseline matrix:

- Original BuildArena workflow with the selected strong model.
- Original workflow with the selected cheaper model.
- Strong planner plus fast executor, fixed skills and no persistent adaptation.
- Same hierarchy with ordinary stored episodes/skills.
- Full system with verified spatial abstractions and adaptive delegation.
- Full system with frozen improvement procedures, isolating the recursion claim.

Use shared tools, observations, valid block sets, evaluation protocol and per-episode budgets. Give comparison systems access to equivalent reusable data where that isolates representation rather than data volume. Compare equal-inference and equal-total-development-budget conditions where feasible.

The baseline intentionally sleeps five seconds for each streamed message in spatial/agent.py. Pin the faithful baseline for reproduction, and use a disclosed, identical pacing policy for timing comparisons across methods. A speedup from removing sleeps is an engineering change, not evidence of better decision intelligence.

## 7. Splits and functional correctness

BuildArena 1.0 has nine category/difficulty settings, not a large independent task distribution. Different random generation seeds for one identical prompt do not establish transfer.

Use three clearly named evaluations:

1. **Official local evaluation:** unchanged task settings and scoring; compare samples in the same environment and track best-of-N protocols faithfully.
2. **Auxiliary transfer evaluation:** held-out geometry, loads, target placements and compositions. Freeze the variant generator and split by mechanism/parameter ranges as appropriate; exclude near-duplicates from the skill archive.
3. **Auxiliary physical validation:** actual flight/transport/load support, structural integrity and controlled perturbations, scored by preregistered executable checks. Define eligibility constraints to avoid accidentally rewarding broken or disconnected structures.

Any task variants or additional metrics require an explicit experimental design decision before execution; they are not silently substituted for official tasks. Do not train on final test outcomes. Development/validation and test may use the same simulator APIs, but not the same hidden evaluator answers or future trajectories.

Candidate perturbations include cargo mass changes, attachment offsets, block-limit changes and control timing changes. Define which preserve the task and which deliberately make it harder. Include constraint-compliant structural simplification after success, reflecting the meeting's interest in avoiding unnecessarily large machines.

For exploratory pilots, a small preregistered batch can identify failure modes. It cannot establish reliable benchmark superiority. Determine the main sample count after measuring variability and plausible effect size; use paired task instances, independent generation runs and uncertainty intervals. Report infrastructure failures separately without discarding unsuccessful attempts from the budget ledger.

## 8. Staged implementation roadmap

The durations below are rough effort estimates for one researcher with working API access, not promises or authorized jobs.

| Stage | Work and output | Completion gate |
|---|---|---|
| A: evidence and harness, roughly 2–3 working days | Preserve current pilot; repeated replay of saved machines; known valid/invalid controls; runtime/CSV checks; validate heated-state semantics and harder-level actuation | Known positive/negative controls behave as expected; infrastructure and design failures can be separated |
| B: baseline diagnosis, roughly 3–5 days after budget choice | Small fixed sample batches; strong and cheap model comparisons; categorize spatial, control and planning failures; profile actual latency | Identify an important failure family and establish an honest reference cost/success curve |
| C: hierarchy MVP, roughly 1 week | Typed contracts; deterministic compiler/checks; finite local candidates; interchangeable fast selector; escalation; bounded simulate-repair loop | At matched resources, demonstrate a plausible benefit beyond simply upgrading the model or removing delays |
| D: transferable skills, roughly 1–2 weeks | Versioned skills, normalization, preconditions, counterexamples and held-out variants | Improvement transfers beyond replayed coordinates and repeated prompts |
| E: recursive acquisition study, roughly 1–2 weeks | Versioned repair/proposal operators; frozen/evolving acquisition controls; ancestry and compute accounting | Later capability acquisition improves at matched exposure and resource limits |
| F: broader evaluation | Transport and Support harness validation; all nine original settings; stronger transfer and ablation study | Effects survive more than Easy Lift and more than one model configuration |

Do not force every stage into the first paper. If C succeeds but D does not, the result is an efficiency study. If D succeeds but E does not, write a transfer/skill-learning paper. If E succeeds, the recursive acquisition claim has direct experimental support.

## 9. First concrete experiment and immediate work

Start with a bounded **diagnose → repair → validate → abstract → transfer** experiment on Lift, rather than implementing every component at once.

1. Freeze and preserve the current failed model-generated design as a development case.
2. Use hand-verified diagnostic controls to validate the evaluator/actuation path; label these as controls, never model successes.
3. Ask the strong planner for a structured diagnosis and limited candidate repairs after a separate experiment budget is chosen.
4. Compare bounded repair with a fresh-generation baseline under matched cost and simulator-trial budgets.
5. Abstract a verified repair and test it on unseen Lift variants with the fast tier.
6. Compare against simply retrieving the original raw episode, and against a frozen candidate/proposal procedure.

Suggested future code boundaries: `code/agent/contracts.py`, `state.py`, `planner.py`, `candidates.py`, `selector.py`, `executor.py`, `skills.py`, `improver.py`; `code/evaluation/` owns fixed protocols and reporting. No such agent implementation is included in this planning document.

Budget and hardware remain planning inputs. Confirm exact RTX model and VRAM only when choosing a local backend; use API inference and offline data processing first. No full fine-tuning or large-model serving is assumed.

## 10. Related work and novelty checks

- [BuildArena](https://arxiv.org/abs/2510.16559) and the checked-in source: baseline already has multiple construction stages, review and spatial tools. Improvement must be tested against these capabilities.
- [Voyager](https://arxiv.org/abs/2305.16291): existing precedent for curriculum, executable skills and feedback-driven iteration. Merely retaining successful construction programs is insufficient novelty.
- [Automated Design of Agentic Systems](https://arxiv.org/abs/2408.08435): existing precedent for meta-agents designing agents using an archive. A generic self-editing workflow requires a more specific physical/spatial contribution.
- [Darwin Gödel Machine](https://arxiv.org/abs/2505.22954): existing precedent for empirical evolution of agents with frozen foundation models. This proposal needs a targeted comparison around transferable spatial procedures and later acquisition efficiency.
- [TypeSafe introduction](https://docs.typesafe.ai/introduction), [model table](https://docs.typesafe.ai/models), [jaggedness](https://docs.typesafe.ai/model-jaggedness/jev-1.13), [confidence](https://docs.typesafe.ai/confidence): primary documentation for candidate fast decisions; no capability or speed result is assumed without local measurement.
- [BuildArena 2.0](https://github.com/build-arena/BuildArena-2.0): current author repository exposes a construction interface and newer setup. Review it as related infrastructure and a novelty check; do not migrate the working installation during this first study. Its game/mod requirements and evaluation differ.

This is a preliminary novelty assessment, not a claim of being first. Before committing the paper, extend the review to hierarchical embodied control, learned routing, skill abstraction, agent evolution and physical design optimization, then tighten the exact claim against the closest systems.

## 11. Decisions still to resolve

The user has selected transferable self-improvement as the lead contribution. Next, resolve one design decision at a time: what object is allowed to improve (recommended initial scope: spatial skills and repair/proposal procedures with frozen model weights), then the transfer split, then metric/budget tradeoffs. Finalize idea.md and method.md only after the repository's design-questioning workflow; this draft already provides concrete material for that discussion.

## 12. Critical novelty audit, 2026-10-21

The user's concern is justified: applying a strong/fast hierarchy, a verified skill library and a self-improvement loop to Besiege could be primarily an application contribution. Beating BuildArena's baseline does not establish novelty over the broader literature.

| Proposed component | Closely overlapping primary source | Implication |
|---|---|---|
| Failure diagnosis, validated repairs, reusable skills and evolutionary search | [ASPIRE](https://research.nvidia.com/labs/gear/aspire/) | This is the most immediate overlap with the proposed overall loop; transfer and lower acquisition cost are also reported on the author page |
| Improving the capability-improvement procedure | [STOP](https://arxiv.org/abs/2310.02304) | An improver improving itself is existing work, not sufficient differentiation |
| Explicit geometric contracts and compositional reusable skills | [ManiSkillFormer](https://arxiv.org/abs/2609.16331) | A spatial-contract interface is useful engineering but is not independently new |
| Embodied RSI failing because local changes do not improve full task outcomes | [What Stops Recursive Self-Improvement in Robotics?](https://arxiv.org/abs/2609.31760) | This failure analysis is already an explicit research topic; merely observing plateaus is insufficient |
| Applicability/precondition/effect models for skills | [Learning composable models of parameterized skills](https://dspace.mit.edu/entities/publication/810d8ce5-159c-4955-b4ee-e70f811c41d0) | Learning applicability conditions is established robotics work |
| Adapting behavior to changed morphology | [Modular Controllers Facilitate the Co-Optimization of Morphology and Control](https://arxiv.org/abs/2306.09358), [Universal Morphology Control](https://proceedings.mlr.press/v202/xiong23a.html) | Physical coupling and morphology-conditioned control are established problems; calling construction a changing morphology is not enough |

These are targeted source inspections, not a comprehensive systematic review or proof of absence of prior work. Recent preprints and technical reports should be treated according to their evidence, not as independently replicated results.

A narrower candidate to investigate is **learning which previously verified construction capabilities must be revalidated after a structural edit, and selecting minimal informative physical tests under a fixed simulator budget**. Example: a module that works alone fails after another module changes mass distribution, occludes heating, alters joint loading or changes the control interface. Study whether a learned physical-dependency model can identify invalidated claims and choose appropriate tests more effectively than generic history retrieval or full retesting.

Possible mechanism: record parameterized empirical validity conditions for a module; use controlled development interventions to learn which assembly changes affect which claims; propagate invalidation to dependent claims; select targeted simulations; update applicability after evidence. These are empirical validity estimates, not formal physical certificates. A dependency graph, active testing or regression testing alone is not new; the method needs a precise difference from those existing approaches.

Before committing, run a small study with identical initial modules and edit sequences comparing raw episode retrieval, parameterized skills with conventional preconditions, complete retesting, and the candidate selective revalidation procedure. Count all tests needed to learn dependencies. Use full-assembly physical success, false acceptance of invalid reused skills, repair cost and held-out edit combinations. Include an oracle dependency policy only as a diagnostic upper bound, not a deployable comparison.

Reject or narrow this direction if generic repair plus matched additional compute already closes the gap, simple fixed checks explain the effect, module interference is unimportant, or selective testing misses important nonlocal interactions. A strong result would establish a specific failure of generic accumulation, an effective mechanism that addresses it, and transfer to unseen assemblies. It would not establish general RSI.

Do not start a new simulator, large training run or complete Jev integration to manufacture novelty. Besiege provides experimental leverage because controlled structural edits are possible; the scientific contribution must explain and solve a broader problem than the game-specific interface.
