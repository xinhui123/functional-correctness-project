# Fresh GPT-6.1 Sol or GPT-5 designs with Jev

> Prompt update: NEW plans now use [buildarena-unified-v3](code/prompts/oneshot_v3/README.md), retaining all engineering checks while removing standalone report output. Create a new Plan under the changed source pins. Archived run prompts/results and the current no-abandon/sixteen-image policy are unchanged.


> Updated repair profile: NEW plans disable Jev abandonment and give GPT up to sixteen original images (all six before/six after views plus four selected during frames). Jev gets up to two small preview sheets. See [REPAIR_VISUAL_POLICY.md](REPAIR_VISUAL_POLICY.md). Use a new Plan after this code change; archived results remain unchanged.


New plans use the unified-v2 engineering prompt and the strategy-v2 selective-evidence controller. Each model is used for both initial generation and repairs within its own batch; Jev remains typesafe/jev-1.14. These are fresh designs, not replayed original seeds. No cross-design or cross-model memory is injected. Previous experiments and their prompts remain archived.

## Besiege setup

Keep Besiege open in Level Editor, physics stopped, Lua panel hidden, editor side panel closed, speed 100%, no dialogs and the calibrated fullscreen layout. Lua Scripting and Observer v2 must be enabled. Observer v2 was already installed; no reinstall is needed for this change. The runner checks the local observer, brings Besiege forward and loads the required environment automatically. Leave mouse/keyboard alone during physics. Run one terminal runner at a time.

## GPT-6.1 Sol, five fresh Lift Lv.3 designs

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Plan -Model 'openai/gpt-6.1-sol' -Samples 5 -Category lift -Level hard -MaxRounds 3 -DecisionPolicy strategy_v2
$solBatch = (Get-Content '.\outputs\buildarena_observer\batches\latest_sol.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Check -BatchDir $solBatch
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Run -BatchDir $solBatch
```

## GPT-5, five fresh Lift Lv.3 designs

Wait for the first batch to finish. Confirm stopped physics/hidden Lua/closed side panel again, then:

```powershell
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Plan -Model 'openai/gpt-5' -Samples 5 -Category lift -Level hard -MaxRounds 3 -DecisionPolicy strategy_v2
$gpt5Batch = (Get-Content '.\outputs\buildarena_observer\batches\latest_gpt5.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Check -BatchDir $gpt5Batch
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Run -BatchDir $gpt5Batch
```

Plan is offline. Check validates planned files and pings the local observer. Run prints the model-specific API allowance before loading the key or sending inference; it refreshes public rates when available, otherwise retains visibly dated saved rates. Estimates are allowances, not enforced dollar caps. Early success reduces actual calls; optional abandonment applies only when explicitly enabled. Do not create another Plan to resume an interrupted batch: keep the saved BatchDir and inspect its error first. A previously started batch with old code hashes needs recovery under its original implementation, not a silent migration.

## Workflow and limits

One design finishes before the next is generated:

1. One complete JSON program from the selected GPT model.
2. Deterministic construction checks/export; exact failures are retained.
3. Original Besiege physics and scorer for valid exports, with six before/after views and timed during captures.
4. On failure, Jev chooses strategy/focus/evidence: local repair, change edit method, subsystem redesign, inspect evidence or restore best. Abandonment is available only with an explicit new-plan AllowAbandon flag. Strategy details are in [STRATEGY_RERUN.md](STRATEGY_RERUN.md).
5. The same selected GPT model receives the complete base program, measured evidence and the required full visual bundle (up to sixteen original images when physics evidence exists), then returns a complete repair with predicted edit contracts. Jev receives at most two preview sheets per decision. Original local captures remain saved.
6. Rebuild/retest; stop on official success or the three-review limit (or abandonment only when explicitly enabled). An optional evidence inspection allows only one Jev follow-up per review; it does not add a repair round.

Per five-design batch: at most five initial GPT calls, fifteen GPT repair calls, thirty Jev calls and twenty physics tests. The thirty Jev limit includes optional inspection follow-ups; it is not a target number. Malformed initial output remains a generation failure within the five requested designs. API/infrastructure errors stop before further designs. No automatic HTTP retries or extra replacement designs.

Both models have separate run folders, prices, exact request/response files, construction/physics logs, screenshots, per-design histories, summary.json and report.md. Reports label the selected model and decision policy. Initial and final outcomes remain separate; intermediate repairs are not independent benchmark samples. No performance gain, Jev-specific benefit or transfer is established by offline routing tests.

## Status, resume and stop

Read status from another terminal if needed:

```powershell
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Status -BatchDir $solBatch
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Status -BatchDir $gpt5Batch
```

After inspecting an interruption, resume with Run and the SAME BatchDir. Completed designs and durable responses are reused. Uncertain HTTP attempts are blocked instead of paid again. Stop uses `-Stage Stop -BatchDir $solBatch` (or `$gpt5Batch`); an already in-flight request may still be billed. Model-specific latest_sol.json/latest_gpt5.json preserve paths across PowerShell restarts. `-Model` selects the model only during Plan; Run uses the immutable choice recorded in that batch manifest.

Category can also be support/transport; Level can be soft/medium/hard. Each new plan saves its exact task-specific prompt and audit. Fresh runs default to strategy_v2; legacy remains an explicit compatibility option. GPT-5 and Sol model routing, prompt retention, branch limits, image selection and local fixture construction are verified offline. Live performance for these fresh two-model batches awaits user execution.
