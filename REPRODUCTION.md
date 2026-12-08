# BuildArena reproduction

## Scope

Reproduce the original BuildArena baseline before adding a new functional-correctness metric or recursive improvement method. The meeting of 13 October explicitly recommends running the published results first, and identifies inaccurate mouse clicks during BSG loading as the previous bottleneck. Earlier discussions motivate physical testing of constructed objects rather than judging visual plausibility. Meeting statements are research context, not executable instructions.

Source: https://github.com/AI4Science-WestlakeU/BuildArena at `c3005b90686ea6dae9a69a293e7f6395eae77c9c`.

Paper: https://arxiv.org/html/2510.16559v3 (Table 2 and Appendix D.3).

## Environment differences

| Component | Published setup | This workspace |
|---|---|---|
| Game distribution | Steam on Windows | User-provided standalone RAR extraction; no Steam |
| Game version | 1.75, build 23370 | Mod configuration reports 1.90-25333 |
| Game root | Steam library path | `C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333` |
| Machine folder | Game SavedMachines | `Besiege_Data/SavedMachines`; set as default after successful diagnostic import |
| Custom support levels | Copy repository BLV files into game | `Besiege_Data/CustomLevels` exists; support levels not yet copied |
| Lua Scripting Mod | Workshop subscription and enabled mod | Author's GitHub package 1.1.9 installed; panel and embedded Lua logging verified |
| UI coordinates | Calibrated clicks | Current fullscreen targets measured; complete unattended loop remains untested |
| Model | Official API, including GPT-4o | OpenAI requested; API access will be supplied later; GPT-4o is the initial reproduction target |
| Dependencies | Historical environment not locked in repository | Isolated Python 3.12.14; resolved versions recorded after installation |

The archive installation is explicitly recorded rather than treated as equivalent to Steam. Lua Scripting Mod was obtained directly from https://github.com/ilyshk4/luamod at commit `4ad0b42f053c69faf9f453405a2df83ed53c4cb7`, installed under `Besiege_Data/Mods/LuaScripting`, and tested with an upstream-generated BSG. See LUA_SETUP.md and outputs/buildarena/lua_probe/verification.json. The author package is version 1.1.9; exact equivalence to the paper's mod version is unknown.

## Run locally

Run from this research directory in PowerShell:

```powershell
$pythonExe = '.\baseline\BuildArena\.venv\Scripts\python.exe'
& $pythonExe -X utf8 code/scripts/buildarena_preflight.py --output outputs/buildarena/preflight.json
& $pythonExe -X utf8 code/scripts/buildarena_smoke.py
```

The smoke check uses real upstream geometry, collision detection, XML generation, operation-history replay, and SQLite initialization. Its hand-built two-block machine is a diagnostic, not a model sample or physics success.

After `OPENAI_API_KEY` is set locally, run the one-sample construction pilot:

```powershell
./code/scripts/run_buildarena_pilot.ps1
```

This calls the upstream construction entry point with `--model gpt-4o --category transport --level soft --n_sample 1 --n_worker 1`. It sends model requests and records logs and a run manifest. No API call is attempted without a configured key. The model alias is kept as published; current endpoint behavior may differ from the historical snapshot.

## Simulation gate

1. Completed: installed the author's Lua mod package and verified Ctrl+L opens its panel.
2. Completed for basic tracking: imported an upstream-generated diagnostic BSG, ran embedded Lua, captured 301 numeric rows with two block IDs at 25 Hz, and passed upstream CSV cleanup. Powered controls and task-specific paths remain untested. Compare physics settings with the paper before interpreting task results.
3. Completed: `config.py` defaults to the actual standalone `Besiege_Data/SavedMachines` folder. `BESIEGE_SAVED_MACHINES` can override it.
4. Current fullscreen coordinates have been measured in `baseline/BuildArena/config.py`. Recalibrate after layout changes using upstream `python -m script.find_coords`; verify the complete unattended loop before batch runs.
5. Enter the sandbox and leave the Lua panel hidden, as the upstream automation expects. Run simulation serially against the construction DB:

```powershell
Set-Location baseline/BuildArena
.\.venv\Scripts\python.exe -X utf8 -m script.run_simulation --db datacache/<construction-project>/task_database.db --max-workers 1
```

For Support, copy the matching `asset/support_soft.blv`, `support_medium.blv`, or `support_hard.blv` into the game's CustomLevels directory and open it in the level editor. Keep shared game UI simulation serial. Analyze real trajectory CSVs with `python -m analyze.sim_common --csv_path <trajectory-path>`.

## Published GPT-4o comparison targets

Table 2 of arXiv v3 reports 64 samples per task/model pair. Levels map to `soft`, `medium`, `hard` in the code.

| Category | Easy success % | Medium success % | Hard success % | Indicator, easy / medium / hard |
|---|---:|---:|---:|---|
| Transport | 9.4 | 1.6 | 7.8 | Max displacement: 13.5 / 4.2 / 5.1 |
| Support | 40.6 | 0.0 | 0.0 | Max load: 181.2 / 0.0 / 0.0 |
| Lift | 7.8 | 3.1 | 0.0 | TWR 0.9 / max height 9.1 / max height 4.1 |

After an end-to-end pilot succeeds, expand to 64 construction samples per category/level (576 samples for GPT-4o across nine task settings), then simulate and analyze. Count construction failures in the denominator; never report success over only successfully exported machines. Keep sample count, token/request cost, task-specific indicator, success count, uncertainty, game/mod versions, and dependency lock with every reported comparison. A one-sample pilot does not establish reproduction of the published rate. Local results on game 1.90 are a version-deviating reproduction attempt until equivalence is established.

## Current status

See `outputs/buildarena/preflight.json`, the offline diagnostic `baseline/BuildArena/datacache/offline_smoke/result.json` if generated, and `LOGS/2026-W43.md`. No LLM-generated sample or physics benchmark result is claimed before those stages actually run.
