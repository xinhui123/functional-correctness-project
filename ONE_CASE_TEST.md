# One-case local test: generation to physics scoring

Approved on 2026-10-21: GPT-4o mini, maximum $1 API spend, one dataset setting and one sample. No API request has been made by this setup work. The key pasted into chat was not copied to files or commands; revoke it and enter a replacement only in the local hidden prompt.

## Controls

- Original `levels.yaml` task: **Lift / soft (Easy)**.
- Original construction entry point, one sample and one worker.
- At most **40 attempted requests**, across all spawned workers and task retries, via an atomic SQLite reservation ledger.
- Each attempt reserves $0.021; maximum reserved total **$0.84**, below the authorized $1.
- GPT-4o mini only, maximum 2,048 output tokens per request, no SDK retries, 60-second request timeout, 10-minute generation timeout.
- Bound uses documented standard rates checked 2026-10-21: $0.15 input / $0.60 output per million tokens, pessimistically counting the whole 128k context as input on every call. It is a local conservative bound at those prices, not an account-wide billing limit. Other programs using the same account are outside it. Source: https://developers.openai.com/api/docs/models/gpt-4o-mini .
- The model or budget may stop generation before a usable machine exists. Do not automatically repeat Generate: each invocation is a separate paid run. This is a budget-limited setup test, not reproduction of the paper's GPT-4o baseline.

## 1. Generate

You can now save the key in the Git-ignored root file `openai.local.config`:

```ini
[openai]
api_key = YOUR_KEY_HERE
```

Do not add quotes. The file is local plaintext and excluded by `.gitignore`; only the empty `.example` file is suitable for GitHub. An existing `OPENAI_API_KEY` environment variable takes precedence. The launcher reads the config automatically, so you do not need to enter the key each run.

For a single tiny API check before BuildArena, run `baseline/BuildArena/.venv/Scripts/python.exe code/scripts/test_api_hello.py`. It sends one GPT-4o-mini greeting request, caps output at 32 tokens, disables retries, and prints reply/model/response ID/token usage. It does not run the BuildArena workflow or simulate a machine. Each explicit execution makes one paid API request, independently of the old run's ledger.

Open a local PowerShell window and run:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\run_buildarena_one_case.ps1 -Stage Generate
```

If both OPENAI_API_KEY and the local config file are absent, the script asks for a key with hidden input and removes that newly entered environment value on exit. A present but empty config file should be filled locally. Construction runs in the background with logs redirected so no game interaction is needed during generation.

Copy the **Run directory** printed by the script. Open its `generation.log` to follow progress. Continue only if `manifest.json` has `status: ready_for_simulation` and contains a machine_json path. The candidate must be a completed exported machine. Upstream uses approved=False for completed non-rotating builds, so that flag is not a physics or simulation prerequisite. No manual or synthetic replacement is counted as the model's result.

The original 2026-10-21 run `one_case_20261021_102126_456694` has been recovered to ready_for_simulation without another API call. An overly strict local approval filter had blocked it; the underlying construction database is unchanged. Other previously blocked completed exports can be selected with `-Stage Prepare -RunDir <full-run-path>`.

## 2. Prepare Besiege

Launch the standalone game. Use an empty sandbox for Lift, at the same fullscreen resolution and scaling as calibration. Do not change physics settings. The current coordinate configuration was measured with the game's default toolbar and Lua panel positions; a changed layout needs recalibration.

Verify MODS shows Lua Scripting Mod ON. In build mode, click empty space and press Ctrl+L to check the panel, then hide it again. Close all dialogs. Use English keyboard input and turn Caps Lock off. Save any machine you want to keep: the original simulation automation loads the test machine and clears the current machine at the end.

## 3. Simulate exactly one generated machine

Replace the example path with the printed Run directory:

```powershell
.\code\scripts\run_buildarena_one_case.ps1 -Stage Simulate -RunDir 'C:\full\path\to\one_case_run'
```

After submitting, keep hands off the mouse/keyboard and keep Besiege unobstructed. The script copies the selected machine's history to the upstream-style `_sim` project and calls original `simulation_lift.main` for that one completed generated machine. It loads the exported BSG, places it on the ground, runs ten seconds of Easy evaluation, copies the Lua log, saves a trajectory CSV, and clears the current machine. This stage sends no model requests.

If Windows blocks automatic focus, the terminal gives you 20 seconds to Alt+Tab to the actual Besiege game. Leave it foreground; controls resume only after verification. Exact title and Unity window class exclude Explorer folders and browser pages. On timeout no simulation clicks are sent, and the same Simulate command can be retried without another Generate run.

If a click misses, press Ctrl+C in the terminal when possible, return the game to stopped build mode, and report the last printed step. Do not rerun Generate to fix a UI problem. A failed simulation may have left temporary game state; inspect it before retrying.

## 4. Analyze

```powershell
.\code\scripts\run_buildarena_one_case.ps1 -Stage Analyze -RunDir 'C:\full\path\to\one_case_run'
```

This calls original Lift scoring and saves `analysis.json` plus the updated manifest in that Run directory. The full circle is complete only when real generation, simulation CSV, and analysis exist. `pipeline_completed: true` means the software path completed; `physics_pass` separately records whether the generated design passed the task. A functioning pipeline may produce a failed design.

The standalone game 1.90 and author mod 1.1.9 remain environment deviations from the published setup. Capture a fresh UI calibration if display layout differs from the previous session.
