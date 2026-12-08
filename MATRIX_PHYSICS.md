# Run the saved matrix yourself in Besiege

The saved batch is `oneshot_matrix_20261105_1453ddf44b`: 90 requested designs, 63 complete exports and 27 retained construction/generation failures. **Evaluation is complete:** all 63 exports scored, zero pending/infrastructure errors. GPT-5 passed 4/45 attempts; GPT-6.1 Sol passed 19/45. The final uninterrupted command evaluated the last 60 candidates in 36 min 35 s, ending 5 November at 18:55:48 Singapore time. See [the audited result table and timing ledger](outputs/buildarena/oneshot_matrix_20261105_1453ddf44b/physics_evaluation/final_summary.md). The historical operating/recovery instructions below are retained; repeating Run skips completed tests. No replacement generation or further simulation is needed for this batch.

## State-save fix after the first batch, 5 November

The run stopped after `g5_support_hard_03` because Windows denied replacement of `evaluation.json` during a second save that only added wall-clock timing. Its physical result had already been saved. All three scored designs remain evaluated; this was a local wrapper file-write failure, not missing telemetry or a failed simulation. The exact lock/denial owner is unknown. The writer now uses unique temporary files, flushes each complete JSON snapshot and retries PermissionError up to 12 times with bounded backoff. Persistent failure preserves both the previous destination and the complete pending snapshot. These are file-save retries only, with no repeated physics or API requests. Timing is now included with the scored result, eliminating that redundant post-score write. Simulation and logging procedures are unchanged by this fix.

Twenty matrix tests pass, including fault-injected transient/permanent denial and an actual Windows reader handle that temporarily blocks replacement. A real report save preserved all three recorded results and telemetry. Resume using the same `-Stage Run -Environment all` command; no Retry flag is needed for this incident because no record is interrupted. Completed results will be skipped.

## Foreground and import fix, 5 November

Run the command from PowerShell and wait: **Besiege is brought forward automatically after three seconds**. Manual Alt+Tab is only a fallback if Windows explicitly blocks automatic activation and the runner asks for it. The earlier instruction requiring Alt+Tab every time was incorrect; the original startup focus helper was already present.

The new wrapper had introduced an immediate-abort focus guard and zero-duration PyAutoGUI mouse clicks. The user's 16:58 run loaded the level but its saved pre-simulation screenshot still showed the default starting block; no candidate Lua log was available. The wrapper now attempts bounded automatic foreground recovery, restores upstream's cursor-settle/50 ms held clicks, uses the earlier name-entry waits/clear step, and compares the mod's actual `LuaRoot/main.lua` with the prepared candidate before starting physics. A failed import stops before simulation with loader/name screenshots. Source inspection and actual screen import verified that the Lua file changes on machine loading; the stopped bridge's full Lua matches the frozen BSG. No new physical experiment was launched by the assistant.

Seventeen matrix regression tests and eight existing focus-helper tests pass. Full capture/scoring still needs your single-design retry. Keep the game available and leave input alone while running; brief foreground loss is recovered automatically when Windows allows it. The mouse-corner failsafe remains active and is checked before focus recovery.

Your execution preference is saved in `MODE.md`: you launch and observe experiments in your terminal; the assistant may still use the screen to set up Besiege, switch levels and calibrate controls when necessary. This runner stays attached to your terminal. It creates no scheduled task, detached job or background service.

## Automatic level switching, added 5 November

Level switching is now optional automation. The actual loader path was checked on screen by loading Support/soft and the flat level, then restoring Support/hard without starting physics. Thirteen offline tests cover the runner, including level-loader actions and grouping across all environments. A complete automatic multi-environment physics batch remains to be validated by your run.

Start with stopped physics, Lua hidden, **Level Editor side panel closed**, 100% speed and no dialogs. These are the same calibrated fullscreen controls. To load a level only, without testing a design:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Load-Level -RunDir $runDir -Environment support_medium
```

To load the correct level automatically and retry the currently interrupted single-design pilot:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment support_hard -Id g5_support_hard_01 -LoadLevel -Retry
```

The supplied earlier log shows **foreground focus was lost** after starting the test; the former guard stopped input and preserved it as interrupted. Repeating a normal command then refused that interrupted record until `-Retry` was supplied. The revised runner automatically recovers focus before input when possible. This is not evidence that the bridge failed.

After the pilot reaches `DONE`, run all remaining environments with one user-launched command:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment all
```

This automatically groups pending designs in Support/hard → Support/soft → Support/medium → flat (Lift and Transport), loads each required local level, closes the editor panel and tests its candidates. Completed records are skipped; it stops on any capture/infrastructure error. `-Environment all` implies automatic level loading. For just one group, add `-LoadLevel` to its existing Run command. The manual level-switching instructions below remain supported when neither option is used.

The automatic loader saves dialog/loaded-scene screenshots in `physics_evaluation/level_logs`. It uses calibrated coordinates and the frozen `.blv` files; it cannot recognize arbitrary moved UI layouts or automatically infer a wrong scene from screenshots. Do not move the level-editor panel or change scaling/resolution during the run.

## 1. Set the terminal location

Use a normal PowerShell window, at the same privilege level as Besiege. Conda `(base)` is fine: the wrapper explicitly selects BuildArena's existing virtual-environment Python. You do not need to activate another environment, enter an API key or install dependencies again.

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
$runDir = 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\outputs\buildarena\oneshot_matrix_20261105_1453ddf44b'

.\code\scripts\test_buildarena_matrix.ps1 -Stage Prepare -RunDir $runDir
.\code\scripts\test_buildarena_matrix.ps1 -Stage Status -RunDir $runDir
```

Prepare reuses the frozen evaluation, verifies/copies the prepared BSG files to the standalone game's `Besiege_Data\SavedMachines`, and installs missing level files into `Besiege_Data\CustomLevels`. Existing identical files are preserved; a different existing file is refused rather than overwritten. It does not control the game. No Steam installation is needed.

Expected initial status: 63 `prepared` records and 27 `construction_failed` records. The earlier interrupted preview did not produce a scored CSV and does not count as a completed test.

If PowerShell explicitly blocks scripts by execution policy, run the same wrapper through a process-local invocation, for example:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\code\scripts\test_buildarena_matrix.ps1 -Stage Status -RunDir $runDir
```

This does not persistently change the machine's execution policy. Use the ordinary commands unless this specific error occurs.

## 2. Prepare Besiege before every Run command

1. Open your existing standalone Besiege installation. In **MODS**, ensure **Lua Scripting Mod** is ON. The mod is already installed; do not reinstall it or paste Lua manually.
2. Load the environment required by the command. For the first test, keep/load **support_hard** in Level Editor. To change environments, return to Level Editor's level loader, choose **Local Items**, then load the `.blv` level listed below. Use the **level loader**, not the top toolbar's saved-machine loader. If currently testing/playing a level inside Level Editor, return to editing before using its level loader.
3. Enter the level's machine-building/test view. Simulation must be **stopped**: the upper-left control shows a triangle, not a square. If the earlier preview is still loaded, stopping resets it; the runner loads the saved candidate afresh.
4. Set speed to **100%**. Keep normal gravity, infinite ammo OFF and invincibility/unbreakable mode OFF. The prepared levels use these settings. Enable **Free Build Mode** so there are no red out-of-bounds stripes. Do not modify the level terrain or machine.
5. Click empty viewport space. If the Lua panel or Log is visible, press **Ctrl+L once** to hide it. If both are already hidden, leave them hidden. Ctrl+L controls visibility; the BSG carries its own Lua program, loaded automatically by the installed mod.
6. Close all menus, machine/level loaders and dialogs. Keep the game **fullscreen on the primary monitor**, with the same resolution/scaling/UI layout and Lua window position used in earlier successful tests. The saved coordinates were calibrated at 1707×1067 logical screenshot pixels. The runner scales those fractions to the screen; it does not recalibrate a different aspect ratio or moved panel.
7. Return to PowerShell and run one command. After a **three-second countdown, Besiege is brought forward automatically**. Leave the mouse and keyboard alone until that command finishes. Use Alt+Tab only if an explicit Windows-blocked-activation message asks for it. The runner automatically recovers brief focus loss before sending more input; it stops if recovery cannot be verified.

The matching level files are:

| Tests | Load this local level | Expected scene | Run environment |
|---|---|---|---|
| Support Lv.1 | `support_soft.blv` | Two platforms, 5-unit gap | `support_soft` |
| Support Lv.2 | `support_medium.blv` | Two platforms, 10-unit gap | `support_medium` |
| Support Lv.3 | `support_hard.blv` | Two platforms, 20-unit gap | `support_hard` |
| All Transport and Lift levels | `matrix_flat.blv` | Empty flat ground, no bridge platforms | `flat` |

Files are in `C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333\Besiege_Data\CustomLevels`. If newly copied levels are absent from the loader, close/reopen the loader or restart Besiege. `matrix_flat` uses the supplied level's normal-gravity settings with its two platform objects removed. Do not run Transport or Lift on a Support platform level.

Without `-LoadLevel` or `-Environment all`, the runner trusts your selected environment and you change levels manually between groups. With automatic loading, it types the mapped local level name through the observed loader path and saves screenshots; it does not perform semantic visual scene verification.

## 3. First run one design

With **support_hard** loaded and all prerequisites above satisfied:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment support_hard -Id g5_support_hard_01
```

The runner loads `mx11d8524a_sim`, shows Lua, starts physics and waits for a complete **17 seconds of simulation-time telemetry**. This may take longer in wall-clock time on a large machine. It then copies the complete trace, stops physics, hides Lua, checks every tracked stream and calls the original Support scorer.

The new buffered logger intentionally displays no incremental position rows during the test. After the fixed horizon, one log entry contains the full 25 Hz trace with `MATRIX_BEGIN` and `MATRIX_END` markers. Only the top few lines may be visible in the short text box; selection/copy should include the entire entry. The former interactive preview showed the beginning of that buffer but did not verify a complete clipboard capture. **This single-design command is the live end-to-end check for the new logger.** Offline parser/resume/locking tests have passed; the full batch has not been physically validated yet.

Terminal output should end with a line similar to this (values depend on actual physics):

```text
TEST 1/1: g5_support_hard_01 DONE pass=<True or False> ballast_max_weight_at_threshold=<measured value>
Finished selected group. You can now use Besiege and the terminal.
```

`pass=False` with `DONE` is a **valid measured design failure**. An exception, missing end marker, timeout or `telemetry_error` is an **unscored infrastructure error**. If the single-design test errors, inspect its log and fix that before starting the remaining groups. It makes no new model calls and does not spend API credit.

## 4. Finish each group, changing the level yourself

After the first test succeeds in capturing/scoring, keep **support_hard** loaded:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment support_hard
```

This tests both models' remaining Lv.3 bridges: nine if the pilot was scored. A valid failed bridge is complete and is skipped too.

Load **support_soft**, reset the prerequisites, then run:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment support_soft
```

Load **support_medium**, reset the prerequisites, then run:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment support_medium
```

Load **matrix_flat**, reset the prerequisites, then test Transport:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment flat -Task transport
```

Keep **matrix_flat**, reset the prerequisites, then test Lift:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment flat -Task lift
```

Run these commands **one at a time**, after changing/confirming the level. Do not paste the entire sequence to run unattended: level switching is manual. Each environment includes both models by default; optional `-Model g5` or `-Model sol` narrows it. `-Limit 1` tests just the next pending design in that selection. Construction failures have no complete candidate to test and are never loaded as partial machines.

| Group | Complete exported designs | Scored physics duration/design |
|---|---:|---:|
| Support hard | 10 including pilot | 17 s |
| Support soft | 10 | 17 s |
| Support medium | 10 | 17 s |
| Transport on flat | 12 | 30 s |
| Lift on flat | 21 | 10 s easy; 30 s medium/hard |

There are about 22 minutes of configured physics across 63 designs, plus loading, clipboard capture and scoring. Allow roughly 40–60 minutes overall and longer if physics runs slowly. Each command prints selected design IDs, `TEST i/n`, wall time, completion and measured result. There is one UI worker; do not launch multiple game runners.

## 5. Status, results and logs

After a group finishes:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Status -RunDir $runDir
.\code\scripts\test_buildarena_matrix.ps1 -Stage Report -RunDir $runDir
Get-Content (Join-Path $runDir 'physics_evaluation\results.md')
```

Final expected counts are **63 evaluated + 27 construction_failed**, with zero pending/running/infrastructure errors. Reports use all five requested attempts per setting for success rates and indicator means; construction failures contribute unsuccessful/zero-indicator outcomes without inventing a physics trace. Mean parts is explicitly conditional on completed exports. Missing telemetry is never converted to a failed design.

Evidence is under `$runDir\physics_evaluation\`:

- `evaluation.json`: authoritative per-design state, original scorer output, telemetry coverage and source/prepared hashes.
- `results.md` and `results.csv`: model/task/level summaries and progress.
- `console_logs\physics_Run_*.log`: full visible terminal logs, including tracebacks.
- `game_logs\<design-id>\<attempt-timestamp>\`: loader/name, before/after, telemetry-waiting and timeout screenshots plus complete/partial candidate clipboard text when available. Earlier attempts may have files directly in the design directory; these are retained.
- `raw\<design-id>_NN.txt`: preserved captured telemetry and analysis log.
- `active_runner.json`: terminal PID and selected records; OS lock prevents overlapping runners.
- Each record's `simulation_dir`: original prepared machine, block map, trajectory CSV and `analysis.json`. Paths point to short directories in `baseline\BuildArena\datacache` to avoid Windows path limits.

You may view an already-open terminal without clicking it while Besiege keeps focus. During an active run the runner may bring the game back to the foreground automatically; prefer checking Status between groups.

## 6. Interrupt, resume and diagnose

To interrupt urgently, move the mouse to the **upper-left screen corner** to trigger PyAutoGUI's failsafe before focus recovery. The in-progress test remains unscored and may need manually stopping in Besiege after the runner exits. Ctrl+C works in the launching terminal when it owns focus, but automatic foreground recovery may bring the game back first; the corner failsafe is the reliable immediate stop. **Escape is not the terminal runner's stop key**; in Besiege it can open a menu and invalidate the test. Completed records remain saved.

Before resuming: manually stop physics if needed, click empty space, hide Lua, close dialogs and confirm the correct level. Repeating a normal Run command skips already evaluated designs. If an interrupted/error record blocks the selection, explicitly include `-Retry` after reviewing its log:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Run -RunDir $runDir -Environment support_hard -Id g5_support_hard_01 -Retry
```

`-Retry` allows an incomplete UI/capture test to be rerun; it never reruns an already scored `pass=False` result and never regenerates a design. If a valid CSV already exists after a scorer error, the runner refuses to replace it. Recover from the saved clipboard with the offline capture command instead:

```powershell
# Replace the two placeholders with the actual design ID and its saved raw file.
.\baseline\BuildArena\.venv\Scripts\python.exe -X utf8 .\code\scripts\evaluate_one_shot_matrix.py capture --run-dir $runDir --id '<DESIGN_ID>' --environment support_hard --clipboard-file '<FULL_PATH_TO_SAVED_COMPLETE_CLIPBOARD.txt>'
```

Use `matrix_flat` for the capture command's environment when recovering Transport/Lift. This command only parses/scores saved data; it does not touch the game or API.

There is also a stop marker for automation/external monitoring:

```powershell
.\code\scripts\test_buildarena_matrix.ps1 -Stage Stop -RunDir $runDir
.\code\scripts\test_buildarena_matrix.ps1 -Stage Clear-Stop -RunDir $runDir
```

Stop prevents subsequent designs from starting; Clear-Stop removes that marker without starting anything. Failed foreground recovery can separately interrupt the current design as described above.

Common issues:

- **Window activation blocked:** Alt+Tab to Besiege when prompted; automatic focus has a bounded manual fallback.
- **Out of bounds/red stripes:** stop; turn Free Build Mode ON, confirm matching level, then retry that unscored test.
- **Wrong clicks/load dialog stays open:** stop; restore the calibrated fullscreen layout and panel positions. Do not keep repeating a batch with a bad calibration.
- **Lua error or missing markers:** stop the batch and preserve the console log plus game screenshot. Seeing a structure fall does not establish that telemetry captured correctly.
- **Bridge collapses with valid telemetry and `DONE pass=False`:** the run worked; retain the measured failure and continue.

The physical model and scores still come from the original task-specific BuildArena preprocessing/scoring. The foreground runner omits upstream's end-of-test Delete/Confirm UI cleanup and opens the next machine directly. Logging buffers the original 25 Hz samples through the fixed horizon, uses .01-second timestamps and freezes its Lua callback after that horizon; construction, mass ramp and control schedules inside the scored horizon are unchanged. Lift's four tracked blocks, where applicable, were selected once with a recorded seed and remain fixed for retries. The local standalone game version differs from the paper, so these are local one-shot results, not a claim of identical published-condition reproduction.
