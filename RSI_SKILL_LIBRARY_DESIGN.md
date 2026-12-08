# Construction skill library design

Technical design · 30 November 2026

Keep the repair archive, candidate registry and active library separate. The archive records what was tried and what happened. Candidates describe replayable edits worth testing. The active library contains immutable skill revisions and the verified conditions under which the builder may apply them. The direct Sol workflow is the fallback and the deployment comparator. This extends the existing RSI proposal and qualification design. [Self-edit implementation](RSI_SELF_EDIT_IMPLEMENTATION_PLAN.md) · [Experiment plan](RSI_EXPERIMENT_PLAN_DRAFT.md)

## From a repair to a candidate

Record every usable repair transition, including failed and unchanged outcomes. Store the task and scene hash, parent and child programs, native build results, measured geometry diff, scorer version, both outcomes and resource usage. Distinguish changes that the repair requested from those present in the export. Deduplicate repeated ingest of the same run and revision.

Normalize an interesting edit into an action on geometric roles. In the archived Lift L2 case, four new braces connected the upper and lower corners of an existing frame. The stored skill should refer to the four corners and their compatible faces. A skill instantiated on a different frame resolves those roles to the current part IDs. The archive supplies a fail-to-pass result for the complete four-brace addition and a starting point for testing tie and diagonal subsets. [Lift L2 before/after evidence](outputs/buildarena_repair_changes_20261125/case_changes.jsonl)

Use the following decision order after ingest.

1. **Link evidence to an existing skill** when the new edit is an instance of its parameterized recipe. Record whether the case is inside its verified scope and whether the outcome supports or challenges its claimed effect.
2. **Propose a revision** when the lesson improves an existing procedure or changes its applicability. Examples include choosing shorter diagonals, adding a clearance precondition or extending the procedure to a newly tested frame type.
3. **Propose a new variant or family** when there is a distinct reusable intervention. Require identifiable inputs, a compilable edit and an observable prediction. A clean isolated repair can justify a candidate. A bundled revision first supplies hypotheses for isolating the edits.
4. Keep the evidence available when generalization is uncertain. The proposer can batch related unexplained cases and revisit them when additional evidence appears.

Experience-driven skill extraction overlaps with Auto-Robotist and ASPIRE. EvoTER also uses execution and diagnostic records to add or revise skills, tries alternative parameters during diagnosis, and compares candidate and incumbent libraries on matched complete tasks. The library lifecycle here adapts those established ideas to construction edits. The proposed research contribution is the procedure below for finding sufficient structural edits and measuring where they stop working. [Auto-Robotist](https://arxiv.org/html/2605.25832v2) · [ASPIRE](https://arxiv.org/html/2607.00272v2) · [EvoTER, Section III-C](https://arxiv.org/html/2611.27797v1#S3.SS3)

## Skill and release records

Implement three content-addressed records and one execution receipt.

| Record | Fields |
|---|---|
| `SkillRevision` | Family ID, variant ID, parent revision hash, stage, required adapter capabilities, parameter schema, predicates over facts, role bindings, bounded edit program and expected effect. |
| `Qualification` | Skill revision hash, adapter and scorer versions, comparator policy, task split, eligible scope cells, paired outcome counts, regression results and costs. Reference the exact replay artifacts. |
| `Release` | For each qualified scope cell, the eligible revision hashes and their selection priority. Pin the selection rule and qualification configuration. |
| `Invocation` | Release hash, scene and parent hashes, eligible and rejected skills, bound arguments, chosen revision, emitted edit, exported change, result and fallback. |

Use a stable family ID for a physical effect and the roles involved, such as stabilizing an open frame by connecting its corners. Use a variant ID for a distinct reusable recipe within the family. Full ties and diagonals and a diagonals-only recipe can be challenger variants within the same family. Store a recipe hash over the typed bindings, parameter schema, canonical edit program and effect contract. The revision hash also includes its declared applicability and execution limits. Qualification records hold the currently verified scope. Exclude timestamps and accumulating evidence from both hashes. Exact duplicates share the same skill object. Evidence and promotion decisions are append-only records.

For `brace_four_corner_frame`, a scope cell can specify the repair stage, native brace support, frame span range and four resolvable corner roles. The precondition checks the current frame and a measured symptom such as rising and then losing elevation. It treats the proposed bracing effect as a hypothesis. The output is a patch that adds connector operations between the bound faces. Its geometric postcondition checks that the four connectors were exported at the expected locations and that the original part poses were preserved. Record whole-task success and elevation change separately.

## Selecting a skill for a new structure

Run the same selector at two distinct points in the builder.

- **Construction.** After Sol returns a draft tree or operation list and before the first physics test, extract draft geometry, attachment roles and task constraints. Invoke a construction-qualified skill when these facts satisfy its inputs. For example, a validated bridge-construction recipe could complete a load path once the deck and bearing anchors are present.
- **Repair.** After a failed physics test, add exported geometry, control phases and measured symptom facts. Invoke a repair-qualified skill when these facts satisfy its inputs. For example, verify the four corner roles and the observed lift phase before considering the brace recipe.

Use rule-based retrieval in the first version. Index active entries by stage and required adapter capabilities. Filter by verified scope, available budget and deterministic role binding. Conditions evaluate to true, false or unknown. Only an entirely true condition set and valid binding make a skill eligible. Missing telemetry or ambiguous attachment roles cause abstention. Record the reason.

~~~python
def choose_skill(release, context, budget):
    facts = extract_facts(context)
    eligible = []
    for entry in release.lookup(stage=context.stage, capabilities=context.capabilities):
        if not entry.verified_scope.covers(facts):
            continue
        if evaluate_predicates(entry.predicates, facts) != Truth.TRUE:
            continue
        binding = bind_roles(entry.parameters, facts)
        if binding is None or not budget.can_attempt(entry, binding):
            continue
        eligible.append((entry, binding))
    return choose_by_release_priority(eligible, facts) if eligible else None
~~~

Set priority using paired comparisons on the relevant scope cell and stage. Prefer reliable whole-task benefit, then efficiency and smaller successful designs at the accepted success margin. Rank overlapping variants with results from the same starts and comparator. Where alternatives lack comparable evidence, use a single qualified default for that scope and test challengers offline. Stable IDs break exact ties. A raw win rate across unrelated scenes does not define priority.

Start the first experiment with one skill attempt in the repair loop. A submitted skill revision consumes one post-start attempt under the same cap as an ordinary repair, including construction failures. If selection or in-memory preflight abstains, use the direct repair path. If a submitted skill fails, preserve both revisions and let direct Sol use the remaining attempts. Log the observed result as evidence. For construction, apply the same mechanism to the draft and qualify the resulting policy against Sol's original draft under the same first-attempt budget. Structural checks at this stage use the draft or a verified build preview. Repair-only evidence does not qualify a construction-phase skill. Test useful combinations separately before applying multiple skills to one structure.

## Verifying usefulness

Use the native compiler, simulator and scorer for both members of each pair. Keep scene, starting program, control schedule unless the skill edits it, resource caps and replay settings fixed. Hash the split and include independent task variants rather than counting multiple repairs of one start as fresh cases. [BuildArena repair runner](code/scripts/buildarena_adaptive.py) · [BesiegeField compiler](code/scripts/besiegefield_tasks.py)

| Test | Comparison | Evidence needed |
|---|---|---|
| Edit realization | Original program versus the program with the skill applied | The native export contains the intended edit. Scope, compatibility, part limits and preserved geometry meet the contract. |
| Physical effect | Same failed start with and without the skill | The measured effect improves and the whole task passes more often. For bracing, compare the original, ties only, diagonals only and all four braces under the same actuation. |
| Deployment utility | Direct Sol versus the skill selector with the direct Sol fallback | The skill policy improves full-task success, or preserves success within a prespecified margin and saves calls, trials or parts. Both arms have the same allowed opportunities. |
| Retention and scope | Previously passing cases plus fresh eligible geometries and boundary cases | The procedure behaves within its declared conditions and abstains outside them. Check composition before enabling two skills together. |

For every comparison report paired wins, losses and ties. If each arm is scored pass or fail, the mean gain is `(wins - losses) / paired_starts`. Use the task's complete functional outcome alongside native pass when the native result measures a proxy. For instance, an early native Lift L5 win is evidence about the approach trial. An actuated lift claim needs a recorded lift phase and payload-height outcome. [Lift L5 trace audit](LOGS/2026-W48.md#exp-2026w48-009)

A proposed first screen starts with an isolated replay of the saved brace edit. Then compare the two deployment policies on eight fresh paired starts spanning nominal and difficult eligible geometry. Advance to a larger qualification batch when the intended edit is realized, at least two fresh starts pass only with the skill policy, and zero pass only with direct Sol. Use this small screen to prioritize experiments and estimate variance. For activation, fix the scope, primary success or efficiency claim and margin on development data, then evaluate a separate paired batch. Qualify on a positive lower confidence bound for success gain, or a predeclared noninferiority margin on success with a meaningful measured resource saving. Check required retention cases in both paths. Keep final paper-test scenes separate. Report total attempts, wall time and model calls, including the skill trial and fallback. Compare parts on paired successes and report pass count under a common part cap.

## Deciding whether two repairs share a recipe

A repair is one application of a recipe. Two edits are instances of the same recipe when **one executable program emits both using different role bindings and allowed parameter values under a common effect contract**. Whether it achieves that effect determines its verified scope. A failed application can therefore supply counterevidence about scope while retaining the same recipe identity. Learning an applicability model for parameterized skills has precedent in robotics. [Learning composable models of parameterized skills](https://dspace.mit.edu/entities/publication/810d8ce5-159c-4955-b4ee-e70f811c41d0)

1. **Extract a local change.** From the before and after programs and exports, describe the part and attachment roles the edit touches, the operations on them, the relevant control phase and the measured effect. For braces, the neighborhood can be four corner parts, their compatible faces and the added edges. Resolve roles against the parent geometry. Preserve operation dependencies, face directions and the difference between geometry and control edits. Use hashes to detect exact normalized duplicates. Snapshot pose sets alone can establish differences in geometry, so use the construction programs to establish attachment relationships. [Existing repair audit](outputs/buildarena_repair_changes_20261125/audit.py)
2. **Propose a shared procedure.** Retrieve related entries by affected roles and claimed physical effect. The proposer can suggest a correspondence between their roles, a common program, which differences become physically meaningful parameters and a scenario where the recipes could disagree. Parameters describe geometry, load, material or other observable inputs that can be bound on fresh scenes. Check the correspondence against actual part types, faces and dependencies, then compile the proposed program on both original designs. Treat new predicate ranges and different mechanisms as hypotheses. Failure descriptions and similarity scores supply retrieval cues.
3. **Test interchangeability.** On each saved start, compare the incumbent for that case with the shared candidate. If there are two distinct existing recipes, also apply each to the other's start where it binds and builds legally. Include the original without edits when checking whether the change causes the effect. Hold scene and controls fixed unless control is the intervention. Check the exported edits, the phase-specific effect, the complete-task outcome and any part or resource limits. Test on fresh starts from both contexts before merging deployment scopes.

For example, the archived Lift L2 repair inserted upper and lower ties and two diagonal braces. A second frame could use different block IDs and tilt rather than descend before failing. If the same four-corner program binds and meets its claimed effect on that frame, collect evidence for the **same recipe**. A tested new span or load range can qualify a scope extension. If the new repair instead uses diagonals alone, keep a **variant** under the same frame-bracing family and compare both on narrow and wide starts. A single shared parameterized recipe is appropriate when it generates the actual interventions and is validated in both contexts. A repair that succeeds by changing the actuator schedule targets a different intervention, even if both cases had the same symptom and passed the same scorer. [Archived Lift repair](outputs/buildarena_repair_changes_20261125/case_changes.jsonl)

| What the evidence shows | Identity decision |
|---|---|
| Only concrete role bindings and declared parameter values differ | Same recipe. Record a new invocation, with a scope-extension candidate if the conditions are new. |
| Distinct programs address the same local physical effect | Keep related variants. Compare them on matched starts and test a proposed common recipe before consolidation. |
| The same symptom is corrected through a different intervention and phase-specific effect | Track a separate skill. Reuse any shared primitive operations. |
| The role mapping or effect is uncertain | Record a possible match and queue a comparison where the candidate recipes disagree. Keep both records available. |

The initializer defines primitive operations, observable facts and test interfaces. The improver proposes role correspondences, parameterizations and applicability predicates. The scheduler can prioritize a paired test when its result would decide whether to extend, merge or separate two candidates. Scope and replacement decisions cite qualifying evidence rather than a global similarity threshold.

## Updating and retiring skills

| New evidence | Registry action |
|---|---|
| Same procedure and scope reproduced | Link the result to the existing revision. Count repeated runs within the same scene as repeated measurements. |
| Stronger version for the same scope | Create a child revision. Compare it head-to-head with the incumbent on shared starts and run retention checks across the old scope. If it qualifies, publish a release that makes the child the default in the verified overlap. |
| New version is better only in a subregion | Keep both variants. Assign separate verified scope cells and use the old revision where its benefit still holds. A shorter brace recipe for narrow spans can coexist with full bracing on wider frames. |
| Similar purpose with different edits | Compare as variants when they target the same local effect. Track separately when their claimed effects or intervention roles differ. |
| Confirmed regression or changed compatibility | Disable that revision's affected scope in the next release. Replay the paired regression and requalify before activation. Restore a prior compatible release if rollback is needed. |

Preserve superseded revisions and their evidence. A run pins its release hash before solving any tasks. Publish a new release only after writing its immutable skill and qualification objects. Under a lock for the library, check the expected previous release hash and atomically replace the head pointer. This allows exact replay and rollback while keeping the runtime index small. Record which adapter, scorer, comparator or task contract changes trigger requalification.

## Learning a sufficient edit and where it works

Treat a passing repair as a set of interventions to test. Learn a pair consisting of the smallest tested edit that preserves the desired outcome and the conditions in which it worked. Use exported geometry to verify which parts and connections the simulator actually received. Use time-aligned observations to check the claimed behavior, such as payload support under load or a lift after actuation. The whole-task evaluator still qualifies the proposed skill on fresh instances. Minimizing an input by testing subsets and learning skill applicability both have established precedents. The proposed contribution is to learn the edit and its applicability jointly from paired, geometry- and phase-verified construction tests. [Delta debugging](https://www.cs.purdue.edu/homes/xyzhang/spring07/Papers/delta-debugging.pdf) · [Learning composable models of parameterized skills](https://dspace.mit.edu/entities/publication/810d8ce5-159c-4955-b4ee-e70f811c41d0)

### BuildArena brace pilot

The archived Lift L2 pass added an upper tie, a lower tie and two crossing diagonals with all 11 previous export poses retained. First rerun the original and full repair with identical scene and controls. Then compare ties alone and diagonals alone. Treat each pair of braces as one candidate edit in the first experiment. If the case reproduces, test new frames with different spans and loads. Compare the candidate subsets on the same starts and keep the original full repair available as a comparator. [Archived repairs](outputs/buildarena_repair_changes_20261125/case_changes.jsonl)

Start with a small set of hypotheses that imply different deployment choices. For example, one hypothesis says diagonals suffice in both tested span ranges. Another says they suffice only on narrow spans and full bracing is needed on wider ones. A third says ties are needed in both ranges. These are predictions to test. A successful narrow diagonal trial leaves the first two explanations viable, so a wide diagonal trial can resolve whether to reuse the smaller recipe across both ranges. Check the full recipe on the same wide start when its performance is still unknown.

Represent an experiment as a parent design and scene, a comparison between legal anchored edits, a fixed control schedule, and an expected observable effect. Store the role bindings, both native export hashes, realized geometry differences and measured outcomes. Use known structural dependencies to exclude subsets that cannot compile. In the seed scheduler, rank remaining comparisons by the smaller of the numbers of distinct deployment decisions that predict success and failure, divided by the number of new physics trials. Focus on comparisons that could change which patch is deployed or where it is eligible. Missing effects or invalid physics leave the question unresolved. Repeat comparisons when simulator variability makes a single outcome ambiguous.

### Skill revisions and transfer

When two recipes for the same situation overlap, compare their shared edit, the old recipe and the new one on matched starts where all can be bound legally. This can yield a smaller common recipe, a better replacement, or different defaults for different conditions. Count the saved parts and the experiments spent discovering the edit. A variant remains eligible only within its qualified scope and is tested for retention before replacing an incumbent.

The BesiegeField Lift L5 case illustrates why each skill must name the behavior it claims. The two-part stop produced a native win at 2.28 seconds while the lift command was scheduled for 4.50 seconds. Use that case to propose an approach-positioning skill. Qualifying an actuated lift needs observed actuation and payload motion during the lift phase. Transfer the procedure for choosing tests across the two benchmarks using native adapters and fresh task instances. [BesiegeField phase audit](LOGS/2026-W48.md#exp-2026w48-009)

### Comparisons that would establish value

Under the same simulator and model budget, compare full-recipe validation, fixed edit ablations and the scheduler that selects whichever test could change the deployment choice. Give all arms the same archive, anchor binder and scorer. Measure complete-task pass on sealed scenes, parts among paired successes, pass count under a part cap, and new trials per qualified improvement. A positive result against full-recipe validation supports the value of reducing the edit and learning its scope. An advantage over fixed edit ablations supports the proposed test selection.

For L4, make the hypothesis generator and trial scheduler editable in the existing proposal graph. Compare the evolved version with a frozen one on the same fresh repair-acquisition challenges. A successor must use its revised procedure when producing another improver. Keep export verification, functional predicates and qualification outside this editable graph. [Self-edit implementation](RSI_SELF_EDIT_IMPLEMENTATION_PLAN.md)

## Warm start and paired experiment size

Seed the candidate library from the direct GPT-6.1 Sol archive. The repair audit contains 73 BuildArena repair records and 47 BesiegeField records for direct Sol. A manifest and file check found 19 BuildArena and eight BesiegeField fail-to-pass transitions with saved before and after programs and both machine exports. Count these as repair transitions. Revisions descended from one start belong together when splitting scenes. Use prior scores and traces to extract hypotheses and reproduce the intended edits. The verified Lift L2 four-brace edit is the first fixture. Keep BesiegeField cases outside source skill discovery if measuring BuildArena-to-BesiegeField transfer. [Repair records](outputs/buildarena_repair_changes_20261125/case_changes.jsonl) · [Repair audit](LOGS/2026-W48.md#exp-2026w48-008)

### Keep three repair attempts for the main comparison

For each fresh eligible failed start, share one initial program and its failure evidence between the two arms. Pin the model settings, scenario, compiler, simulator, scorer, evidence availability and budget. Record all attempted repairs and stop each arm at its first verified pass.

| Slot | Direct Sol | Skill library |
|---|---|---|
| Initial revision | Same starting program and outcome | Same starting program and outcome |
| Repair 1 | Direct Sol | One qualified skill if applicable, otherwise direct Sol |
| Repair 2 | Direct Sol if still failing | Direct Sol if still failing |
| Repair 3 | Direct Sol if still failing | Direct Sol if still failing |

The skill attempt consumes the first slot once submitted. An in-memory applicability or preflight rejection falls back to direct Sol in that slot. Record generated invalid or unbuildable revisions as consumed attempts. Use the same bounded infrastructure replay rule in both arms. Archived intermediate revisions are useful controlled development fixtures. A benchmark continuation inherits the original number of remaining repairs.

Report cumulative pass after one, two and three repairs from the same trajectories and include the trials, model calls and time needed to reach first pass. Use capped three-repair success as the deployment outcome and the first repair as the diagnostic endpoint for the skill intervention. Fix the primary outcome before evaluation. If aiming for efficiency at high baseline success, predeclare an acceptable success margin and a resource endpoint. A feasibility pilot can use one repair per arm to exercise the first slot at lower cost.

### Development and final evaluation counts

| Stage | Starting target | What it tells you |
|---|---:|---|
| Offline warm start | Existing archived designs | Extract candidate edits, build the role binder and check that it produces the expected programs. |
| First physical check | Four variants on one archived Lift start | Replay original, ties only, diagonals only and all braces. This tests one repair family and its attribution. |
| Feasibility screen | Eight fresh paired starts, one repair per arm | Check applicability, binding, physical effects and the direction of the difference. Use these cases for development. |
| First usefulness estimate | Forty additional fresh paired starts with one frozen library release | Compare direct Sol and the library policy at the shared three-repair cap. A full run has at most 240 post-start attempts before early stopping, plus shared initial starts. |
| Optional learning study | Three batches of eight new development starts | Freeze a checkpoint before the batches and after each eight. Qualify revisions before promotion. Compare the initial and final frozen releases on a separate paired query batch. |

For the first usefulness estimate, preselect eligible failures using the starting scene, structure and failure evidence. Include any selector abstention among those pairs. Vary geometry and load across the sample. Run across all supported starts for a later overall benchmark claim and report how often the skill applies. When several starts reuse one scene or design lineage, account for that dependence in uncertainty estimates.

A paired win means the skill arm passes and direct Sol fails. A paired loss reverses those outcomes. The estimated gain is (wins minus losses) divided by paired starts. At 40 independent pairs and 30% discordance, the approximate 95% half-width near zero gain is 17 percentage points. Under the same assumed discordance, rounding up the exact conditional McNemar power calculation gives about 65 pairs for a 20-point true gain, 115 for 15 points and 250 for 10 points at 80% power and a two-sided 5% level. Use pilot discordance at the chosen endpoint to refine planning. These are assumptions about the future paired study. [Matched-pair inference](https://pubmed.ncbi.nlm.nih.gov/33263202/)

Measure the warm-start library before committing to 24 learning episodes. If measuring the value of learning beyond archive reuse, deploy both the frozen warm start and the evolved snapshot on the same fresh query starts. Keep those query results out of discovery and promotion during the study. Count one episode per starter and one update only when a revision qualifies. These counts address skill usefulness and acquisition. The L4 test compares successive improver procedures on separate acquisition challenges.

## Implementation order

1. Extend the proposed `rsi/skills.py` to bind four frame corners and emit the ties, diagonals or combined edit. Use the archived brace case as a fixture. Verify the exact emitted connector operations and the geometry checks offline.
2. Implement the paired comparison record and test scheduler. Replay fixture outcomes so that a narrow success triggers a wide probe when the remaining hypotheses predict different outcomes there. Compare the adaptive schedule with a fixed ablation order before integrating live calls.
3. Connect one qualified skill attempt to the existing BuildArena repair slot. Add tests for scope mismatch, role ambiguity, overlapping variants and fallback. Compare skill selection and direct repair on new geometry under the same budget.
4. Add the release and promotion commands. Test stale releases, replay, scoped replacement and rollback offline. Then port the experiment scheduler to BesiegeField and bind equivalent edits through its native adapter.

The improver proposes candidates, revisions and experiments. The versioned qualification runner scores them against the pinned comparator. The library is the resulting set of deployed capabilities. The proposal graph studied for L4 is a separate versioned artifact. [RSI self-edit implementation](RSI_SELF_EDIT_IMPLEMENTATION_PLAN.md)

## Running the first brace candidate

The first implementation reads a versioned BuildArena Lift L2 candidate. It resolves the north and south lower supports and the two upper mounts from the native attachment operations. It accepts the corresponding single-structure operation list or tree. The paired selector requires an unambiguous unbraced frame, an evaluated failure, a peak above 30 and an elevation change of zero or less. These are the first candidate's exploratory conditions. [Candidate library](code/skills/buildarena_brace_v1.json) · [Role binder and export checks](code/scripts/rsi_skills.py)

Run these commands from the research directory. Plan rebuilds the candidate machines and checks their exports offline. Check verifies saved files and supplies the planning allowance. For Run, open calibrated Besiege in the stopped Level Editor at 100% speed with Lua Scripting and BuildArena Observer enabled and the Lua and editor panels hidden. Run performs the game and model actions in the foreground. [Runner](code/scripts/run_rsi_skills.py) · [Local game setup](ADAPTIVE_BUILDARENA.md#observer-and-screenshots)

~~~powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$driver = '.\code\scripts\run_rsi_skills.py'
$runs = '.\outputs\buildarena_observer\rsi'

# Plan creates four variants of the archived Lift L2 revision 1.
& $py -B -X utf8 $driver plan --mode ablation
$abl = (Get-Content -LiteralPath (Join-Path $runs 'latest_ablation.json') -Raw | ConvertFrom-Json).run
& $py -B -X utf8 $driver check --run-dir $abl
& $py -B -X utf8 $driver run --run-dir $abl --game-ready
& $py -B -X utf8 $driver report --run-dir $abl

# Paired trial reuses the archived failure and its captured evidence.
& $py -B -X utf8 $driver plan --mode paired --variant full
$pair = (Get-Content -LiteralPath (Join-Path $runs 'latest_paired.json') -Raw | ConvertFrom-Json).run
& $py -B -X utf8 $driver check --run-dir $pair
& $py -B -X utf8 $driver run --run-dir $pair --game-ready
& $py -B -X utf8 $driver report --run-dir $pair
~~~

The four ablations run physics only. The paired run uses the direct OpenAI Sol key from the existing configuration. The default starts after archived repair 1, leaving two attempts per arm under the original three-repair cap. The skill consumes one of those attempts. The full paired allowance for the prepared case is up to three Sol requests and approximately USD 2.52 at the recorded rates. Each arm stops on its first official pass. The root `summary.json` records official scores and part counts per revision and cumulative pass by repair.

For a fresh paired case, supply `--source-manifest <path-to-design-manifest.json> --source-revision 0` when planning. Use a saved direct Sol Lift L2 design with a native-scored initial failure and complete evidence. It inherits the three available repairs. The selector logs abstention and uses the standard direct repair path when the candidate's conditions are absent. Use `--variant ties` or `--variant diagonals` to plan a new controlled comparison for another verified ablation variant. Results on the archived starter exercise the implementation and replay. Measure transfer and promotion on fresh matched starts.
