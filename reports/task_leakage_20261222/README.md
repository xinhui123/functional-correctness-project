# When does a repeated solve count as transfer?

22 December 2026 · [Request-level audit](requests.csv) · [Reproducible offline checker](audit.py) · [Earlier BuildArena skill audit](../../outputs/buildarena_observer/rsi/skill_leakage_audit.md)

**The archive contains direct exposure to previous solutions.** The affected results measure adaptation on familiar tasks. They remain useful for measuring optimization, repair and reuse. They cannot by themselves establish an independent solve, transfer to a new task or a benefit from recursive self-improvement (RSI).

## What I verified

I checked 883 saved builder requests from the six BuildArena L3 skill campaigns, the completed BesiegeField 30-task online campaign and the BesiegeField RSI campaign. Each row represents a request, including construction failures. A repair can inherit information from an earlier attempt.

| Campaign | Stage | Requests | Any selected skill | Direct same-task skill | Exposed by this point | Output matches a direct same-task source |
|---|---|---:|---:|---:|---:|---:|
| BuildArena L3 | Initial | 55 | 55 | 54 | 54 | 2 of 44 comparable |
| BuildArena L3 | Repair | 38 | 35 | 25 | 38 | 2 of 24 comparable |
| BesiegeField online | Initial | 150 | 104 | 53 | 53 | 9 of 53 comparable |
| BesiegeField online | Repair | 378 | 171 | 60 | 141 | 8 of 60 comparable |
| BesiegeField RSI | Initial | 66 | 0 | 0 | 0 | None exposed |
| BesiegeField RSI | Repair | 196 | 29 | 0 | 0 | None exposed |

“Direct” means that a selected skill's exact version was written from a repair on the same BuildArena task and level or BesiegeField task ID. I verified the five definition fields in each selected item against its archived library and followed the version's source pair. I counted each request once. “Exposed by this point” also counts an earlier request in the same design episode. For example, all 38 BuildArena repair requests came from episodes already exposed by that point. Removing the final skill block alone would leave earlier influence possible.

**BuildArena example.** GPT-5 [design 03, revision 2](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/design_03/revisions/r02/design.json) passed with 11 parts. It supplied S029 v1 in the [Lift skill library](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/library.json). [Design 09](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/design_09/revisions/r00/design.json) and [design 10](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/design_10/revisions/r00/design.json) received that guidance. Both initial proposals matched the source construction commands and passed. The [request for 09](../../outputs/buildarena_observer/rsi/gpt5/lh_69574e41/design_09/initial_generation/request.json) shows what the builder received.

**BesiegeField example.** In [the online run](../../outputs/bf30/20261202_172036_647e6e/manifest.json), Car L2 initial proposals 02_02 and 02_03 both received S005 v1 and reproduced the program behind its 02_01 revision 2. Across all tasks, 31 of 150 initial proposals matched a program in some earlier completed job on that task, including 8 of 46 with no selected skill at that request. These counts describe overlap, not its cause.

**RSI caution.** The [separate RSI run](../../outputs/bf_rsi30/analysis/results.md) had 30 main and 36 validation designs across three previously attempted levels. Its 29 skill-bearing repair requests used other levels. Even without any initial skill selection, 18 of 66 initial programs matched an earlier job's program on the same task. Parent and challenger tests shared conditions by design. The harness evolved on repeated tasks. Neither an exact match nor the absence of a direct skill proves what the model reasoned.

**Fast search.** The [all1 suite](../all1_20261222/README.md) replayed nine existing machines. Its five fast-search entries were [special templates or spin variants](../search_plan_20261222/README.md). Those measurements establish what the machines did. They do not measure autonomous discovery by the ordinary ranker. The [26 prepared launches](../search_plan_20261222/queue.csv) are development and diagnostic runs. Keep the old scores and provenance.

### Limits of the audit

- For BuildArena I compared ordered operations, components, assembly and control fields after removing notes, summaries, expected parts, checks, skill-use declarations and motion descriptions. Eleven directly exposed requests lacked a comparable design file or program. A match is command equality under that normalization. It does not imply identical natural language.
- For BesiegeField I compared the complete ordered program after sorting JSON object keys. The source was the skill version's winning or score-improving revision. A source need not have won the level. The earlier-job comparison includes earlier repairs, excludes the current design and is confined to the same run and task. It uses archive job completion order.
- Different block orderings, renamed components, slight edits, a copied topology or a decisive hint can escape exact matching. An equivalent later endorsement of a skill need not change its original source label. Direct counts cover the explicitly retrieved text channel. They do not clear prompt templates, family-level similarity, hidden memory, model pretraining, derived heuristics or human tuning. Other campaigns were outside this request sample.
- Run `python -B audit.py` from this folder with the archive available. Use `--csv new_file.csv` to generate a separate index. The checker runs offline. It does not enforce isolation in the runners.

## Proposed evaluation protocol

### 1. Define the claim before each run

| Claim | What the agent may access | What to report |
|---|---|---|
| Independent initial solve | Official task, permitted parts, controls, generic construction API and fixed solver. Fresh context and empty task memory. | First attempt including invalid builds |
| Within-episode repair | The same inputs plus observations from that episode only | Pass and best eligible score after each fixed budget |
| Transfer of a learned method | Frozen rules, model or skills trained only on disjoint development groups | Gain over the same solver without learned assets on unseen groups |
| Reuse on a known task | Same-task examples, past attempts, known blueprints or hand-tuned templates, explicitly disclosed | Improvement over direct replay and total cost of discovery |

### 2. Separate knowledge before generation

1. Treat all inspected settings as development for the current method. Register the engine, assets, controls, objective, budgets, candidate pools, initial policy, scoring and eligibility rules before opening a sealed evaluation. New sampling seeds on an old level measure repeatability.
2. Group each task by its underlying world and mechanics. Keep level clones, all revisions, machine variants, demonstrations, descendant skills, prompt updates, caches and learned weights with their ancestors. A rule trained on a held-out solution is contaminated even if it contains no blueprint text.
3. Use separate development, qualification and sealed test groups. Keep the final group inaccessible to the proposer, improver and human tuning loop. If outcomes influence another edit, retire that group to development. [Dwork et al. on adaptive holdout reuse](https://arxiv.org/abs/1506.02629).
4. BuildArena has only three levels per family. Create private challenge variations after freezing the method and report them separately from official scores. For example, vary the span and landing geometry on a new bridge scene. On BesiegeField, vary turn direction and obstacle spacing on newly authored delivery courses. A stronger test withholds a whole mechanism family from all method development. A changed name, weather or random seed is insufficient.
5. Launch each evaluation in a clean context with a read-only allowlist of task inputs and approved frozen assets. Deny access to old chats, output folders, reference designs, other test episodes, score histories and unrestricted retrieval. Check the full ancestry of selectable assets before retrieval. Unknown provenance excludes the asset from the blind arm. Give each episode a private output directory. Record the actual request, retrieved IDs, policy hash, file hashes and budget. Reset transient state between tasks.

### 3. Measure how much the answer contributes

Compare the following on the same fresh challenges with matched build and physics budgets. Record generation cost and offline training cost separately.

- **Base solver** uses the shared construction interface with no historical memory.
- **Frozen transfer** receives only rules or weights derived from development groups. For example, estimate whether the loaded center rows connect to both banks. A rule specifying the winning brace endpoints on that scene belongs in the assisted condition.
- **Retrieval and replay** takes the closest development machine and applies a predeclared minimal fitting routine. This measures how far reuse alone can go without exposing a sealed answer.
- **Answer-assisted diagnostic** runs separately on development tasks with same-level solution text. Keep it outside independent and transfer scores.

Include paired challenges that force a different decision. First verify that blindly reusing a known design struggles on the changed requirement, then test whether the frozen solver adjusts correctly. Predefine these tests on development examples, before looking at blind scores. Exact equality and near-duplicate geometry are audit flags. Keep all attempts in the denominator. Report per-task differences and variability across independent task groups, rather than treating repeated calls on one level as independent worlds.

### 4. Keep RSI accountable

Use development evidence to propose search edits and separate qualification groups for promotion. Freeze the scorer, scene validation, split controller, telemetry collection, budgets and audit outside the editable policy. To test the improver itself, give the original and successor improvers the same fresh starting solver, allowed evidence and total development budget. Evaluate their frozen descendants once on sealed tasks. A no-memory run with a previously tuned system prompt still contains knowledge from tuning.

Keep official scores separate from semantic checks. For instance the [MCTS archive](../../outputs/mcts/l3_20261211_124238_fc96/reports/final/results.md) contains seven native Transport passes and zero completed round trips. A score can be technically valid and still fail to capture the intended behavior.
