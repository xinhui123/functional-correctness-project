# Strategy-based Jev with selective visual evidence

> GPT-only paired control is available with `-DecisionPolicy gpt_only`. It reuses original starts/evidence and makes no generation or Jev calls. Commands for the latest five Sol seeds are in [GPT_ONLY_COMPARISON.md](GPT_ONLY_COMPARISON.md). Plans record their controller; Run follows that saved choice.


> Prompt update: NEW plans now use [buildarena-unified-v3](code/prompts/oneshot_v3/README.md), retaining all engineering checks while removing standalone report output. Create a new Plan under the changed source pins. Archived run prompts/results and the current no-abandon/sixteen-image policy are unchanged.


> New-plan default: `full-budget-visual-v1`, no ABANDON action, GPT full context up to sixteen images and explicit usable current repair/test budget. Jev previews remain capped at two four-tile sheets. Prior four-image behavior is now the optional `-RepairImages selective` comparison; `-AllowAbandon` restores stopping explicitly. See [REPAIR_VISUAL_POLICY.md](REPAIR_VISUAL_POLICY.md). Historical prepared runs below retain their old recorded policy and require a new Plan under changed code.


> Prompt update, 2026-11-13: newly planned runs use `buildarena-unified-v2` engineering instructions for GPT repairs. Create a new `-Stage Plan` before Check/Run; the older prepared directory below is historical and its pinned code has changed. Original starting designs and initial evidence are still reused; their initial generation prompt is preserved separately as `source_generation_prompt.txt`. See [prompt guide](code/prompts/oneshot_v2/README.md) for all nine full prompts and migration commands. This adds a prompt change to the experimental comparison; it is not a pure Jev-only ablation.


Implemented 13 November 2026. This prepares a new five-design rerun; no paid inference or physics experiment was launched during implementation. The completed five-design batch and its results remain intact.

## Run the prepared comparison

The new run reuses the same five original starting programs and only their revision-zero evidence. Two valid initial physical captures are copied and hash-checked; the other three starts retain their detailed construction failures. Earlier successful repairs, final results and cross-design experience are not injected into the new decision context. There are no initial-generation API charges.

Observer v2 has been installed and restarted successfully. Besiege was left stopped on matrix_flat, speed 100%, Lua hidden and editor side panel closed. No mod reinstall is needed for this prepared run.

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\run_buildarena_strategy.ps1 -Stage Plan
$runDir = (Get-Content '.\outputs\buildarena_observer\strategy_reruns\latest.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_buildarena_strategy.ps1 -Stage Check -RunDir $runDir
.\code\scripts\run_buildarena_strategy.ps1 -Stage Run -RunDir $runDir
```

Check sends only a local observer ping and validates source/evidence hashes. Run makes paid decisions and controls physics in this visible terminal. Leave mouse/keyboard alone during physics; Besiege is focused automatically. Run only one runner. Keep the same RunDir for status/resume; Plan creates a separate experiment.

The historical prepared directory was `outputs/buildarena_observer/strategy_reruns/lift_hard_20261113_150440_551c`; use a new Plan with the current prompt/code version.

## What Jev now decides

Each failed design can use at most three reviews. Jev selects a strategy and a focus, rather than automatically choosing visual repair whenever an image exists:

| Strategy | Executed behavior |
|---|---|
| LOCAL_REPAIR | GPT makes a targeted correction from the current complete program. |
| CHANGE_EDIT_METHOD | GPT must change the operation/mounting method for edits not reflected in the built artifact. |
| REDESIGN_SUBSYSTEM | GPT may replace the blocking subsystem while preserving original task constraints and unaffected components. |
| INSPECT_EVIDENCE | The runtime gathers expanded operation-sequence windows and tool/export facts, then makes one follow-up Jev decision. The follow-up cannot inspect again. This action is omitted if no trace exists. |
| RESTORE_BEST | GPT repairs from the best earlier physically tested revision by task indicator. Only offered when an earlier valid test exists; this ranking is not a guarantee of stable flight. |
| ABANDON | Stops the design and retains its failed outcome. |

Focus choices are construction, placement, structure, actuation or uncertain. With previews, an additional bounded question classifies visible tilt, possible separation, no clear listed issue or insufficient visibility. These are model observations, not official scoring or established physical causes. Multiple questions share one request; they are not treated as conditionally dependent answers.

Early official success still stops immediately. At most three GPT repair calls, six Jev calls (including optional inspection follow-ups) and three new physical tests per design. Duplicate operational programs are logged without repeating construction/physics; changing notes alone does not count as a physical repair. Correcting expected-part metadata can still change construction validity. Invalid/incomplete model output consumes the review without automatic HTTP retry.

## Evidence improvements

Existing facts are provided automatically, without asking Jev to retrieve trivial known errors:

- Exact failing component, rejected operation/index, requested parameters and tool error.
- Rollback/overlap messages even when the previous wrapper incorrectly labelled the operation successful.
- Actual tool-reported positions, directions, inlet/outlet coordinates and heater centers/radii.
- Before/after reported deltas for shift operations and coordinate-frame-qualified raw BSG transforms.
- The previous repair's claims, observed metrics, solved/unresolved history and remaining allowance.

GPT must return a structured repair_contract with predicted positions or direction text for selected blocks. The runtime checks these against actual construction summaries and supplies met/not_met/unknown results at the next review. These checks do not replace original success scoring. Printed coordinates may be rounded; a no-delta tool message is reported as an observation requiring confirmation, not automatically proof of an export bug.

Full evidence is saved locally. Jev gets bounded excerpts with explicit counts/limits; expanded inspection supplies operation-sequence context around failures/edits. GPT receives the complete selected base program and the review's full structured evidence.

## Historical / optional selective image policy

All original screenshots remain in the archive. Selection, source hashes, actual revision/time labels and exact uploaded payloads are logged. Contact sheets only resize and label original pixels; there is no generated/fabricated visual evidence.

| Consumer | What is uploaded | Hard limit |
|---|---|---|
| Jev | A geometry contact sheet and a motion contact sheet, when physical images exist. Sheets are 576×660 with at most four labelled 288-pixel tiles. | Two sheets per call; no full 42-image dump. |
| GPT: TEXT_ONLY | Logs and structured evidence. | Zero images. |
| GPT: GEOMETRY | Before isometric/front/top and after isometric. | Four original frames. |
| GPT: MOTION | Before isometric, up to two selected during isometric frames, and after isometric. | Four original frames. |
| GPT: ALTERNATE | Complementary before rear/right/left and after front, omitted from the preview sheets. | Four original frames. |

The motion selector uses recorded telemetry times of maximum tracked height and maximum tracked spread, then selects nearby available during checkpoints. Spread is an evidence-selection heuristic, not a joint-break detector. Duplicate selections are removed; first/last during frames provide a fallback. No missing historical checkpoint is fabricated. Before/after labels are nominal endpoints; during labels record observer ticks/100 with the timing caveats in DURING_SCREENSHOTS.md.

For new 30-second tests the installed observer targets six views at 5/10/15/20/25 seconds, plus six before and six after (42 PNGs when all checkpoints are captured). Missing/missed checkpoints are explicit warnings. The older reused initial captures have twelve before/after frames and no during images. Jev sees that availability difference. Selected full frames are attached programmatically; paths alone are not represented as model vision.

The provider documents typed Decisions questions and Jev image inputs; actual accuracy and new multimodal-request compatibility still require the user-launched run. [Decisions reference](https://openrouter.ai/docs/api/api-reference/alphadecisions/submit-a-decisions-request), [multimodal reference](https://openrouter.ai/docs/guides/community/multimodal-decisions).

## Cost, logs and stopping

The offline full-rerun planning allowance is approximately **USD 9.49**, not a guaranteed bill or enforced dollar cap. It includes full completion/reasoning caps, image allowances and all optional inspection calls. Public prices are refreshed when possible before Run. Maximum for five designs: zero generation calls, thirty Jev calls, fifteen GPT repair calls and fifteen new physics tests. Early pass/abandonment reduces usage.

```powershell
.\code\scripts\run_buildarena_strategy.ps1 -Stage Status -RunDir $runDir
.\code\scripts\run_buildarena_strategy.ps1 -Stage Stop -RunDir $runDir
```

Ctrl+C also stops the visible runner. A submitted request may still be billed. STOP persists in the parent and all children. Unresolved requests, interrupted construction and interrupted physics are not silently retried. Saved complete scoring failures can use the existing per-design Analyze stage after inspecting evidence.

`report.md` and `summary.json` track the five outcomes and NEW costs, excluding original generation/repair charges. Each design retains:

- `reviews/review_XX/evidence.json`, optional expanded_evidence.json and image_selection.json.
- Preview PNGs and, for the first review, preview_request.json prepared offline for inspection.
- Exact Jev request/response, strategy/focus/bundle probabilities, optional inspection follow-up and visible-observation answer.
- Exact GPT request/response, selected original image identities, repair contract and operation fingerprints.
- All original/new traces, raw telemetry, camera metadata, original analysis and preserved initial evidence.

## Optional case memory

The memory-selection interface is implemented but disabled for this paired comparison. No automatic rule promotion or cross-design learning occurs by default. An explicit external observed-case bank can be supplied to a future Plan using `-MemoryBank <path>`. Only successful cases with matching program, score and physical-evidence hashes are admitted; comparison-batch repairs are rejected as memory to prevent answer leakage. Up to three same-task-category cases are exposed, and Jev can choose one or SKIP. They remain scoped multi-edit observations, not proved causal rules or evidence of held-out transfer.

## Validation boundaries

The 73-test strategy/replay/adaptive/batch/during suite passed; the final affected 21 strategy/replay tests were rechecked after the last geometry-parser update. Tests cover early pass, third-repair testing, abandonment, bounded inspection, duplicate suppression, failure trace delivery, image caps/time selection, provenance, memory leakage rejection and source-preserving replay. Python compilation, PowerShell parsing and installed observer-v2 stopped-state ping passed. No new paid inference or physics was started by the assistant.

Live multimodal decision quality, structured repair output, during-frame timing/overhead and end-to-end success are still unmeasured for this new controller. This rerun changes evidence, routing and visual instrumentation together; it compares the revised overall workflow with the old workflow, not Jev in isolation. Matched-rule and GPT-only ablations remain necessary for a causal contribution claim.
