# Implementing self-edits to the RSI proposal policy

Technical design · 27 November 2026

**Implement the skill proposer as a versioned JSON program.** Python supplies a fixed interpreter and typed operations. The active program decides which evidence to select and which operations to run before it asks Sol for a candidate. When the target is a skill, Sol returns a skill definition. When the target is the active program, Sol returns edits to the graph that produced the request. The same `propose` entry point handles both cases. This applies the self-application pattern in STOP and Hyperagents to the construction workflow. [Study design](RSI_EXPERIMENT_PLAN_DRAFT.md) · [STOP](https://arxiv.org/abs/2310.02304) · [Hyperagents](https://arxiv.org/abs/2603.19461)

## What the existing runner supplies

Start with the archived direct-Sol BuildArena construction-tree runs. I checked the L3 pilot archive and found seven adjacent Lift pairs and three Support pairs with both native trees and official scores. For example, Lift design 02 passed after its engine tree grew from seven to eleven nodes. That pair can suggest which changes to isolate. It carries the outcome of the full revision. [L3 pilot](LOGS/2026-W48.md#exp-2026w48-001) · [Example manifest](outputs/buildarena_observer/gpt_matrix/sol_level3_tree_20261123_141219_5275/settings/lift_hard_sol_20261123_141219_b264/design_02/manifest.json)

| Existing interface | Use in the implementation |
|---|---|
| `manifest["revisions"]`, `construction_tree.json`, `analysis.json` | Read adjacent revisions from a single run. Link both artifact hashes and record `analysis["pass"]`. |
| `phase_evidence.buildarena_trace(revision, program)` and `describe(...)` | Add observed phase summaries when the underlying trace is available. Derive these directly from saved telemetry for direct-repair archives. |
| `buildarena_tree.parse_response(json.dumps(tree), category, level)` | Convert a candidate native tree to the existing design format and validate the task's tree contract. |
| `buildarena_adaptive.build_revision`, `AdaptiveGame.evaluate(revision)`, `score_revision` | Build, run and score each new trial in its own RSI run directory using the native evaluation path. Pass the configured task, tracking seed and machine project through the existing run context. |
| `besiegefield_tasks.compile_candidate`, `Game.evaluate` and `analysis["success"]` | Add a BesiegeField adapter after the BuildArena slice. Its native `order_id`, `parent` and `bp_id` differ from BuildArena's node and face conventions. |

[BuildArena tree compiler](code/scripts/buildarena_tree.py) · [BuildArena repair runner](code/scripts/buildarena_adaptive.py) · [Phase extraction](code/scripts/phase_evidence.py) · [BesiegeField task compiler](code/scripts/besiegefield_tasks.py) · [BesiegeField suite](code/scripts/besiegefield_suite.py)

## Inputs and outputs of the shared proposer

`propose(target, cases)` accepts one of two typed targets. A skill target carries the existing skill or an empty slot, the permitted native edit operations and the intended effect. A policy target carries the active graph, its content hash, a fixed summary of its development results and the signatures of available interpreter operations. The target type determines the output schema supplied in the request.

| Type | Required fields and behavior |
|---|---|
| `CaseRow` | `id`, `kind`, `topic`, `stratum`, `effect`, `verdict`, `before_ref`, `after_ref`, `summary`. The adapter assigns scene strata, derives the signed effect from paired results and records which declared expectation it tested. Group cases by kind and topic so scores from physical trials and acquisition trials stay comparable within a group. |
| `SkillDraft` | Skill identifier, optional base skill hash, scope predicate, ordered legal edit options and an effect metric. The runner compiles the draft before it can be tried in a scene. |
| `PolicyPatch` | Required parent hash and a list of `put_node` edits. Each edit supplies a node ID and a complete replacement node. A new ID inserts a node. A replacement can change which inputs the node consumes. |

For a skill target, build cases from before and after construction exports and official outcomes. Tag a pair with several simultaneous edits as a bundle. Use it to propose single-edit trials and keep the bundle attribution in the trace. A skill can claim an individual effect once both replay sides differ by that edit and the exported change is verified. In v1, calculate effect as the difference between the two binary full-task outcomes. Mark a positive verified effect as support. Mark a regression or a realized edit that misses its predeclared pass expectation as a counterexample. A verified edit can therefore falsify its expectation when both sides fail. Unscored trials and failures without a tested expectation contribute no counterexample.

For the first policy target, use the seed improver's own completed skill-acquisition attempts. Keep the selected case IDs, rejected drafts, passed and failed development trials and the scene stratum of each result. For example, an accepted candidate that passes on a roomy scene and fails on a tight one yields contrasting cases about the scope of the same proposal. Place aggregate counts by topic, stratum and verdict in the policy target's development summary. This makes evidence gaps visible even when the seed graph selects only successful cases for detail. Run the self-edit step at the end of each configured development acquisition batch. Later rounds can include paired results from trying two improver versions on the same acquisition challenge. Keep sealed qualification queries outside this summary.

## Execute a graph with typed operations

Store this as the seed policy. A reference beginning with `$` refers to an interpreter input. Other references name nodes. The interpreter walks backward from the output, resolves references and runs each reachable node once. The initial node registry needs the operations in the following table. Register the same set before starting each lineage.

~~~json
{
  "schema": 1,
  "outputs": {"propose": "draft"},
  "nodes": {
    "groups": {
      "op": "group_cases",
      "args": {"cases": {"ref": "$cases"}}
    },
    "positive": {
      "op": "top_positive",
      "args": {"groups": {"ref": "groups"}, "limit": 2}
    },
    "packet": {
      "op": "make_packet",
      "args": {"target": {"ref": "$target"}, "cases": {"ref": "positive"}}
    },
    "draft": {
      "op": "call_sol",
      "args": {"packet": {"ref": "packet"}}
    }
  }
}
~~~

| Operation | Signature and behavior |
|---|---|
| `group_cases` | `CaseRows → Groups`. Group by `(kind, topic)` and sort rows by stable ID. |
| `top_positive` | `(Groups, int) → CaseRows`. Take support rows, ranked by effect descending then ID ascending. Apply the row limit to the result. |
| `balanced_positive` | `(Groups, int) → CaseRows`. Rank as in `top_positive`. Emit the best row per stratum in rank order before any repeated stratum, subject to the row limit. |
| `with_counterexamples` | `(Groups, CaseRows, int) → CaseRows`. Start with the top positive. Insert its first counterexample from the same group and a different stratum, ranked by effect ascending then ID ascending. Fill remaining slots from the original list in order, deduplicating IDs. Return the original shortlist if there is no eligible contrast. |
| `make_packet` | `(Target, CaseRows) → Packet`. Render the serialized target, selected case rows, allowed operation signatures and expected output schema. Keep actor identity in the execution trace so the same target and cases always produce the same packet. |
| `call_sol` | `Packet → SkillDraft or PolicyPatch`. Invoke the pinned direct Sol client once. Parse the required JSON output and check that its kind matches the target. Accept an explicit abstention as an empty result. Enforce limits from the run manifest before invoking the client. |

Compile candidate graphs by checking operation names and exact arguments, reference types, missing nodes, cycles, node count and the `propose` output type. A v1 graph gets at most one reachable model call. The graph may compute within the declared row cap and can compose or rewire typed operations. The interpreter owns the call limits and passes them to the existing API request path. Version the interpreter and its registry alongside the graph.

## What an actual self-edit looks like

Suppose Sol receives the seed policy as its target and submits this patch. The digest in the example stands for the runtime SHA-256 of the seed policy.

~~~json
{
  "kind": "policy_patch",
  "base_sha256": "<seed policy digest>",
  "edits": [
    {
      "op": "put_node",
      "id": "contrasts",
      "value": {
        "op": "with_counterexamples",
        "args": {
          "groups": {"ref": "groups"},
          "preferred": {"ref": "positive"},
          "limit": 2
        }
      }
    },
    {
      "op": "put_node",
      "id": "packet",
      "value": {
        "op": "make_packet",
        "args": {"target": {"ref": "$target"}, "cases": {"ref": "contrasts"}}
      }
    }
  ]
}
~~~

Apply the edits to a copy of the graph, type-check the result and compute its digest. With two positive records `p01` and `p02` and a counterexample `n01` for the same topic in a different stratum, the seed sends `[p01, p02]`. The proposed successor sends `[p01, n01]` under the same row cap. Expect the new node and selected case IDs in the execution trace. The policy changed the actual evidence-selection algorithm and can use it when asked to revise itself again. This example is a fixture for testing the interpreter. In a research run the active policy's recorded Sol call must produce the patch. One possible second revision replaces the `positive` node's operation with `balanced_positive` after the new evidence shows that fallback examples concentrate in a single stratum. The second fixture should exercise that fallback with cases from at least two strata.

### First executable skill

Implement a single native edit family to start. A skill draft can declare this scoped edit.

~~~json
{
  "kind": "skill",
  "skill_id": "mount_face_clearance",
  "base_skill_sha256": null,
  "scope": {
    "component": "nodes",
    "block": "Small Wooden Block",
    "from_faces": ["north"]
  },
  "alternatives": [
    {"op": "set_leaf_face", "face": "east"},
    {"op": "set_leaf_face", "face": "west"}
  ],
  "expected": {"metric": "official_pass", "value": true}
}
~~~

Bind the scope to exactly one matching leaf in the current tree. In Lift L3, look in the named `engine` or `chassis` list. In Support, look in `nodes`. Match the host tree's material and original face. Verify that no other node, connector, cross-component join or control binding refers to the leaf. For each allowed face, copy the tree and change only that leaf's `face`. Since IDs and parent order stay fixed, the same program can apply to different designs with the same local conditions. The example supplies an executable proposal whose physical value still requires evaluation.

Pass the edited tree through the native parser and local builder. Verify the intended exported pose change and the scope of that change. Select the first locally valid, realized candidate within the stated compile allowance. Use the native simulator to test the candidate. If bindings, compilation or exported correspondence are unavailable, record an abstention. The normal direct repair path can then run under the common per-task budget. Current `construction_tree_v1` support makes this edit implementable without inventing a new machine representation. [BuildArena tree compiler](code/scripts/buildarena_tree.py)

## Run one self-edit round

V1 allows one nominated proposal per round. Apply the same graph to both skill and policy targets. The qualification function receives the candidate already chosen by the policy. It evaluates a candidate against its parent using the same task contract and records a decision.

~~~python
def self_edit_once(store, cases, qualification, budgets):
    parent_hash, actor = store.load_head()
    target = PolicyTarget(
        base_sha256=parent_hash, graph=actor, development_summary=summarize(cases)
    )
    patch, trace = evaluate(
        actor, "propose", target=target, cases=cases, budget=budgets.proposal
    )
    if patch is None:
        return store.record_abstention(parent_hash, trace)

    child = apply_patch(actor, patch, expected_parent=parent_hash)
    verdict = qualification.compare(parent=actor, child=child, cap=budgets.test)
    return store.record_and_promote(
        expected_head=parent_hash, child=child, trace=trace, verdict=verdict
    )
~~~

`apply_patch` validates the declared base hash and proposed graph, then checks that a reachable operation or edge changed. Save the candidate and trace with an explicit rejection reason if compilation fails. `record_and_promote` writes immutable policy objects and evaluation receipts, then updates the head under a per-run lock using an atomic replacement in the same directory. If the current head differs from the parent, record the attempt and retain the current head. Pin the scorer, allowed inputs and budget configuration in the run manifest.

Qualify the child using paired acquisition challenges. Each challenge starts parent and child with the same builder and skill checkpoint, the same development cases and the same cap. Run each graph with a **skill target** to produce its next skill. Deploy its nominated skill on the challenge's sealed query starters with deterministic skill application. Score the finished machines with the native path. A version that abstains uses the original checkpoint. Keep self-editing disabled inside this test so a comparison has a bounded depth.

A plumbing pilot can use two challenges with one development edit trial and two query starters per challenge. That allows up to four skill proposal calls and twelve candidate physics trials for one parent–child qualification, plus the one call that proposes the patch. Reuse development starter scores only when the pinned test conditions match. Allow for any starter evaluations and calibration separately. Use one held-out novelty case and one retention case per challenge. Require at least one additional novel pass and zero parent-pass to child-fail regressions for this pilot. A failed or unresolved simulator test defers the decision. The earlier study design covers the larger evaluation and uncertainty estimates. [Experiment design](RSI_EXPERIMENT_PLAN_DRAFT.md#experiment-sequence)

## Files and implementation order

| File to add | Initial implementation |
|---|---|
| `code/scripts/rsi/adapters.py` | Extract archive cases and run native BuildArena trials. Read only validated revision artifacts and report missing files, unmeasured comparisons and bundled edits. Add the BesiegeField adapter after the BuildArena slice. |
| `code/scripts/rsi/policy.py` | Implement the operation registry, graph validator, interpreter and patch application. Inject the planner callable so replay works offline. |
| `code/scripts/rsi/skills.py` | Validate the skill schema, bind it to a current tree and emit one native tree edit or an abstention. |
| `code/scripts/rsi/runner.py` | Hold the trial budget, run the fixed qualification protocol and manage immutable receipts and the accepted head. Reuse `experiment_api.chat_request` and `bounded_openrouter.post_json` for the pinned direct provider. Carry over the started/response recording pattern from the adaptive runner. |
| `code/scripts/run_rsi.py` | Provide a `plan` command that reports schema checks and resource caps, an offline `replay` command, and an explicitly launched `run` command. |

1. **Prove a self-edit offline.** Replay the seed and example patch with fixture cases and a fake planner. Verify the changed packet reaches the planner on both target types. Check that broken references, cycles, stale parents and unreachable-only edits are rejected. Verify that a denied qualification preserves the prior head.
2. **Run one native skill edit.** Compile the unreferenced-leaf edit through the BuildArena path. Use an archived before-and-after pair for the ingest test and an isolated deterministic fixture for the edit test. Verify node identity and exported poses before adding live simulation.
3. **Prove two real transitions.** Let the active policy produce a qualified patch. Reload the accepted version and require it to propose another patch to its own graph. Record `actor_sha256`, `target_sha256`, `candidate_sha256`, executed nodes, selected case IDs, actual request hash, scores and resource totals for every round.
4. **Ablate the first edit during the second proposal.** Compare the second round's request with the new node bypassed. Use identical case rows and identical serialized successor graph as the **target** in both arms. Compare selected cases and request bytes. Reuse a model reply only for an identical request. Separately compare the versions' acquisition performance on fresh paired challenges for the effectiveness claim.

Run artifacts belong in `outputs/rsi/<lineage>/` with a run manifest, immutable policy objects, and one receipt per round. Each round links its evidence, request, candidate diff and qualification outcomes. Keep interrupted work visible and reuse a saved response only after checking request identity. A request with unresolved billing or response status follows the existing runner's unresolved-attempt rule. [Direct request recording](code/scripts/buildarena_adaptive.py)

The first engineering milestone is one offline replay that produces two distinguishable requests from two graph versions, followed by one isolated native BuildArena edit. The first research milestone is a model-generated two-transition lineage with an exercised proposal change and better acquisition under the matched cap.

## Implemented automatic update loop

The [loop runner](code/scripts/run_rsi_loop.py) generates fresh Lift L2 designs with direct Sol and runs the native physics scorer. It starts from the shared library at `outputs/buildarena_observer/rsi/learning/library.json`, which contains the candidate extracted from the archived Sol repair. Each design has three repair slots. The runner uses at most one slot for an applicable skill trial and gives the other attempts to Sol. The design stops on the first scored pass or when it exhausts its slots.

When a Sol repair turns a scored failure into a pass, the runner checks whether the change falls within the supported extractor. The first extractor learns additions of native Brace operations. It records attachment paths relative to the root, checks both exported builds, and saves the proposed program with its provenance. An applicable pending candidate gets a trial on a later design failure. After two distinct lineages pass using the candidate, it becomes active. A failed trial keeps the record and removes it from selection. Subsequent runs use the updated library automatically.

The saved `summary.json` records each design's starting library release, skill trials, official pass, physics trials and Sol calls. Native build checks and the scorer establish whether a skill worked on the designs it was applied to. The pilot measures the learning loop's observed performance over time. Changes in the generated designs can also affect the observed pass rate.

The offline end-to-end test exercises discovery, qualification, reuse and resume using simulated inference and physics. The live loop updates the skill library. The L4 policy transitions are exercised separately in an offline fixture where the first successor executes its edited graph to generate the next edit. [Loop test](code/tests/test_rsi_loop.py) · [Policy runtime](code/scripts/rsi_improver.py)

### Launch and resume

Run from the research directory in PowerShell with calibrated Besiege stopped in the Level Editor, Observer active, and the existing OpenAI key available.

~~~powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$loop = '.\code\scripts\run_rsi_loop.py'
& $py -B -X utf8 $loop --episodes 8 --game-ready
~~~

Use `--plan-only` in place of `--game-ready` to prepare a run and print its API estimate offline. A prepared or interrupted run can be opened again with its printed loop directory. An unresolved request or incomplete physics capture is surfaced with its saved state so it cannot silently incur a duplicate submission.

~~~powershell
& $py -B -X utf8 $loop --run-dir '<printed loop directory>' --game-ready
~~~
