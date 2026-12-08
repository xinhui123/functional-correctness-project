# Original BuildArena Support/Hard, five sampling paths

The five-root run `original_support_hard_sol_20261103_163702_b92bd0` has finished construction. For physical tests and the comparison table, use [SUPPORT_EVALUATION.md](SUPPORT_EVALUATION.md) and `code/scripts/test_buildarena_support.ps1`. Exactly five final candidates have been frozen, with refined successors selected where present. No new generation is required.

The earlier chat-launched custom batch was stopped by the user; its files remain under `outputs/buildarena/support_hard_sol_20261103_154627_f17acd`. Do not restart it for this experiment.

## Run visibly in your own PowerShell

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\run_buildarena_original.ps1 -EstimateOnly
.\code\scripts\run_buildarena_original.ps1
```

The first command only prints the plan/estimate. The second starts paid inference in this terminal and tees live output to `outputs/buildarena/console_logs/`. The Python launcher calls the original GitHub module using runpy, with the equivalent CLI:

```text
python -u -m script.run_construction --model gpt-6.1-sol --category support --level hard --n_sample 5 --n_worker 1
```

This is one original project with five root planning samples, not five replacement runs of a custom sampler. Original prompts, tools, scheduler, within-stage limits and task retry behavior remain. Each sample can require hundreds of model calls and may fail; n_sample=5 does not guarantee five successful bridges. No RSI or shared learned memory is added.

Only the model registration and passive HTTP recording are new: CLI alias `gpt-6.1-sol` maps to OpenRouter `openai/gpt-6.1-sol`, using the ignored config's openrouter key. No forced token cap, custom request cap, dollar cap, wall-time cap, preflight generation or artificial restart is added. SDK/provider defaults apply. Initial cost estimate USD 5–30 is uncertain and is not an enforced maximum; inspect live charges and stop when needed.

## Outputs and monitoring

The terminal prints the run directory and every API request's task/process label, response status, reported cost and cumulative reported total. Requests in progress or without reported costs are not included in settled totals.

- Console output: `outputs/buildarena/console_logs/original_support_hard_<timestamp>.log`.
- Run directory: `outputs/buildarena/original_support_hard_sol_<timestamp>_<suffix>`.
- Run metadata and source hashes: `manifest.json`.
- Model request/response payloads: `api/`; no authorization headers or keys are saved.
- Request accounting and task labels: `requests.db`.
- Original project data: the new `baseline/BuildArena/datacache/support_hard_gpt-6-1-sol_<date>_<time>/` directory. Contains task_database.db, plan JSON, stage Markdown/JSON conversations, machine operation histories and exported BSG files when the stage completes.

Ctrl+C interrupts the foreground run. To explicitly terminate its process tree from another PowerShell, use the printed run directory:

```powershell
.\code\scripts\stop_buildarena_original.ps1 -RunDir 'C:\full\printed\run\directory'
```

Never infer that the bridge passed from construction completion. Simulation and analysis are separate original entry points and do not need generation calls for Support:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\baseline\BuildArena'
.\.venv\Scripts\python.exe -u -m script.run_simulation --help
.\.venv\Scripts\python.exe -u -m script.run_simulation --db 'datacache\<new-project>\task_database.db'
```

Before actually invoking simulation, inspect the completed sampling paths and machine selection: the upstream CLI sets --rfd default=True with store_true, so it has no CLI switch to disable that filter. It can omit non-refined final machines. Do not assume the example simulation command evaluates exactly five complete designs. The upstream Python main function exposes rfd_only=False if needed; select the evaluation set explicitly after construction. Open installed support_hard.blv in Besiege Level Editor at calibrated fullscreen, stopped, Lua panel hidden. Intermediate components are not separate independent designs. Analyze each actual simulation directory with original analyze.sim_support. Preserve failures, errors, traces and missing telemetry; do not substitute hand-edited machines or rerun generation to repair UI failures.

This reproduces the original workflow with a new model and smaller sample count. It does not reproduce the published numerical scores or historical Steam/game/mod environment.
