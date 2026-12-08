# Unified one-shot prompts, version 2

> Historical version. [Version 3](../oneshot_v3/README.md) is now the default for new plans and removes the long-report output obligation. The v2 renders below are retained for inspection and prior-run comparison; the render CLI now targets the active version.


Default for newly planned Lift, Support and Transport runs, at all three levels (`soft`, `medium`, `hard`). Existing saved requests and results keep their original prompt/version.

## Inspect the full prompts

Each file contains the actual complete input: original task and evaluation protocol, full material inventory, detailed engineering instructions, API documentation and task-specific JSON output contract.

| Task | Level 1 | Level 2 | Level 3 |
|---|---|---|---|
| Lift | [Easy](rendered/lift_soft.md) | [Medium](rendered/lift_medium.md) | [Hard](rendered/lift_hard.md) |
| Support | [Easy](rendered/support_soft.md) | [Medium](rendered/support_medium.md) | [Hard](rendered/support_hard.md) |
| Transport | [Easy](rendered/transport_soft.md) | [Medium](rendered/transport_medium.md) | [Hard](rendered/transport_hard.md) |

## Structure and retained detail

1. Objective and single-response scope.
2. Exact original task, constraints and evaluation protocol from `levels.yaml`.
3. Complete available blocks/connectors, once rather than repeated across roles.
4. Engineering-report representation within the final JSON.
5. Architecture and component planning, including every original plan field.
6. Detailed blueprint with static/functional block annotations and adjustment notes.
7. Per-block coordinates, neighboring distances, overlap checks, functional alignment, physical feasibility and final review.
8. Sequential construction operations, notes, adjustment/redesign principles and final summary.
9. Transport control engineering, key/action bindings, schedule and revision rules when applicable.
10. Complete original API signatures and engineering descriptions; Assembly for Lift Lv.3 and Control for Transport.
11. Existing task-specific JSON execution contract.

The original task, numerical constraints, physics/scorers, available materials, executor and operation limits are unchanged. Planning XML fields become JSON engineering-report content. Separate approval sentinels, collaborator dialogue, one-move-per-reply rules, tool introductions and conflicting standalone output formats become equivalent single-designer responsibilities. The summary API's collaborator reminder becomes a requirement to include that final check in the construction program. No example is promoted into a recommended design or repaired solution.

## Audit and maintenance

`workflow_edits.json` is the explicit source-to-replacement allowlist, with a reason for every rewrite. All other role text passes through verbatim. It includes forty role adaptations and one API-documentation reminder adaptation. Inventory consolidation retains the complete inventory content. The builder rejects changes to expected source passages instead of silently skipping their adaptation.

`one_shot_prompts.py` assembles shared engineering sections. The existing Support-only and all-task builders retain their respective output contracts. Original `baseline/BuildArena/prompt.yaml` and `levels.yaml` are read, not modified. Each rendered prompt has an adjacent `.audit.json` with source passages, replacements, explanations and source hashes. Edit the allowlist/builder, then regenerate; rendered files are inspectable exports, not independent templates to edit by hand.

Run from the project root in PowerShell:

```powershell
.\baseline\BuildArena\.venv\Scripts\python.exe -X utf8 .\code\scripts\render_one_shot_prompts.py
.\baseline\BuildArena\.venv\Scripts\python.exe -X utf8 .\code\scripts\render_one_shot_prompts.py --check
```

These commands make no API requests and do not control Besiege.

New run manifests record `prompt_version=buildarena-unified-v2`, prompt hashes and template/implementation dependency hashes; `prompt_audit.json` is saved beside the actual `combined_prompt.txt`. Generation calls read that saved prompt. Repair calls reuse the saved engineering instructions plus measured evidence, selected images and repair-specific requirements. Jev's typed decision questions are unchanged by this prompt cleanup.

## Existing plans and future runs

Saved experiment artifacts are never rewritten. Because runners pin implementation hashes, plans made before this update must not be resumed using changed code. Create a new Plan; do not edit old hashes to bypass the guard.

For the paired strategy rerun, a new Plan still imports the same five original initial programs and valid initial evidence. Its repair calls use the new unified prompt. `source_generation_prompt.txt` and its hash preserve the original generation prompt separately; this prevents attributing the old starting designs to version 2. Previous repaired solutions remain excluded. The updated repair prompt is an additional experimental change to record when comparing against older runs.

```powershell
.\code\scripts\run_buildarena_strategy.ps1 -Stage Plan
$runDir = (Get-Content '.\outputs\buildarena_observer\strategy_reruns\latest.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_buildarena_strategy.ps1 -Stage Check -RunDir $runDir
# Launch Run yourself only when ready for paid calls and physics:
.\code\scripts\run_buildarena_strategy.ps1 -Stage Run -RunDir $runDir
```

Plan is offline. Check validates hashes and pings the local observer. Run prints the current API estimate before paid inference. No inference or live physics was launched for this update. Readability and detail preservation are verified offline; improved model performance remains unmeasured.
