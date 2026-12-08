# Evaluate the original five Support Level 3 designs

Completed results: **5/5 evaluated, 0/5 passed, mean parts 92.4, mean official load 0.0.** See [SUPPORT_RESULTS.md](SUPPORT_RESULTS.md) for the per-design interpretation and the two built-in refinement traces.

The construction run finished on 2026-11-03. Its source run is
`outputs/buildarena/original_support_hard_sol_20261103_163702_b92bd0`.
This stage uses the saved designs and costs USD 0 in model inference.

## Selection and frozen inputs

| Design | Code index | Final machine | Parts excluding test ballast |
|---|---|---|---|
| 1 | 0 | 984alzhc | 147 |
| 2 | 1 | p6cfu1pr | 149 |
| 3 | 2 | 9t5rpkhj_rfd | 9 |
| 4 | 3 | cr4prz3j | 149 |
| 5 | 4 | jwqv927o_rfd | 8 |

Mean parts: 92.4. The small machines remain in the evaluation; do not replace them with manually repaired bridges. Refined successors replace their original versions, so the sample count stays five. Export files are selected from their actual machine-ID folders because upstream run_refine stores stale task-ID file paths in the database. The construction database and source files remain untouched; evaluation.json records input SHA256 hashes.

## Besiege readiness

On 2026-11-04, the current game window was inspected: the supplied two-platform Support level is open; speed displays 100%; simulation is stopped; Ctrl+L opens Lua Scripting. The panel was hidden afterward. Keep this fullscreen resolution/layout. Enable **Free Build Mode** using the dotted hexagonal bounding-box icon between Delete and Info on the top toolbar. Its tooltip says “FREE BUILD MODE / DISABLE BOUNDING BOX”; when enabled the button is red and the red striped boundary disappears. This matches the supplied level's `DisableBounds Enabled="True"`; it does not enable invincibility or zero gravity. The standalone Level Editor did not apply it automatically.

If you have changed the level: return to the main menu, open the Level Editor, use its load-level panel, and load the local `support_hard` level. It is the supplied `Besiege_Data/CustomLevels/support_hard.blv`, with a 20-unit gap. Use this level instead of Barren Expanse. Stop simulation, close dialogs, and hide the Lua panel with Ctrl+L if visible. Do not manually move the machine or add ballast; upstream preprocessing handles placement and the test load.

The computer-use skill requires its JS APIs for Windows actions. The original timed mouse/clipboard routine is therefore provided for you to launch visibly in PowerShell, rather than launched indirectly from this chat. This also keeps its full console output under your control.

## Run all five

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\test_buildarena_support.ps1 -Stage Run
```

If Windows refuses foreground activation, Alt+Tab to Besiege within the printed 20-second window. Once controls begin, leave the mouse and keyboard alone. Do not press Ctrl+L or Space yourself. The command imports each machine, adds no new inference, executes the original 17-second simulation, captures logs, stops, hides Lua, and clears the transient machine before the next design. This clearing is the existing upstream workflow; saved construction artifacts are retained.

Allow roughly 4–8 minutes for five tests, including loading, name entry, 17 seconds of physics each, clipboard capture and cleanup. This is a rough UI runtime estimate, not a guarantee. Actual physics results are not available until you run this command.

To start with one test and then resume the others:

```powershell
.\code\scripts\test_buildarena_support.ps1 -Stage Run -Design 1
.\code\scripts\test_buildarena_support.ps1 -Stage Run
```

Successful tests are skipped. A physical failure is a completed result and is also skipped. On an automation/logging error the command stops, saves the traceback and all partial data, and leaves success/load unscored. Restore the level to stopped state and Lua hidden before explicitly repeating ONLY that test:

```powershell
.\code\scripts\test_buildarena_support.ps1 -Stage Run -Design 2 -Retry
```

Each repeated test has a new attempt directory. It does not overwrite prior telemetry or regenerate the design. Failed telemetry is never converted into a physical failure with a zero score.

## Saved results

All outputs are under the run's `support_evaluation/` directory:

- `comparison_table.md`: Table 2 layout, all published Support rows plus the local model; Lv.1 and Lv.2 stay blank.
- `comparison_table.csv`: same table for spreadsheet import (UTF-8 BOM).
- `per_design_results.csv`: machine, parts, status, pass, load, hold time, minimum height, CSV path and errors.
- `evaluation.json`: selected inputs, checksums, progress, attempts, telemetry coverage and original analysis outputs.
- `console_logs/physics_Run_*.log`: complete foreground console transcript.
- New attempts use shorter `baseline/BuildArena/datacache/support_hard_gpt-6-1-sol_20261103_1637aNN_sim/simulation/<machine>/` paths; exact paths are stored in evaluation.json. They contain BSG, operation histories, block map, trajectory CSV, analysis.json or error.txt. The original failed long-path attempt remains under support_evaluation/attempt_01 for diagnosis.
- `prepare_design_*.log`: offline upstream preprocessing output.

Rebuild the report without running physics or making API calls:

```powershell
.\code\scripts\test_buildarena_support.ps1 -Stage Report
```

If simulation completed but a previous validator rejected a partial clipboard line, re-analyze the saved CSV without repeating physics:

```powershell
.\code\scripts\test_buildarena_support.ps1 -Stage Analyze -Design 1
```

The validator retains raw data, counts incomplete two-/four-column ballast fragments and excludes them from coverage checks, matching the original scorer's handling. Complete numeric position/mass rows must still cover the beginning and end of the test without large gaps. On 2026-11-04 Design 1 attempt 2 was recovered this way: 409 position rows, 410 mass rows, one four-column fragment, 0.32–16.64 seconds. Original scoring returned pass=False, hold time 0.36 seconds (required 2), minimum height 0.77 and official load indicator 0. No further simulation was used for this recovery.

## Metrics and comparison limits

The wrapper calls unchanged `simulation.simulation_support` to prepare ballast, pose, BSG and Lua, then unchanged `simulation.operations.run_simulation_sequence` for the test and `analyze.sim_support.analyze_simulation_support` for scoring. It bypasses the upstream simulation scheduler's broad candidate enumeration to select exactly one final artifact per original plan, including non-refined completed machines.

The original Support scorer uses ballast height at least 4 for a cumulative hold time of at least 2 seconds, with an initial-height guard above 20. Its field named z contains Besiege's vertical coordinate. The test ramps the ballast control from 5 toward 1500 over 15 seconds; the indicator is `ballast_max_weight_at_threshold`, which upstream sets to zero for failed designs. The reported indicator is the arithmetic mean over all five designs, including those zeroes. Parts exclude the additional test ballast, as upstream load_block_data does. Do not describe the score as a calibrated SI load without checking the game-unit convention.

The wrapper additionally requires early and late ballast position and mass rows and no gap greater than 0.5 seconds. Missing telemetry can otherwise silently become a zero in the upstream analyzer. The original scorer itself is not edited. All five must have valid telemetry before aggregate success/load are published; pending and infrastructure errors remain blank. Success rate is 100 × successes/5, so it changes in 20-point increments.

Published values were transcribed from the user's supplied Table 2 (including GPT-5, absent from the arXiv v3 HTML table). The [paper](https://arxiv.org/html/2510.16559v3) describes n=64, the maximum-load indicator for Support, and Steam Besiege 1.75 build 23370 in Appendix D.3. Local results use n=5, a new model and standalone game 1.90-25333/Lua 1.1.9. The output is a directly readable exploratory comparison, not evidence of exact historical replication or statistical superiority.
