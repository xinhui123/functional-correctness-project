# BesiegeField Windows car pilot

Prepared 17 November 2026. This pilot uses the original `car/car_level1` task/scene, allowed parts and compiler with our own Sol generation-and-repair loop. It does not use the authors' agents, Linux loader, SFT or RL. The first adapter is for car tasks; the other families remain future task-specific adapters.

## Observed user-run smoke result

At inspection after the user's question, the saved moving smoke completed at 16:43:42 Singapore time on 17 November. The fixed seven-part fixture passed: five seconds, 46.58 units forward, final 3D displacement 46.61365036124075 and rounded car score 46.6. Starting block survived, no part samples were missing and all 882 expected samples were present. Twelve six-view before/after PNGs and raw/CSV telemetry are archived under `captures/bfsm_9ef91bf304f6`. This is a hand-coded fixture/adapter verification, not a generated-design result. The saved run still has zero API requests and zero generated revisions. Earlier preparation statements below describe what the assistant had verified before the user launched Smoke; the moving smoke gate is now satisfied.

## What is verified

- Nine offline code tests pass: original compiler/BSG/Lua roundtrip, task constraints, complete finite telemetry, metric calculation, selected-image integrity, no duplicate paid retry, returned-response reuse, early stopping and three-repair bound.
- Original car scene loaded visibly in standalone Windows Besiege 1.90, without changing the level XML.
- Lua Scripting and BuildArena Observer are enabled. A seven-part fixed car imported successfully; the loaded embedded Lua exactly matches its prepared BSG.
- Observer v2 verified the exact loaded machine with physics stopped and captured six before views. See `outputs/besiegefield_setup/native_import_check/stopped_verification.json` and the adjacent `bfstopped_...` folder.
- No moving physics test or live model request was launched by the assistant. The free `Smoke` stage is still required before paid `Run`; no success result or end-to-end compatibility claim is made yet.

The current terminal execution preference remains: the user launches and observes free/paid tests. The assistant configured the game and performed stopped-state import/camera checks only.

## Current prepared run

```text
outputs/besiegefield/car_20261117_163545_f8abc6
```

The current pointer is `outputs/besiegefield/latest.json`. This is the prepared source-pinned run. An earlier unused plan was made while setup code was still being verified; it has zero inference and should not be used. Do not run another Plan to resume an existing paid attempt.

The game is in its local LAN Level Editor, with the original car corridor loaded, physics stopped, Lua hidden, side panel closed and speed 100%. The camera can initially show the large corridor wall; this is not a missing vehicle. The observer's engine-rendered views show the imported car independently of the main camera. Camera repositioning is optional while stopped; do not change calibrated UI layout/resolution or touch controls during the runner.

## Commands — run one stage at a time

Open PowerShell:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
$runDir = (Get-Content '.\outputs\besiegefield\latest.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_besiegefield.ps1 -Stage Check -RunDir $runDir
```

First run the **free** moving fixture check:

```powershell
.\code\scripts\run_besiegefield.ps1 -Stage Smoke -RunDir $runDir
```

This automatically loads the exact task scene, imports a newly named seven-part fixture, verifies its Lua, captures six before/after views, simulates five seconds, saves full per-part telemetry and resets physics. It loads no API key and sends no inference. The fixture must produce complete finite telemetry and move forward more than 0.1 units. Expect `SMOKE PASSED`. That result verifies the adapter/fixture, not a model's task performance. If it stops, preserve the console log and reset stopped/Lua-hidden prerequisites before investigating; do not proceed to paid Run.

**Only after `SMOKE PASSED`**, start the model pilot:

```powershell
.\code\scripts\run_besiegefield.ps1 -Stage Run -RunDir $runDir
```

This is the paid stage: one fresh `openai/gpt-6.1-sol` generation, original construction validity checks, physics, then up to **three** repairs. Maximum four model submissions total. All roles are our own single generation/repair policy; no Jev is involved in this first backend pilot. Automatic retries are disabled. Default reasoning is retained, with a 32,768-token completion cap including reasoning and 900-second total HTTP deadline. Every paid request prints a conservative allowance first. The generation-only saved-price allowance was approximately USD 0.364; this is not the price for the complete loop or an enforced dollar cap. Repairs print their own larger image/text allowance.

New plans use the official OpenAI API and read the local `[openai]` key or
`OPENAI_API_KEY`. Older plans retain their recorded OpenRouter route. Requests,
responses, IDs, usage and cost accounting are preserved with credential redaction.
Inspect unresolved requests and retain the same run directory for recovery.

Inspect status after a stage finishes:

```powershell
.\code\scripts\run_besiegefield.ps1 -Stage Status -RunDir $runDir
```

Ctrl+C stops the foreground runner. Do not start other BuildArena/BesiegeField runners concurrently. If a paid call is interrupted, its charge can remain unknown; a saved started marker prevents automatic duplicate inference. A saved physics infrastructure error requires inspection before resume rather than being counted as a failed design.

## Evaluation and repair evidence

- Original-style car score: final starting-block **3D displacement**, rounded to 0.1 units, from initial sample to the five-second endpoint. Save maximum displacement separately as a diagnostic; do not silently substitute it as the score.
- Our pilot stopping target: starting block survives and its **signed +Z displacement reaches 10 units**. This is a configurable target for our loop, not an official BesiegeField binary success definition. Lateral motion or falling alone cannot meet it. Stop immediately once met; otherwise stop after repair three.
- Lua samples every four fixed callbacks, with the initial sample and exact endpoint retained. It tracks every part and records missing parts explicitly. The local clock follows the existing 100-callback/s setup. Incomplete, duplicate, nonfinite or mismatched telemetry stops evaluation as infrastructure failure.
- Repair context includes the original constraints, previous complete construction program, any compiler error, prior measured outcomes, sampled root trajectory and per-part positions/heights/root distances. Root-distance changes are diagnostics, not proof of disconnection.
- Save all six camera views before and after simulation. Upload only **front, top and isometric** for each phase (six images) to the repair call; side views can be blocked by the corridor walls. Hash-check selected images before sending. Timed during views use the existing observer every five seconds for longer car tasks; the five-second pilot has no intermediate checkpoint.
- Invalid construction is retained and repaired using its diagnostic, without inventing screenshots or physics scores. Valid candidates are tested physically. Completed results expose best and final revisions separately.

The source original compiler uses 48 library entries; only parts allowed by this task are provided in its complete single-agent construction prompt. Its original `Reject` string is explicitly rejected rather than treated as a truthy success. The author source remains unchanged; our adapter only adds machine name, Lua instrumentation and reference keys to the compiled BSG.

## Logs and files

| Within the run | Contents |
|---|---|
| `manifest.json`, `system_prompt.txt`, task `.blv` | Full original task fields, source/prompt/scene hashes, model/limits, status/accounting and inspectable prompt |
| `smoke/` | Fixed fixture programs/BSGs and free verification attempts |
| `requests/00` through `requests/03` | Exact model messages, selected-image receipt, responses and HTTP/usage diagnostics |
| `revisions/00` through `revisions/03` | Complete proposed programs, compiled candidates and construction failures in the manifest |
| `captures/<candidate-id>/` | Original raw telemetry, parsed CSV, six-view before/after PNGs, metadata and available during snapshots |
| `physics_evaluation/level_logs/` | Level-loader/loaded-scene screenshots |

Foreground console logs are in `outputs/besiegefield/console_logs`. This folder is gitignored because requests contain local evidence/images; it is still included in the research migration ZIP. Preserve it with the project.

Windows Besiege 1.90 physics and the native Lua timing are an adaptation of the authors' documented Linux runtime. Report game version, sampling/timing and pilot criterion with results; do not claim published-condition reproduction. Extend to other task families only after verifying their object identities, actuators, termination and scoring.
