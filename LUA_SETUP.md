# Standalone Lua Scripting Mod: installed and tested

## Installed package

- Author source: https://github.com/ilyshk4/luamod
- Commit: `4ad0b42f053c69faf9f453405a2df83ed53c4cb7`
- Mod manifest version: **1.1.9**.
- Destination: `C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333\Besiege_Data\Mods\LuaScripting`.
- Structure: `Mod.xml` and `Main.dll` directly inside LuaScripting, with Resources and other package folders alongside them. It is not installed under Managed or under the separate project source directory.
- All 37 files were verified against the author's checkout after copying. Provenance and individual hashes: `outputs/buildarena/lua_probe/install_manifest.json`.
- No Steam installation or login was used. The anonymous Python downloader was installed in an isolated helper environment, but was not needed once the author's repository was found.

The bundled game documentation confirms local mods belong under `Besiege_Data/Mods`, and a mod root contains `Mod.xml`. The author repository is separate from the documentation-only `luamod-wiki` repository; earlier notes that no standalone package was located are superseded by this finding.

## Verified in the game

1. Restarted standalone Besiege 1.90-25333.
2. Opened MODS and observed Lua Scripting Mod by ilyshk4 set to ON.
3. Entered an empty level editor; Ctrl+L opened the Lua panel with Open LuaRoot Folder.
4. Generated `buildarena_lua_check.bsg` using the original BuildArena `Machine.to_file` exporter, with tracking enabled on both diagnostic blocks. Copied only this new diagnostic BSG to SavedMachines.
5. Loaded the BSG through the game's local machine loader. The embedded Lua loaded without manual script pasting.
6. Showed the Lua panel and started simulation. The Log window appeared with numeric position rows for ID_1 and ID_2.
7. Stopped simulation, clicked the log text, selected all, and copied. Saved the verified game clipboard text to workspace output.
8. Ran BuildArena's original `save_to_csv` and `clean_simulation_csv`. The resulting 301 valid rows include 150 for ID_1 and 151 for ID_2; successive timestamps for each block differ by 0.04 seconds, verifying **25 Hz** logging. The mod retains approximately 300 recent log entries, so the stopped sample contains the final roughly six seconds rather than the entire run.

Results: `outputs/buildarena/lua_probe/verification.json` and `simulation_log_buildarena_lua_check.csv` in the same folder. These are installation diagnostics, not benchmark successes.

## Repeat the check yourself

The diagnostic is currently loaded in the level editor and simulation is stopped.

1. Click an empty part of the viewport, then press Ctrl+L to show the Lua panel. Clicking empty space matters after editing/selecting log text, because keyboard focus can prevent the hotkey from reaching the game.
2. Click the triangle at the upper left to start simulation.
3. Confirm that a Log window appears and new rows contain two block IDs and numeric positions, for example `time, ID_1, x, y, z`.
4. Click the square at the upper left to stop simulation.
5. Click inside the Log text, press Ctrl+A and Ctrl+C. Pasting into a text editor should show comma-separated numeric rows rather than Lua error messages.
6. Click empty viewport space and press Ctrl+L to hide both Lua windows before starting any BuildArena automation.

If Ctrl+L does nothing, first return focus to empty viewport space. If the mod is absent from MODS, verify the folder nesting and restart. If the panel opens but the diagnostic produces an error instead of rows, preserve the exact error before changing any game or mod files.

## UI calibration saved

`baseline/BuildArena/config.py` now contains positions measured in the current fullscreen layout. The screenshot coordinate space is 1707x1067 logical pixels at screen origin (0,0); fractional coordinates preserve the corresponding screen ratios. Main toolbar buttons are near y=91 rather than the upstream defaults near the screen's top edge.

Targets measured: load dialog, name field, load confirmation, place on ground, Lua log text, empty viewport, start/stop, delete-machine button, and its confirmation. The load, start/stop, ground, log-selection, and empty-space actions were exercised. The delete confirmation dialog was opened to locate the target, then cancelled; the final destructive click was not exercised.

Keep the game fullscreen on the same monitor, at the same resolution and scaling. Keep the Lua panel in its present position. A layout change requires recalibration with `script.find_coords`. Machine outputs now default to the verified standalone SavedMachines directory.

## What this does and does not establish

Verified: local mod loading, panel hotkey, upstream BSG import, embedded Lua execution, reference lookup for two blocks, 25 Hz position output, clipboard capture, and upstream CSV cleanup.

Still to test: powered-block key emulation, water-cannon heating, changing ballast mass, task-specific preprocessing/analysis, and the complete unattended simulation loop. Transport and Lift also need the intended sandbox selected; Support needs its matching custom level. The author package is 1.1.9, and the installed game is 1.90; exact historical equivalence to the paper's Steam game 1.75/mod environment is not established.
