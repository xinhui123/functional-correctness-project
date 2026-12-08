# Repair policy: fuller photos and no premature abandonment

> Prompt update: NEW plans now use [buildarena-unified-v3](code/prompts/oneshot_v3/README.md), retaining all engineering checks while removing standalone report output. Create a new Plan under the changed source pins. Archived run prompts/results and the current no-abandon/sixteen-image policy are unchanged.


New strategy-v2 plans now use the `full-budget-visual-v1` profile. This changes repair orchestration, not the unified one-shot generation prompt, original task constraints, evaluator or recorded past outcomes. Both GPT-6.1 Sol and GPT-5 use the same profile.

## GPT repair images

Whenever a valid physical capture is available, a repair receives the FULL_CONTEXT bundle rather than allowing Jev to reduce it to text-only:

| Source | Views | Maximum count |
|---|---|---|
| Before simulation | Front, right, back, left, top, isometric | 6 |
| After simulation | Front, right, back, left, top, isometric | 6 |
| During simulation | Isometric and front from up to two distinct checkpoints | 4 |
| Total original images per repair | Deduplicated and capped | 16 |

Checkpoint selection uses nearby saved times for maximum tracked height and maximum tracked spread. If those select the same checkpoint, available first/last live frames provide additional context. Spread is a selection heuristic, not proof of joint failure. Missing during captures yield twelve actual endpoint images, not fabricated intermediate pictures. If construction never yielded a valid physical capture, the repair is text-only; an earlier valid revision may supply clearly labelled images. The model receives the actual image bytes, viewpoint, revision and observed time. The same logs, complete program and geometry/repair-contract evidence remain available.

Jev still receives at most two small four-tile contact sheets. Its strategy/focus/inspection roles remain; selecting away the required GPT visual bundle is disallowed. All local captures remain archived. Costs and context allowance include the sixteen-image ceiling and are printed before inference; this increases the planning allowance and is not a guaranteed or enforced dollar spend cap.

## Jev stopping and repair decisions

ABANDON is removed from the default action menu. Jev can choose local repair, change edit method, redesign a subsystem, inspect evidence and repair an earlier tested revision when available. Early official success stops immediately. At most three review/repair rounds remain; one optional evidence-inspection follow-up per review does not add a repair round. Each attempted repair can still fail construction, produce invalid output or be operationally unchanged; these do not cause unlimited retries. API/infrastructure failures still stop the runner.

The decision objective now prioritizes likely task success within the available budget instead of the cheapest intervention. State explicitly reports repairs used, repair calls remaining INCLUDING the current review, whether a repair/test is available now and the number of later reviews. Zero later reviews does not mean the current review has no repair available. Verified local corrections without useful physics should motivate consideration of a different method/subsystem rather than repeating the same local change.

Disabling abandonment is the initial research control. It is not a claim that stopping is always bad. Reintroduce it later only after measuring saved cost against missed successful repairs on matched starts. The original decision-choice scores are not calibrated futility probabilities.

## Future commands

Create a NEW Plan; completed/previously planned runs and their source pins are not rewritten. Existing Model/Samples/Category/Level/MaxRounds parameters remain unchanged. For example:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Plan -Model 'openai/gpt-6.1-sol' -Samples 5 -Category lift -Level hard -MaxRounds 3 -RepairImages expanded
$solBatch = (Get-Content '.\outputs\buildarena_observer\batches\latest_sol.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Check -BatchDir $solBatch
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Run -BatchDir $solBatch
```

Use openai/gpt-5 and latest_gpt5.json for the separate GPT-5 batch; run one terminal runner at a time. No new paid run was launched for this change. Besiege setup remains stopped physics, hidden Lua/editor panel, speed 100%, calibrated fullscreen and Observer v2 enabled; no new mod installation is needed.

For controlled comparisons only, `-AllowAbandon` explicitly restores the option, and `-RepairImages selective` restores the former four-image selection policy. These are independent flags and are saved in new manifests. Paired replay plans have the same defaults and flags, while retaining the source generation prompt and source evidence separately. Do not silently change a completed run or resume an old paid batch against changed implementation hashes.
