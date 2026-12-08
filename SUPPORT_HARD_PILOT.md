# Five-design GPT-6.1 Sol Support Level 3 pilot

**Stopped and superseded by user on 2026-11-03.** The chat-launched custom batch was terminated; its evidence is preserved. Do not restart this launcher for the requested reproduction. Use `ORIGINAL_SUPPORT_RUN.md` and `code/scripts/run_buildarena_original.ps1` to run the original upstream n_sample=5 command visibly in your own terminal.

Scope: five independent baseline sampling paths for original Support/hard. Every baseline agent uses OpenRouter `openai/gpt-6.1-sol`, medium reasoning. No cross-design memory, model switching, prompt optimization or RSI is added. This is a capped exploratory pilot, not the paper's 64-sample benchmark replication.

The attached table reports GPT-5 Support Lv.3 success 10.9% and mean indicator 24.9 across 64 samples. The new model and local standalone game differ. Five outcomes alone cannot establish superiority: if success probability were 10.9%, zero successes in five would occur about 56% of the time. Report all five sampling paths, including generation failures, and separate executable-design success from physics success.

## Launch and cost controls

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\baseline\BuildArena\.venv\Scripts\python.exe .\code\scripts\buildarena_support_batch.py generate
```

Every Generate call creates a new paid batch. Do not rerun it to inspect or simulate a saved run. Cost estimate prints before inference. Initial planning estimate is USD 5–30 for the batch, not a measured forecast. Operational defaults: USD 30 total, USD 6 per design, 500 attempted calls per design, 8192 output tokens including reasoning per call, 30-minute scheduler limit per design, no SDK retries and no alternative-model fallbacks. Upstream task-level repair/retry logic is retained and counted. Caps can censor a sample before a finished design exists; do not silently replace it.

The guard reserves conservative text/tool input cost using serialized UTF-8 byte count plus overhead at the cache-write rate, and full capped output cost. It stays below the long-context threshold, limits provider prices, then settles reservations against OpenRouter's reported usage.cost. Failed or unknown charges retain their reservation. These are local controls, not an account-wide spend limit. Preflight tool-call/result compatibility uses two additional tiny calls and is included in the ledger. Requests, responses and costs are saved under the run; no API keys or request headers are written there.

The initial setup-only batch `support_hard_sol_20261103_154438_137a7d` was stopped after a Windows absolute-path issue; no construction API calls occurred, only the roughly USD 0.0005 compatibility check. The corrected active run is `outputs/buildarena/support_hard_sol_20261103_154627_f17acd`.

## Status

```powershell
$runDir = 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\outputs\buildarena\support_hard_sol_20261103_154627_f17acd'
.\baseline\BuildArena\.venv\Scripts\python.exe .\code\scripts\buildarena_support_batch.py status --run-dir $runDir
```

Each design has its own database, generation.log and raw API evidence. The manifest records finished sampling paths; Status also reads live task stages and the shared cost ledger. Accounted/reserved cost includes unfinished/unknown-cost calls; it is not necessarily settled billing.

## Correct Support simulation environment

The upstream asset `baseline/BuildArena/asset/support_hard.blv` is installed in standalone game `Besiege_Data/CustomLevels/support_hard.blv`. SHA256: `3CA556A37B5B1C402446EA0DEE3C6BA3A848366159DB0D5EC821A234DA3DFCA5`.

Open Level Editor from the main menu, open its Load Level button, and select support_hard. The map contains two separated platforms. Keep the game fullscreen with the existing calibration, stopped, Lua enabled but panel hidden, and close level-tool panels/dialogs. Do not evaluate Support in the empty Lift sandbox. Save any current work before the original automation loads and clears machines.

After completed designs exist and the proper level is open:

```powershell
.\baseline\BuildArena\.venv\Scripts\python.exe .\code\scripts\buildarena_support_batch.py simulate --run-dir $runDir --support-level-ready
.\baseline\BuildArena\.venv\Scripts\python.exe .\code\scripts\buildarena_support_batch.py analyze --run-dir $runDir
```

Simulation/analysis use the original Support functions and make no inference calls. Each evaluation runs 17 seconds with an injected ballast block and changing mass. Multiple substructures must produce a final assembled export; the harness never substitutes a successful individual component for the complete design. Completed unverified exports are eligible in line with upstream export handling; construction approval is not physics success.

Inspect CSV validity and presence of ID_Ballast position and mass rows before interpreting scores. Missing/invalid telemetry is an evaluation failure, not evidence of a weak bridge. Use raw logs to distinguish infrastructure, plan formatting, geometry/connectivity, assembly, physical span/contact, load-bearing, and capped-generation outcomes. Avoid selecting the best intermediate design after seeing its physics score.
