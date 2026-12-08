# Unified one-shot prompts, version 3

Current default for newly planned Lift, Support and Transport runs, all three levels. Version 3 removes the extra long-report output obligation introduced in version 2, while preserving original engineering requirements, numerical checks, task/material/API content and construction output contracts. Archived version-2 prompts and saved experiment requests/results remain unchanged.

## Inspect full prompts

| Task | Level 1 | Level 2 | Level 3 |
|---|---|---|---|
| Lift | [Easy](rendered/lift_soft.md) | [Medium](rendered/lift_medium.md) | [Hard](rendered/lift_hard.md) |
| Support | [Easy](rendered/support_soft.md) | [Medium](rendered/support_medium.md) | [Hard](rendered/support_hard.md) |
| Transport | [Easy](rendered/transport_soft.md) | [Medium](rendered/transport_medium.md) | [Hard](rendered/transport_hard.md) |

## What is retained

- Exact original task descriptions, evaluation protocols, material inventory, numerical constraints and API signatures/semantics.
- Overall architecture and all original per-component planning topics, including functionality, assembly, motion control, components and design requirements.
- Every-block center calculations, neighboring distances, minimum-clearance checks, collision checks, functional orientation/mounting/alignment, physical feasibility and final consistency review.
- Complete explicit operation arrays, component/assembly/control requirements, ID/face/shift rules and original execution limits.
- Existing concise summary/checks and useful block notes. Transport control_design/config/sequence remain part of the original task-specific controller interface.
- Repair_notes and repair_contract when requested by adaptive repair instructions; the feedback system consumes those fields.

## What changes from version 2

The shared reporting section no longer instructs the model to put full planning/blueprint/verification reports into extra JSON fields. The complete architecture checklist is still present, but it is not an additional output schema. Every per-block calculation/check is still required; only concise key outcomes go into checks. Do not add engineering_report, a standalone plan/review object or a full calculation transcript. This does not ask the model to optimize part count, copy a canonical architecture, change materials or alter scoring.

A model-input helper also removes ONLY the unused top-level engineering_report from older saved programs when forming GPT repair requests. The raw saved response/program remains untouched; operations, components, controls, summary/checks, notes and contracts are retained exactly as data. Legacy repair evidence copies of the program use the same omission. Programs without this field retain their original serialization. The report is not rejected by the parser or silently deleted from experiment archives.

## Versioning and audit

workflow_edits.json contains the full original source-to-adapted wording and reasons. All unlisted source-role text passes through verbatim. It retains the earlier workflow adaptations and adds two explicitly audited output-presentation edits for reviewer reporting. Each rendered prompt has a companion audit JSON; each new run stores the exact prompt, version and dependency hashes. Original upstream prompt.yaml and levels.yaml are not edited.

```powershell
.\baseline\BuildArena\.venv\Scripts\python.exe -X utf8 .\code\scripts\render_one_shot_prompts.py
.\baseline\BuildArena\.venv\Scripts\python.exe -X utf8 .\code\scripts\render_one_shot_prompts.py --check
```

These commands are local only, without model calls or Besiege input. The nine renders are the actual complete inputs, not independent templates to edit manually. Source assembly remains in one_shot_prompts.py and the existing one-shot builders.

## Future runs

Create a new Plan to use v3. Existing plans pin earlier implementation/template hashes and are not silently migrated. No archived prompt, generated design or completed outcome is rewritten. The current no-abandon/sixteen-image repair profile remains unchanged by this output-only update. Both GPT models use v3 for future plans; the public pricing estimate is still printed before paid inference. A new plan does not regenerate anything until the user launches its paid Run.

Offline checks verify retained task/API/engineering details, all nine prompt contracts and the omission of legacy reports from model-input copies without changing operational fields or saved files. Reduced token use or improved physical success needs measurement; no paid experiment or live physics was started for this update.
