# Before, during and after simulation capture

Implemented 13 November 2026 for the adaptive single-design and fresh-batch runners. Completed experiment artifacts are preserved. No inference or live physics was run for this change.

## Capture schedule

The observer now targets six views every five simulation seconds, strictly before the scored endpoint. It uses the same front/right/back/left/top/isometric cameras as before/after capture.

| Scoring horizon | During checkpoints | During PNGs | Before + during + after PNGs |
|---|---|---|---|
| 30 seconds (Lift Lv.3 and other 30-second tests) | 5, 10, 15, 20, 25 seconds | 30 | 42 |
| 17 seconds (Support) | 5, 10, 15 seconds | 18 | 30 |
| 10 seconds (Lift easy) | 5 seconds | 6 | 18 |

The existing two screen-context images are additional to these engine-rendered view counts. Six views at a checkpoint are rendered synchronously from one scene state. The main camera is not rotated, and during capture does not pause/rewind physics or change controls. PNG rendering/encoding/writing adds wall-clock overhead; identical numerical trajectories are not promised without a live instrumentation comparison.

The clock is observer FixedUpdate ticks / 100, matching the original Lua's nominal 100-tick-per-second convention. Callback ordering and rendering cadence can offset the photographed state from the requested time. Every checkpoint records requested_tick and observer_tick; divide by 100 for seconds. The original Lua horizon, telemetry and scorer are unchanged. Missing checkpoints are recorded as missed instead of duplicating a later frame and labelling it as an earlier state.

## Saved files

Each revision's existing `captures/<revision-ID>/` folder gains:

```text
before_front.png ... before_isometric.png
before.json
during.json
during_000500.json
during_000500_front.png ... during_000500_isometric.png
during_001000.json
during_001000_front.png ... during_001000_isometric.png
... remaining checkpoints ...
after_front.png ... after_isometric.png
after.json
raw_telemetry.txt
```

The six-digit filename number is the requested observer tick: `000500` means the five-second checkpoint. `during.json` lists the planned/completed/error/missed checkpoints, clock and observation timing. Each checkpoint metadata file records machine identity, bounds, camera poses and timestamps. The revision manifest retains hashes, image count and warnings under `during_capture`; reports distinguish before/after views from saved during views. Completed partial series are copied on best-effort cleanup if another stage fails.

Captured image paths are restricted to the current token and planned checkpoint/view set. Repeated collection preserves identical files and refuses to replace different images. Missing or erroneous individual observations are explicit warnings; malformed/mismatched capture metadata is rejected.

## API behavior

Update: [STRATEGY_RERUN.md](STRATEGY_RERUN.md) adds an explicitly separate strategy-v2 route that selects during frames, gives Jev at most two preview sheets and GPT at most four original frames. The twelve-image behavior below remains the legacy policy, not the new strategy rerun.

During images are saved locally. Existing visual repair calls continue attaching only the twelve before/after images, and text calls attach none. The new photos are not silently added to Jev or Sol prompts, so this capture-only change does not increase model image uploads. Including selected during frames in a future repair request is a separate selection/credit decision.

## Activate the updated observer

Observer protocol v2 is required. The source compiled successfully with the existing standalone installation, using the game's bundled assemblies. To update the installed helper, close Besiege first, then run:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\install_buildarena_observer.ps1
```

Restart Besiege and enable BuildArena Observer and Lua Scripting. Return to the stopped Level Editor, Lua hidden, side panel closed, speed 100%, with the calibrated fullscreen layout. A v1 helper is rejected with an upgrade message before the runner arms physics; the fresh-batch preflight occurs before paid generation.

Use a NEW plan for the next experiment because code/observer hashes are pinned. Do not repin or overwrite the completed batch. Creating a new plan is offline; Run is still launched by the user and starts the paid/physics pipeline only when requested.

## Validation boundary

Fourteen new during-capture tests plus the existing thirty-eight adaptive/batch tests pass (52 total). They cover task schedules, actual timestamps, path/machine/time validation, complete and interrupted collection, missing/failed checkpoints, collection before reset, old-observer rejection and unchanged twelve-image API selection. Python syntax checks and the full C# observer build pass. Live during-capture timing, game-validator compatibility of the new binary and rendering overhead await the next user-launched simulation; no live result is claimed by these offline checks.
