# GPT-only repair comparison from the same five starting designs

This paired control reuses the five ORIGINAL revision-zero programs from the completed Sol Lift Level 3 batch lift_hard_sol_20261113_175514_b68b. It imports only initial construction evidence and the two valid initial physical captures. It does not import the earlier successful repairs, later screenshots, final solutions or cross-design memories. New generation calls: zero. Jev calls: zero, enforced by the request guard.

## Run in PowerShell

Keep Besiege open in Level Editor with physics stopped, Lua hidden, editor side panel closed, speed 100%, calibrated fullscreen and Observer v2 enabled. No mod reinstall is needed. Run only one terminal runner.

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
$sourceBatch = (Resolve-Path '.\outputs\buildarena_observer\batches\lift_hard_sol_20261113_175514_b68b').Path
.\code\scripts\run_buildarena_strategy.ps1 -Stage Plan -SourceBatch $sourceBatch -DecisionPolicy gpt_only -RepairImages expanded
$gptOnlyRun = (Get-Content '.\outputs\buildarena_observer\strategy_reruns\latest_gpt_only.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_buildarena_strategy.ps1 -Stage Check -RunDir $gptOnlyRun
.\code\scripts\run_buildarena_strategy.ps1 -Stage Run -RunDir $gptOnlyRun
```

Plan is offline: copies and hashes original seeds/evidence, prepares exact first GPT requests, and prints the allowance. Check validates pins and pings the local stopped observer. Run prints the current estimate before paid inference, then brings Besiege forward automatically for physics. Leave mouse/keyboard alone while it tests. Do not pass AllowAbandon or MemoryBank; those are rejected for this control.

## Direct loop

1. Start from that design's unchanged initial program and available initial evidence.
2. GPT-6.1 Sol receives the complete operational program, actual construction/physics failures, geometric checks/history and available original screenshots. It diagnoses and chooses the correction itself; no synthetic Jev recommendation is supplied.
3. One complete replacement construction JSON is built and tested with the same original scorer. Repair_notes and observable repair_contract remain, as in the Jev workflow.
4. Stop immediately if successful. Otherwise repeat from the newly failed revision and its measured evidence, for at most THREE GPT repair calls per design.

GPT gets up to sixteen original images per repair (six before/six after plus four selected during) whenever valid physical capture exists. Original designs 2/3/4 initially failed construction and have no physics photos, so their first repair uses logs; later valid simulations automatically supply photos. Images of an earlier valid revision are labelled with the actual revision/time if the current construction fails. Reports remain omitted from API program copies under unified-v3. The initial program/evidence is never rebuilt/retested just to start this paired control.

Maximum across five: fifteen new GPT repair calls, zero initial generation, zero Jev and fifteen new physical tests. Early success reduces work. Invalid model output, a rejected construction or an unchanged operational program consumes its bounded attempt without unlimited HTTP retries. Infrastructure/API errors stop the runner with evidence preserved; uncertain previous requests are blocked rather than paid again.

## Inspect and resume

```powershell
.\code\scripts\run_buildarena_strategy.ps1 -Stage Status -RunDir $gptOnlyRun
```

Reports, summary.json and per-design requests/revisions/captures are saved under the new gptOnlyRun directory. Exact first requests are available at design_01/reviews/review_01/preview_request.json and analogous files before Run. The actual request logs are created under each design's requests/ during execution. Jev preview sheets are not generated or uploaded in GPT-only mode. No prior final result enters the model context.

For an interruption, retain the SAME RunDir and inspect the error before repeating Run. Do not make another Plan to resume. The latest_gpt_only.json pointer preserves that path across PowerShell sessions. An in-flight API call may still be billed if stopped; no automatic repeat is performed.

## Comparison limits and checks

Same starting programs, initial evidence, GPT model, unified-v3 prompt, image policy, operation/scoring interfaces, three-call repair cap and early-success rule are retained. The changed factor is external Jev routing versus GPT direct diagnosis/repair; Jev's optional inspection/decision outputs are absent. Stochastic model responses still differ, and five paired trajectories alone do not establish general superiority or transfer.

New rerun costs exclude initial generation and physical evidence already acquired in the source experiment. Compare NEW repair-stage cost with the original repair-stage cost; the source batch's total USD 1.8043 included five initial generations and is not directly the same cost denominator.

119 offline tests passed, with the six direct-mode tests rechecked after adding the recovery pointer. An offline temporary Plan using all five real saved starts validated two sixteen-image initial requests and three text-only construction-failure requests, with no model or game execution. No permanent plan, paid inference or physics run was launched by the assistant.
