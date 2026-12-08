# One-shot Support Level 3 generation

`code/scripts/buildarena_one_shot.py` uses the saved OpenRouter key. Its default model is `openai/gpt-6.1-sol`; `--model openai/gpt-5` selects GPT-5. Each design has one HTTP inference request and one combined prompt. It performs no model follow-up, automatic repair, HTTP retry, Besiege automation or background launch.

## GPT-5: generate and test five Support Lv.3 designs

The verified 2026-11-04 public-catalog planning estimate is USD **1.91106250** for five GPT-5 requests at the same 32768-token cap, including reasoning. This assumes the full output cap and a conservative input allowance; it is not an enforced dollar cap. No GPT-5 inference has been sent by the setup check. Model/project/report labels now come from the requested/saved model instead of being fixed to Sol.

Run in foreground PowerShell, with the existing ignored OpenRouter configuration:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
$pythonExe = Join-Path $PWD 'baseline\BuildArena\.venv\Scripts\python.exe'

# Optional refreshed price check: public catalog only, no model request.
& $pythonExe -u -X utf8 .\code\scripts\buildarena_one_shot.py --model openai/gpt-5 --samples 5 --max-tokens 32768 --estimate-only

# Paid generation: five independent one-shot designs, one request each.
& $pythonExe -u -X utf8 .\code\scripts\buildarena_one_shot.py --model openai/gpt-5 --samples 5 --max-tokens 32768
```

Wait for `Finished. Manifest:`. Each successful design says `ready_for_simulation`. The manifest retains parse/geometry failures as failed attempts; avoid starting a second generation command to repair them. A model/network error stops the remaining requests. If generation is incomplete, inspect the saved manifest before testing.

Copy the **generation command's** `Run directory:` into the variable below. The estimate command also prints its own directory; that estimate-only directory cannot be tested. Do not omit `-RunDir`, because the existing test wrapper defaults to the earlier Sol run.

```powershell
$runDir = 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\outputs\buildarena\oneshot_support_hard_REPLACE_WITH_GENERATION_RUN'
.\code\scripts\test_buildarena_one_shot.ps1 -Stage Prepare -RunDir $runDir
```

In Besiege load the installed `support_hard` level in Level Editor. Turn Free Build Mode ON so the red bounds are absent. Stop simulation, keep speed at 100%, hide the Lua panel (Ctrl+L toggles it), and close dialogs. Use the same display/window layout as the previous successful tests. The embedded Lua and machine import are activated by the automation; do not manually start simulation or paste a script.

```powershell
.\code\scripts\test_buildarena_one_shot.ps1 -Stage Run -RunDir $runDir
```

Leave the mouse and keyboard alone until the command returns. Testing uses no model calls; it imports each prepared machine, runs the original 17-second Support test and captures/scorers the ballast telemetry. It skips already resolved designs. If an infrastructure failure requires retry, restore stopped simulation/Lua-hidden state and use `-Stage Run -RunDir $runDir -Design N -Retry`; retain the existing generation.

```powershell
.\code\scripts\test_buildarena_one_shot.ps1 -Stage Report -RunDir $runDir
Get-Content (Join-Path $runDir 'support_evaluation\comparison_table.md')
```

Results are stored under this run's `support_evaluation/`: `comparison_table.md/csv`, `per_design_results.csv`, `evaluation.json` and `console_logs/`. The new row is `GPT-5 (one shot)`; the published GPT-5 row is the original agent workflow, not this generation condition. Raw prompts, responses, usage, costs, generation time and local construction traces remain in the generation directory.

## Commands

From PowerShell:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\baseline\BuildArena\.venv\Scripts\python.exe -u -X utf8 .\code\scripts\buildarena_one_shot.py --samples 5 --estimate-only
.\baseline\BuildArena\.venv\Scripts\python.exe -u -X utf8 .\code\scripts\buildarena_one_shot.py --samples 5
```

The first command saves the combined prompt and prints a price estimate. It does not load credentials or request model inference. It may read the public model catalog for current prices. If the public catalog is inaccessible, the default model uses dated verified input/output rates, with a 25% planning margin on input price. An absent model in a successfully fetched catalog does not trigger a pricing fallback.

The second command starts five independent one-shot designs in this terminal, using the ignored `openai.local.config` [openrouter] api_key or OPENROUTER_API_KEY. Use `--samples 1` for one design; this is the script's default. A new command creates a new run and new paid requests. Do not rerun generation to repair a logging or game issue.

The default completion cap is 32768 tokens per request, including reasoning. It is adjustable with `--max-tokens`, but changing it changes the experiment. The 2026-11-04 estimate-only check produced a conservative planning estimate of **USD 2.183725 total for five designs**, using full output limits and 43626 input-token allowances per call. This is not a spending guarantee; actual usage/cost are logged. Published model-page rates were input USD 2/M and output USD 10/M: [OpenRouter GPT-6.1 Sol](https://openrouter.ai/openai/gpt-6.1-sol). Generation reasoning effort and sampling settings otherwise use provider defaults, matching the earlier runner's approach.

## Combined prompt and output

The prompt includes:

1. Exact Support/hard task from the baseline levels.yaml.
2. Original Planner, Drafter, Draft Reviewer, Builder and Guidance system prompts from prompt.yaml, with the same available-block descriptions filled in.
3. Original construction/inspection tool signatures and documentation.
4. A final one-shot output contract replacing interactive role turns, requests for a future reviewer, TERMINATE and the individual XML/Markdown output formats.

The model returns a JSON object with a short design summary, global checks, declared part count and the COMPLETE ordered construction program. All additions and connectors must be explicit. Python parses the JSON and invokes only whitelisted original Machine methods; it does not execute model-authored Python. Directions such as north or up are resolved deterministically to existing faces using original geometry. The compiler does not choose a bridge topology, add missing braces, change placements, search for repairs or ask the model again.

The original collision and attachment checks stay enabled. Any rejected operation ends that design's execution. Its partial operation history and failure are saved; it is not counted as a ready candidate. Other independent requested designs still run. API/network errors stop remaining requests to avoid repeated charges. Successful local execution produces standard BSG and operation-history JSON files, ready for a later Support simulation; it does not certify physical success.

## Test the completed 2026-11-04 batch in Besiege

The completed run is `outputs/buildarena/oneshot_support_hard_20261104_1737004eea`: five requests, all five exported, reported generation cost USD 0.4963024. Parts are 70,142,74,86,131 (mean 100.6). All five have 22-unit north–south center spans; that is a geometry diagnostic, not a load-bearing result.

The evaluator now accepts the one-shot manifest directly. It freezes one machine per requested attempt and reuses the same Support preprocessing, 17-second simulation and scorer as the original five-design evaluation. The comparison table contains both original-workflow and one-shot rows. No generation or API request is made during evaluation.

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\test_buildarena_one_shot.ps1 -Stage Run
```

Use the supplied support_hard level, stopped simulation, Free Build Mode ON, 100% speed and Lua hidden. Leave the mouse/keyboard alone once testing begins. If Windows blocks foreground activation, Alt+Tab to Besiege when prompted. The wrapper defaults to this exact completed run; -RunDir can explicitly choose another completed one-shot run. It never chooses an estimate-only directory.

Results and logs are in this run's `support_evaluation/` directory. `comparison_table.md/csv` include published rows, original workflow (92.4 parts, 0% success, 0 load) and the one-shot row. `per_design_results.csv` and `evaluation.json` retain case-level results. Pending physical metrics stay blank. Use `-Stage Analyze -Design N` to recover scoring from a saved CSV and `-Stage Report` to regenerate reports without game input. Successful tests are skipped. For a necessary physical retry, restore the stopped/Lua-hidden state and explicitly use `-Stage Run -Design N -Retry`; previous telemetry stays intact.

Physics testing is now complete: five valid recorded evaluations, three passes (designs 3/4/5), success 60%, mean parts 100.6 and mean official maximum-load indicator 147.716 (147.7 displayed). The user launched the foreground tests; this result update reuses saved data without new inference or simulation. See [SUPPORT_RESULTS.md](SUPPORT_RESULTS.md) for the combined comparison and per-design scores.

## Generation evidence files

The terminal prints a new directory under `outputs/buildarena/oneshot_support_hard_<timestamp>/`:

- `combined_prompt.txt`: the exact single prompt sent to the model.
- `source_role_prompts.json` and `task.txt`: original prompt sections and task for auditing.
- `request.json`: request body only, without authorization headers.
- `manifest.json`: model, source hashes, experiment differences, price estimate, per-design status, token usage, reported cost and artifact paths.
- `design_01/response.txt` and `api_response.json`: full visible response and provider response metadata; exact configured key redacted.
- `design_01/design.json`: parsed construction program.
- `design_01/construction.log`, `operations.jsonl`, `execution.json`: original tool output, requested/resolved arguments and final execution status/errors.

Original-format machine files go under `baseline/BuildArena/datacache/support_hard_gpt-6-1-sol-oneshot_<timestamp>/machine/<id>/`. The script writes no game-installation files. File names are short enough for the current Windows environment.

For a saved valid response whose local execution never completed, an offline recovery option exists:

```powershell
.\baseline\BuildArena\.venv\Scripts\python.exe -u -X utf8 .\code\scripts\buildarena_one_shot.py --build-response 'C:\full\run\design_01\response.txt'
```

It loads no key and makes no model request. It refuses to overwrite an existing execution result or relabel an edited response as the original one-shot output.

## Comparison scope

This is a combined-prompt generation condition, not the original multi-agent baseline. Record these differences: one model response, a batch operation-list representation, deterministic compass-face aliases, a 2000-operation guard instead of a 300-agent-turn limit, an explicit output-token cap, and one connected structure (valid under the task's limit of three; all five earlier root plans also used one). A positive result would not isolate which difference caused the gain. Keep the earlier original baseline results intact.

Use the same standalone game, level, ballast preprocessing and scorer for subsequent physical tests. Retain all requested design attempts, including parse/geometry failures, in the comparison rather than selecting only successful exports. The generation manifest separates requested samples, requests actually attempted, and ready candidates. No real one-shot physics performance is claimed before these tests.
