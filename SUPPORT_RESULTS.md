# Five-design Support Level 3 pilot: results and refinement

All three five-design conditions are now evaluated: GPT-6.1 Sol original workflow, GPT-6.1 Sol one shot, and GPT-5 one shot through OpenRouter; original Support simulator/scorer; standalone Besiege 1.90-25333 with Lua 1.1.9. No RSI was added.

## Results comparison

| Model / workflow | n | Mean parts | Success (%) | Mean max load | Input (k) | Output (k) | LLM requests | Team reply turns | Batch time / n (min) | Cost / design (USD) |
|---|---|---|---|---|---|---|---|---|---|---|
| GPT-5 (paper) | 64 | 115.60 | 10.90 | 24.90 | 7,348.70 | 209.90 | 242.00 | NR | NR | NR |
| GPT-4o (paper) | 64 | 29.90 | 0.00 | 0.00 | 1,671.80 | 22.50 | 192.50 | NR | NR | NR |
| GPT-6.1 Sol (original workflow) | 5 | 92.40 | 0.00 | 0.00 | 8,809.16 | 46.36 | 294.00 | 292.00 | 46.33 | 1.66 |
| GPT-6.1 Sol (one shot) | 5 | 100.60 | 60.00 | 147.72 | 9.26 | 9.39 | 1.00 | 0.00 | 2.27 | 0.10 |
| GPT-5 (one shot) | 5 | 103.60 | 0.00 | 0.00 | 9.26 | 12.01 | 1.00 | 0.00 | 2.70 | 0.12 |

GPT-6.1 Sol one-shot exact mean maximum load is (0 + 0 + 294.03 + 230.25 + 214.30) / 5 = **147.716**; the displayed one-decimal value follows Table 2's format. Failures remain in the denominator. These pilot results favor the Sol one-shot condition within this local batch; n=5, game-version differences and output/execution-adapter differences prevent attributing the gain solely to prompting or establishing a published-model ranking.

GPT-6.1 Sol one-shot per-design results:

| Design | Machine | Parts | Hold time above height 4 | Pass | Official maximum load |
|---|---|---:|---:|---|---:|
| 1 | os4bdf8f36 | 70 | 1.40 s | False | 0.00 |
| 2 | osc8c255b1 | 142 | 1.36 s | False | 0.00 |
| 3 | os2a8e2fe7 | 74 | 3.12 s | True | 294.03 |
| 4 | os1f7c436b | 86 | 2.48 s | True | 230.25 |
| 5 | os7e4522a4 | 131 | 2.28 s | True | 214.30 |

Source: the five recorded analysis results and raw-trajectory paths in `outputs/buildarena/oneshot_support_hard_20261104_1737004eea/support_evaluation/evaluation.json`; completed console log `physics_Run_20261104_192813.log`. The full published-format comparison is in both runs' `support_evaluation/comparison_table.md` and `.csv`. Only Lv.3 was tested locally; other local levels stay blank. Scoring required cumulative ballast height >=4 for at least 2 seconds, with the original initial-height guard. A pass does not imply the bridge remains intact for the full test.

## Original workflow details

| Design | Final machine | Parts | Cumulative ballast height >=4 | Required | Pass | Official load |
|---|---|---|---|---|---|---|
| 1 | 984alzhc | 147 | 0.36 s | 2 s | False | 0 |
| 2 | p6cfu1pr | 149 | 0.36 s | 2 s | False | 0 |
| 3 | 9t5rpkhj_rfd | 9 | 0.28 s | 2 s | False | 0 |
| 4 | cr4prz3j | 149 | 0.36 s | 2 s | False | 0 |
| 5 | jwqv927o_rfd | 8 | 0.28 s | 2 s | False | 0 |

For the original workflow: mean parts 92.4; success 0/5 = 0%; mean official maximum-load indicator 0.0. The load initially falls, so time above the threshold is not necessarily time in stable contact with the bridge. Initial falling motion can contribute to this hold metric. A maximum commanded mass of 1500 in Lua logs only says the ramp continued; it does not mean 1500 was supported. Upstream zeroes the reported load indicator when pass=False.

The five-sample pilot cannot establish a reliable ranking against published n=64 scores; game/model/provider differences also remain. Zero official load is the scoring convention for failure, not a measurement that every wooden part has zero mechanical strength.

## What failed before physics

Designs 1, 2 and 4 have 147, 149 and 149 parts. Their saved operation histories contain start plus 146/148/148 attach_block_to operations, with no connect_blocks operations. Their build task turn counts are 301 including the initial message, matching the 300-agent-turn ceiling in spatial/agent.py. The first plan specified a truss bridge with diagonal braces; the exported candidate did not reach those brace operations. Construction-stage completion therefore did not certify implementation of the entire blueprint. These facts support incomplete construction as a failure mechanism; telemetry alone does not isolate joint breakage versus deck geometry or contact effects.

Designs 3 and 5 suffered task drift. Their build inputs contain requests for reviewer decisions instead of usable final blueprints. In build_9t5rpkhj.md, guidance initially recognizes that no design was supplied, then asks for a stable four-wheel powered cart. The saved results are 9- and 8-part chassis/wheel structures, inappropriate for a 20-unit bridge task. This demonstrates a failed blueprint handoff and loss of the original goal, without proving which model/context/provider behavior originally caused the bad draft summary.

## Causal audit: context handoff and early termination

Further inspection of actual HTTP payloads establishes specific implementation failures behind the carts. These are stronger evidence than attributing the results to model spatial reasoning alone.

Design 3's reviewer did not approve the bridge. Its response says: “I cannot approve the complete bridge for release or issue `TERMINATE` yet.” The configured TextMentionTermination condition uses a substring search, so the negated mention still ends the review. Design 5's reviewer does approve its feasible bridge blueprint and ends with TERMINATE. Their early draft endings therefore have different approval semantics.

After each review team ends, spatial/agent.py calls drafter.on_messages directly with only “Please format the final version of the blueprint according to the final decision of the reviewer.” AutoGen's team container buffers other agents' messages and delivers them when that agent next gets a team turn. The final reviewer message is not yet in the drafter's own model context when the team stops; a direct call bypasses that pending container buffer. Actual final-summary API requests for designs 3 and 5 each contain exactly four messages: system prompt, original substructure plan, drafter's first blueprint, and summary request. Neither contains ANY reviewer message. This is demonstrated by saved HTTP inputs, not an inference from output wording.

The drafter then asks for the missing reviewer decision rather than returning a final bridge blueprint. scheduler/runner.py wraps this text in blueprint tags without schema or semantic validation. The build call receives only this text; the original Support goal and plan_content stored separately in the DB are not supplied to the fresh Builder/Guidance agents. They first wait for a blueprint and then substitute a cart task. Both builders end with TERMINATE after completing the small cart. Thus the small designs stopped voluntarily on a substituted goal, not because the 300-turn cap forced their size. Refinement later approves wheel orientation only.

AutoGen context retention within a team is normally cumulative: BuildArena uses UnboundedChatCompletionContext, tool messages are retained, and API requests include accumulated history. However, this does not provide a canonical global specification, a verified progress model, or an attention guarantee. The final-review handoff defect is about which messages were delivered, not running out of context-window capacity. As one indication of accumulation, Design 1's first and last build calls used 10,080 and 60,790 prompt tokens respectively.

The large bridges do have global designs in their plan/draft artifacts: a 25-unit span with terrain bearing, a roadway, paired trusses and braces. Those features were not fully executed. Design 1's 236-part plan requires at least 236 single-part construction actions. With alternating Builder/Guidance turns and a 300-turn cap, at most about 150 Builder turns are available, fewer actual additions after inspection/introduction. A 125-part deck alone consumes about 250 agent turns. This explains why execution stops during posts, before upper chords and diagonal bracing. The last recorded guidance message still requests the next block, rather than declaring a completed bridge. Worker completion only records that the stage returned without an exception.

These behaviors are in unchanged upstream source patterns interacting with this installed AutoGen version. They are not caused by the passive OpenRouter recorder or local physics-report wrapper. Historical dependency differences mean this audit does not establish that the paper's environment had identical behavior.

The one-shot comparator has now been measured, as shown above. It outperformed this original-workflow batch on observed success/load, but also changed the output representation, face-label adapter and execution budget. A further control should repair the original baseline's context/completion defects while keeping the same model, task rules, available components and geometry checks. Report physical pass/load, construction validity, cost and wall time over the same attempt denominator. Repairs to plumbing and larger turn budgets should be reported separately from any RSI mechanism. The current difference does not establish the value of recursive improvement.

Evidence: support_evaluation/handoff_audit.json in the original run records request IDs, message counts and role lists. Source points: spatial/agent.py lines 237–241 (direct summary), scheduler/runner.py lines 43–61 (unvalidated handoff), spatial/agent.py lines 285–306 (turn cap/export), and scheduler/worker.py line 71 (task-completed marker). No baseline runtime code was changed during this causal audit.

## Built-in refinement details

The branch is in scheduler/runner.py run_build. When a successful build response has machine.has_spinful=True, it schedules a refine task. spatial/build.py defines that flag as any block with a spin attribute that evaluates true. Four Powered Wheels triggered it for designs 3 and 5. This trigger does not use Support physics feedback.

run_refine calls agents.build(task, refine=True). It reloads the existing machine, uses the same Guidance and Builder roles, and starts with Guidance. The instruction asks them to review rotation of rotatable blocks. Builder normally gets flip_spin, twist_block, shift_block and inspection tools; regular attach/connect tools are absent. The stage ends on TERMINATE or its turn ceiling and exports a _rfd successor. The database labels it approved/unverified, which is not a physics-pass certification.

The actual refined machines are unchanged:

| Design | Trigger | Refine operations observed | Construction history comparison |
|---|---|---|---|
| 3 | Four Powered Wheels | Inspect one wheel; get summary; accept existing orientation | Original and _rfd operation histories exactly equal, 11 entries each |
| 5 | Four Powered Wheels | Inspect four wheels; get summary; accept existing orientation | Original and _rfd operation histories exactly equal, 10 entries each |

The final messages explicitly accept wheel orientation only and acknowledge missing controls/blueprint information. The label “refined” records execution of the stage; it does not imply improvement. No physical test was supplied to these refinement conversations, and no capability/skill was learned across designs. It is a fixed pre-simulation review mechanism, not recursive self-improvement.

## Files and data quality

The run directory is outputs/buildarena/original_support_hard_sol_20261103_163702_b92bd0. Its support_evaluation directory contains the comparison table, per-design CSV, evaluation manifest and console logs. Raw trajectories and analysis.json are at paths in evaluation.json.

Design 1 scoring was recovered after a strict local validator rejected a partial four-column clipboard line. Design 5 had a five-column row with an empty trailing field; feeding that raw fragment to upstream can silently return default metrics. The wrapper now validates complete rows/coverage, preserves raw CSV, and supplies a separate derived complete-row input to unchanged upstream scoring when necessary. The derived path and raw checksum are in telemetry metadata. Design 5 recovery used 413 positions and 412 mass records over 0.32–16.76 seconds; no repeat simulation or API calls were made. Regression tests verify that filtering incomplete fragments preserves the raw file and correctly scores both a synthetic pass and a synthetic failure.

<!-- generation-resource-comparison:start -->
## Performance and generation resources: Support Lv.3

All values below are per-design means unless labeled batch totals. Local n=5 per condition; published n=64. Input/output are cumulative across requests, matching Table 5's definition.

| Model / workflow | n | Mean parts | Success (%) | Mean max load | Input (k) | Output (k) | LLM requests | Team reply turns | Batch time / n (min) | Cost / design (USD) |
|---|---|---|---|---|---|---|---|---|---|---|
| GPT-5 (paper) | 64 | 115.60 | 10.90 | 24.90 | 7,348.70 | 209.90 | 242.00 | NR | NR | NR |
| GPT-4o (paper) | 64 | 29.90 | 0.00 | 0.00 | 1,671.80 | 22.50 | 192.50 | NR | NR | NR |
| Claude-4 (paper) | 64 | 31.50 | 0.00 | 0.00 | 1,134.40 | 40.30 | 135.10 | NR | NR | NR |
| Grok-4 (paper) | 64 | 33.30 | 0.00 | 0.00 | 1,152.00 | 14.70 | 91.10 | NR | NR | NR |
| Gemini-2.0 (paper) | 64 | 41.00 | 0.00 | 0.00 | 2,308.00 | 22.20 | 186.50 | NR | NR | NR |
| DeepSeek-3.1 (paper) | 64 | 17.80 | 0.00 | 0.00 | 424.80 | 18.40 | 64.80 | NR | NR | NR |
| Qwen-3 (paper) | 64 | 22.20 | 0.00 | 0.00 | 1,263.50 | 23.30 | 104.00 | NR | NR | NR |
| Kimi-K2 (paper) | 64 | 16.50 | 0.00 | 0.00 | 861.10 | 7.30 | 64.20 | NR | NR | NR |
| Seed-1.6 (paper) | 64 | 68.80 | 3.10 | 7.10 | 5,423.00 | 165.40 | 293.20 | NR | NR | NR |
| GPT-6.1 Sol (original workflow) | 5 | 92.40 | 0.00 | 0.00 | 8,809.16 | 46.36 | 294.00 | 292.00 | 46.33 | 1.66 |
| GPT-6.1 Sol (one shot) | 5 | 100.60 | 60.00 | 147.72 | 9.26 | 9.39 | 1.00 | 0.00 | 2.27 | 0.10 |
| GPT-5 (one shot) | 5 | 103.60 | 0.00 | 0.00 | 9.26 | 12.01 | 1.00 | 0.00 | 2.70 | 0.12 |

Performance source: [BuildArena v7, Table 2](https://arxiv.org/html/2510.16559v7); resource source: [Appendix D Table 5](https://arxiv.org/html/2510.16559v7#A4). NR = not reported in that table; it contains no elapsed-time column, conversation-turn column or dollar-cost column. This revision includes GPT-5; the older bundled v3 PDF has only eight resource rows in its Table 3. Full Lv.1/2/3 resource figures are in generation_comparison.csv; untested local levels remain blank.

Local physics columns are recomputed from saved evaluation records, retaining all five attempts in the denominator. Valid failures contribute zero official load. Incomplete telemetry leaves success/load blank. These are the original benchmark criteria; a pass does not certify an intact bridge or sustained support for the full simulation.

A **team reply turn** means one agent reply inside drafter/reviewer, builder/guidance or refinement round-robin conversation, not a pair of replies and not a tool execution. Original counts exclude one direct planner reply and one direct final-draft-summary reply per design. All API/model reply counts include both. One shot has zero multi-agent conversation turns and one model reply per design. Paper LLM requests are not assumed to equal conversation turns.

Output counts include provider-reported reasoning tokens as a subset, not an additional sum. Visible output below is completion minus reasoning; input includes repeated history and cache hits. Cache hits affect cost, not the cumulative token count. Paper/provider token accounting may differ. Reported cost uses historical response usage, not a current price estimate.

| Workflow | Design | Input tokens | Output tokens | Reasoning subset | Visible output | API calls | Team turns | USD |
|---|---|---|---|---|---|---|---|---|
| GPT-6.1 Sol (original workflow) | 1 | 12361021 | 50603 | 2299 | 48304 | 352 | 350 | 2.15 |
| GPT-6.1 Sol (original workflow) | 2 | 14444429 | 60442 | 2049 | 58393 | 352 | 350 | 2.51 |
| GPT-6.1 Sol (original workflow) | 3 | 257353 | 24223 | 3599 | 20624 | 53 | 51 | 0.37 |
| GPT-6.1 Sol (original workflow) | 4 | 14241152 | 64138 | 2763 | 61375 | 352 | 350 | 2.52 |
| GPT-6.1 Sol (original workflow) | 5 | 2741858 | 32381 | 5177 | 27204 | 361 | 359 | 0.74 |
| GPT-6.1 Sol (one shot) | 1 | 9259 | 6777 | 1552 | 5225 | 1 | 0 | 0.09 |
| GPT-6.1 Sol (one shot) | 2 | 9259 | 8010 | 1860 | 6150 | 1 | 0 | 0.08 |
| GPT-6.1 Sol (one shot) | 3 | 9259 | 8807 | 2987 | 5820 | 1 | 0 | 0.09 |
| GPT-6.1 Sol (one shot) | 4 | 9259 | 9125 | 2588 | 6537 | 1 | 0 | 0.09 |
| GPT-6.1 Sol (one shot) | 5 | 9259 | 14224 | 4137 | 10087 | 1 | 0 | 0.14 |
| GPT-5 (one shot) | 1 | 9259 | 10693 | 6464 | 4229 | 1 | 0 | 0.12 |
| GPT-5 (one shot) | 2 | 9259 | 14382 | 8384 | 5998 | 1 | 0 | 0.15 |
| GPT-5 (one shot) | 3 | 9259 | 14510 | 8832 | 5678 | 1 | 0 | 0.15 |
| GPT-5 (one shot) | 4 | 9259 | 8615 | 5888 | 2727 | 1 | 0 | 0.09 |
| GPT-5 (one shot) | 5 | 9259 | 11845 | 9024 | 2821 | 1 | 0 | 0.12 |

### Generation elapsed time

| Workflow | Batch generation (min) | Batch time / 5 (min) | Start UTC | Finish UTC |
|---|---|---|---|---|
| GPT-6.1 Sol (original workflow) | 231.65 | 46.33 | 2026-11-03T08:37:02.127053+00:00 | 2026-11-03T12:28:41.111000+00:00 |
| GPT-6.1 Sol (one shot) | 11.35 | 2.27 | 2026-11-04T09:37:00.888117+00:00 | 2026-11-04T09:48:21.929394+00:00 |
| GPT-5 (one shot) | 13.52 | 2.70 | 2026-11-04T11:56:53.114026+00:00 | 2026-11-04T12:10:24.435591+00:00 |

Elapsed times are **timestamp-derived estimates**, not originally recorded stopwatch measurements. Batch time / n is amortized elapsed time, not a mean of individual design lifetimes (the scheduler interleaves stages). Original: initial manifest creation to its final generation write. One shot: combined prompt write to final manifest write. Timing evidence is frozen in generation_timing.json. These figures include scheduling, local export and retries, exclude physics, and cannot be interpreted as pure inference speed. The original spatial/agent.py also sleeps five seconds per streamed event.

GPT-6.1 Sol (one shot) explicitly measured HTTP time: 11.28 minutes total; 135.36 seconds per design.

GPT-5 (one shot) explicitly measured HTTP time: 13.45 minutes total; 161.45 seconds per design.

No equivalent HTTP stopwatch field was recorded for the original batch.

**Retry accounting:** original HTTP traces contain 1,470 returned HTTP-200 requests. The final task counters account for 1,170; an earlier 300-call build attempt for Design 5 failed and was retried. All 1,470 are included here. The final task.turn counters also include stage-start messages, so summing them is not a reliable resource total. The earlier interrupted custom-wrapper batch is a different run and is excluded.

These are descriptive pilot comparisons. Different models, game versions, representation and execution adapters, caching and workflow limits prevent attributing the result solely to agent collaboration. No RSI or further generation was run to produce this audit.

<!-- generation-resource-comparison:end -->
