# Adaptive GPT-6.1 Sol + Jev pilot

> Prompt update: NEW plans now use [buildarena-unified-v3](code/prompts/oneshot_v3/README.md), retaining all engineering checks while removing standalone report output. Create a new Plan under the changed source pins. Archived run prompts/results and the current no-abandon/sixteen-image policy are unchanged.


> Prompt update, 2026-11-13: newly planned generation/repair workflows use `buildarena-unified-v2`. Existing saved runs keep their original prompts; plans pinned to older runner hashes need a new Plan. See [all nine prompt templates and audit](code/prompts/oneshot_v2/README.md).


Implemented 12 November 2026 as a separate workflow. The original one-shot runner, frozen 90-attempt results, upstream construction methods and scorers are preserved.

For five fresh starting designs generated and physically tested sequentially, see [ADAPTIVE_BATCH.md](ADAPTIVE_BATCH.md). The commands below describe the earlier reused-seed pilot, not fresh generation.

## Pilot scope

- One reused failed Sol Lift Lv.3 seed: `sol_lift_hard_01` (16 parts). No new initial generation charge.
- Up to **three review rounds**, each containing one Jev decision and at most one Sol repair call. The third repair is physically tested, then the workflow stops. It also stops earlier on an official pass or Jev abandonment.
- At most **four physics evaluations**: the reused initial design plus three repaired revisions. Invalid model output consumes its review; it does not create an extra physics test.
- Jev chooses `REPAIR_TEXT`, `REPAIR_VISUAL`, or `ABANDON`. It receives the task, structured program summary (full small programs), construction errors, original analysis, coverage, history and image availability. Screenshot references are not represented as images Jev has seen.
- When visual repair is requested, Python automatically reads all 12 saved camera images, labels their tested revision/phase/view, base64-encodes them, and attaches them to the same Sol call that diagnoses and returns the repair. Text repair does not upload images.
- Sol returns a complete declarative construction program with targeted repair notes. The original compiler validates it; no generated Python is executed. Lift/hard retains separate engine/chassis construction and actual cross-component braces.

These are adaptive revisions of one instance, not independent samples. Task adapters support existing Transport/Support/Lift settings, but generalization and held-out transfer are not established by this pilot. `experience_records.json` exports scoped observed cases for later reuse; no RAG, automatic rule promotion or model-weight updates are claimed.

## Observer and screenshots

`BuildArena Observer` is a small local mod installed beside Lua Scripting. It uses Besiege's supported ModIO sandbox and Unity JSON, compiled against the game's bundled .NET 2.0/3.5 assemblies. It does not alter the original Lua mod or weaken game security.

The observer is inactive until the runner arms a unique candidate marker. It renders six 768×768 game-engine views: front, right, back, left, top and isometric. It does not rotate the user's main camera. Camera poses, bounds and timestamps accompany each image.

Before physics, it renders the loaded structure. After the original buffered Lua publishes its complete scoring-horizon telemetry, it freezes the scene, saves the raw rows, and renders the six final views. LateUpdate scheduling can place the images a few engine ticks after the horizon; the original score uses only the unchanged 25 Hz CSV through its prescribed horizon. Images do not replace scoring and cannot reveal every hidden/internal detail.

The runner copies only the current capture token's outputs from the observer's ModIO sandbox to the experiment directory, then resets the simulation and releases the freeze. It does not require periodic clipboard copying or showing the Lua log. The earlier baseline runner remains available with its original behavior.

Update 13 November: observer v2 also saves six-view **during** captures every five simulation seconds before the endpoint. A 30-second test targets 5/10/15/20/25 seconds, adding 30 saved images. Their requested/observed ticks, metadata and warnings are kept alongside the existing sets. Visual API calls still attach only twelve before/after images. Close Besiege and reinstall the updated helper before creating a new plan; see [DURING_SCREENSHOTS.md](DURING_SCREENSHOTS.md) for activation and timing qualifications.

## Run from PowerShell

Keep Besiege fullscreen on the calibrated primary monitor. Enter the **Level Editor** with its local level loader available. Simulation must be stopped, Lua hidden, editor side panel closed, speed 100%, and no dialogs. Both Lua Scripting Mod and BuildArena Observer must be ON. The runner automatically loads the original flat test environment and brings Besiege forward; Alt+Tab is unnecessary.

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
```

The assistant prepares a run and leaves its path in `outputs\buildarena_observer\latest.json`. Select that existing run rather than making a second plan:

```powershell
$runDir = (Get-Content '.\outputs\buildarena_observer\latest.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_buildarena_adaptive.ps1 -Stage Check -RunDir $runDir
```

First verify physics/capture without spending API credit:

```powershell
.\code\scripts\run_buildarena_adaptive.ps1 -Stage Physics -RunDir $runDir
```

This tests the seed, saves the complete pre/post view sets, runs the original scorer, and stops before Jev. It does not load an API key. If it finishes with `physics_ready_for_review`, start the paid adaptive stage:

```powershell
.\code\scripts\run_buildarena_adaptive.ps1 -Stage Run -RunDir $runDir
```

Run resumes from the saved seed evaluation rather than testing it again. It uses the saved OpenRouter key from the ignored local config. It prints a cost estimate before inference and logs provider usage/cost after every response. The initial offline planning allowance is approximately USD 2.285 for the full three-round visual-repair worst-case scenario, not a billing guarantee or dollar cap; public rates are refreshed when available. There are hard request and round caps, with no automatic HTTP retries.

Do not use the mouse/keyboard while the foreground physics stage controls Besiege. Model reasoning happens in this visible terminal process; no detached job is launched.

## Monitor and stop

The first user-launched Physics run on 13 November completed all captures but hit a wrapper import-path error during scoring. The scorer import now runs inside the original BuildArena directory. Its saved 3,750 rows (0.04–30.00 seconds, five streams) and twelve views were recovered offline: initial design `pass=False`, maximum height 5.09 and elevation change -2.51. The same prepared run is now `physics_ready_for_review`; do not repeat Physics or create another Plan. Run resumes directly at Jev review.

If scoring fails after a future complete capture, the offline-only recovery command is:

```powershell
.\code\scripts\run_buildarena_adaptive.ps1 -Stage Analyze -RunDir $runDir
```

Analyze requires complete saved views, matching telemetry and unchanged source pins; it never starts Besiege or calls models. It preserves a different existing CSV. The 13 November code-pin update and pre-recovery manifest are audited under `recovery/scorer_cwd_20261113/`; general source changes still require review.

```powershell
.\code\scripts\run_buildarena_adaptive.ps1 -Stage Status -RunDir $runDir
```

Use Ctrl+C in the running terminal, or from a second terminal:

```powershell
.\code\scripts\run_buildarena_adaptive.ps1 -Stage Stop -RunDir $runDir
```

An already-submitted API request may still be billed. STOP prevents later requests/tests. The runner will not resend an HTTP request with an unresolved saved intent, or rerun an interrupted physics attempt over existing evidence. Inspect artifacts before recovery. A new Plan is a different run, not a repair/resume command.

## Artifacts

Inside `$runDir`:

- `report.md`: per-revision parts, pass/fail, task indicator, image count and reported API costs.
- `manifest.json`: current state, three-round counter, source/code hashes and request accounting.
- `events.jsonl`: timestamped construction, inference and physics events.
- `requests/review_XX_jev/`: complete text evidence, actual bounded decision/probabilities and usage.
- `requests/review_XX_sol/`: exact prompt/image payload, raw response, usage and change record.
- `revisions/rXX/`: program, construction/assembly traces, original and instrumented Lua, errors and analysis.
- `captures/<test-ID>/`: 12 engine-rendered images, before/after camera metadata, screen context and complete raw telemetry.
- `experience_records.json`: portable scoped observations, not validated general rules.

Prepared machine JSON/BSG and the original-format scored CSV are kept in a separate, uniquely named `baseline/BuildArena/datacache/*_sol-adapt_*` project, with absolute paths and hashes in the manifest. No prior candidate is overwritten. Compiled helpers and adaptive runtime artifacts are Git-ignored; credentials remain in the already ignored config and are never written to requests or manifests.

## Preparing another task later

After this pilot, a different saved exported failed Sol candidate can be selected without task-specific changes to the loop:

```powershell
.\code\scripts\run_buildarena_adaptive.ps1 -Stage Plan -SourceId sol_transport_medium_01 -MaxRounds 3
```

The selected ID must exist and have a valid prior failed evaluation. This example is a command shape, not an assertion that that particular ID exported. Always inspect the resulting plan before Run. Use separate development/held-out tasks when evaluating transferable improvement.

## Reinstalling the observer

Only needed if absent or its source changes. Close Besiege before replacing a loaded DLL:

```powershell
.\code\scripts\install_buildarena_observer.ps1
```

The installer preserves a different previous helper binary under `outputs\observer_backups`, and does not overwrite LuaScripting. Restart Besiege, verify both mods ON, and return to the Level Editor. Do not change mod security settings to bypass validation errors.

## Validation boundaries

57 targeted offline tests passed (20 adaptive tests plus 37 existing runner/configuration tests). They exercise stopping, early passes, abandonment, API attempt caps, uncertain-request resume, image attachment, versioning and sandbox-output copying. The initial saved seed is rebuilt using original geometry checks.

The installed observer passed a live stopped-state check on 12 November: all six 768×768 PNGs and their camera metadata were saved for `ad438d6cr0_sim`; front/top/isometric images were visually inspected. The prepared run is `outputs/buildarena_observer/runs/lift_hard_20261112_202818_d5e0`, with evidence under `setup_check/`. Besiege was left stopped on `matrix_flat`, speed 100%, with Lua and the editor side panel hidden.

No paid inference or physics evaluation was launched during setup. The subsequent user-launched Physics stage verified live post-horizon capture and scoring after the import-path fix described above. Four additional recovery/import regression tests passed (24 adaptive tests total). Paid provider compatibility and repair effectiveness remain outcomes of the user-launched Run stage.
