# BesiegeField on Windows with online skill accumulation

This campaign uses the 30 complete task entries from BesiegeField commit
08af6eb2b3d6dc843e8589046c0052291c13d268. It schedules five designs per level,
with an initial generation and up to three repairs per design. GPT-6.1 Sol
runs first, followed by `o3-2025-04-16`. Both campaigns use the official
OpenAI API and read `api_key` from the `[openai]` section of
`openai.local.config`.

| Family | Levels |
|---|---|
| Movement | 1–5 |
| Throwing | 1–11 |
| Delivery | 1–4, 8–9 |
| Picking | 1 |
| Jumping | 1 |
| Lifting | 1, 5 |
| Flying | 1–2 |
| Gearing | 0–1 |

Each plan saves the original task text, parts, scoring key, controls, scene
hash, and rendered system prompt. Each evaluation uses the original BLV bytes,
construction-tree compiler and validation logic. Jump 2–5 and Lift 2–4 have
scene files without task entries. Delivery 5–7 have partial entries. Those ten
levels are outside this campaign.

## Windows evaluation

- Apply the published key sequence via Lua at 100 fixed callbacks per second.
  Commands at start occur on tick one. Commands at the same time occupy
  successive ticks in published order, including Picking's V pulse. The
  horizon is the sum of the post-start sleeps and WaitingStop.
- Use the upstream automatic-wheel default if the menu omits it. Preserve
  both fixed gear boards and enforce the two-cog rule from the Gearing L0
  prompt. Jump L1 uses the build origin already provided by the scene.
  Smoke verifies the fixture starts just above the raised platform.
  The Windows construction validator retains its 80-block limit.
- Collect native target and block trajectories from the reloaded scene.
  Bind the published IronOre and Lift payloads to their scene entities.
  Include relevant trigger entities in the wider cameras.
- Apply the released score functions to Windows traces. Movement and
  Delivery/Picking use endpoint displacement. Throwing uses fitted boulder
  range, with terminal separation for the ring-target diagnostic. Lift,
  Jump and Fly record the height diagnostic. Gearing uses its native binary
  win and records target-cog motion separately.
- A native win stops the design. Score-only scenes can use all three
  repairs. Retain the best scored revision and prefer native wins where
  available. For the ring targets, smaller terminal separation is a local
  ordering among otherwise equal native results. The native event may be
  weaker than the prose objective. Windows sampling and control execution
  differ from the authors' Linux backend.
- A repair after physics gets 16 PNGs with camera labels and simulation times.
  It gets six before, four during and six after when two during checkpoints
  are available. With one during checkpoint, it gets seven before, two
  during and seven after. A construction failure gets the compiler error
  and previous program.

## Repair cameras

The `machine-visible-v1` capture profile uses offscreen cameras at each
checkpoint. Close views render the actual machine with scenery and loose
task objects hidden. When separated pieces would make the main assembly too
small, close views frame the surviving root or a large remaining piece.

Each phase also tries a real scene view from overhead or an oblique angle.
The monitor compares frames with and without the machine to check the
visible footprint. It requires at least 80% of the projected machine
pixels and at least 625 visible pixels. If the scene hides too much of the
machine, the frame shows a separate rear oblique close-up. The image
receipt records the angle, capture mode and pixel counts. A phase with no
renderable machine parts records that state in its image metadata.

Use `-Stage Preflight` to check that the stopped Besiege process is running
a monitor that supports this profile. The historical Car Level 1 repair
screenshots were captured using the original monitor angles. Those images
and their request receipts are in the prepared campaign's
`repair_screenshot_audit` and `designs/01_01/requests` directories.

## Skill accumulation

The official GPT-6.1 Sol run starts with eight empty family libraries.
After all 150 Sol designs finish, o3 imports each family's library,
including its skill IDs, versions, and supporting evidence. The o3 run
saves the initial snapshot and continues learning in its own libraries.
Each attempt and model request belongs to the campaign that produced it.

Levels run in ascending order within each family. The BuildArena induction, equivalence/refinement and
selection logic reads BesiegeField attachment trees, measured outcomes,
and actual tree edits. It retrieves skills before generation and repair
and updates the library after a qualifying repair. A qualifying repair
produces a first native win or an improvement of at least 0.1 in the
published continuous score on Movement, Throwing for distance,
Delivery/Picking or Flying. The gain threshold is a local memory criterion.
Each skill retains its source evidence and versions.

The builder is asked to cite skills outside its construction JSON. The
archive distinguishes retrieved IDs, model-reported use and resulting
edits. Malformed skill completions are recorded and the builder can use
the evidence it already has. Request receipts support resuming without a
duplicate model call. An interrupted simulation keeps its traces and
reuses the saved construction on resume.

## Verification

Before the camera update all 30 live fixtures passed, including the corrected
Jump L1 start at 20.95 m above world origin on the 20 m platform. The camera
update adds offline tests for the 16-frame selection and monitor preflight.

## Run from PowerShell

If Besiege still has the old camera monitor, save your editor work and
close the game. Install the built monitor that the two plans pin.

```powershell
Set-Location -LiteralPath 'C:\Users\Sheng Poh\Downloads\functional_correctness_project\research\research'
$solRun = (Get-Content -LiteralPath '.\outputs\bf30\latest.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_besiegefield_online.ps1 -Stage Install-Monitor -RunDir $solRun
```

Open Besiege in the fullscreen LAN Level Editor at 100% speed, with
physics stopped and both Lua Scripting and BesiegeField Monitor enabled.
Close any game dialogs. The plan pins the installation and calibrated
click positions.

```powershell
$ErrorActionPreference = 'Stop'
$solRun = (Get-Content -LiteralPath '.\outputs\bf30\latest.json' -Raw | ConvertFrom-Json).run
$o3Run = (Get-Content -LiteralPath '.\outputs\bf30\latest_o3.json' -Raw | ConvertFrom-Json).run
foreach ($runDir in @($solRun, $o3Run)) {
    .\code\scripts\run_besiegefield_online.ps1 -Stage Preflight -RunDir $runDir
    .\code\scripts\run_besiegefield_online.ps1 -Stage Smoke -RunDir $runDir
    .\code\scripts\run_besiegefield_online.ps1 -Stage Run -RunDir $runDir
}
```

Smoke uses passive fixtures to check level loading, controls, telemetry,
scores, and camera frames. It skips levels with saved passes. API Check
looks up the pinned model using the saved OpenAI key. Run makes the same
access check and requires all 30 fixture passes.

Use Ctrl+C for a foreground stop and resume the same run directory.
Inspect any submitted API call without a definitive saved response before
resuming it. Status reads the run without starting a test.

Plan creates new campaigns. Choose the model with `-Model`. An o3 plan
takes `-SkillsFrom` to pin a specific GPT-6.1 Sol run and defaults to the
latest Sol plan. OpenAI schedules the dated o3 snapshot to shut down on
December 11, 2026. [OpenAI deprecations](https://developers.openai.com/api/docs/deprecations#upcoming-deprecations)

Results are in results.md, results.json, per_design.csv and the manifest.
Skill decisions and evidence are under skills. The plan allocates up to
600 builder calls and 750 skill calls. Its budget field is a full-use
estimate at saved rates. Actual usage and provider costs are recorded
per request.

[Public task source](https://github.com/Godheritage/BesiegeField/blob/08af6eb2b3d6dc843e8589046c0052291c13d268/environments/env_files/level_menus.json)
