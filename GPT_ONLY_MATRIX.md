# GPT-only experiments across BuildArena

The campaign uses the existing unified-v3 task prompts and the existing GPT-only repair loop. The selected GPT model generates a fresh complete construction program, the original Python construction/export code runs it, then Besiege tests it. On failure, that same model receives the program, construction/physics evidence and available selected screenshots and returns a repaired complete program. There are at most three repairs after the initial design, stopping immediately on an official pass. Jev is never called. Starting designs do not share repair history or memory.

| Campaign | New settings | Designs per setting | New designs | Maximum initial + repair calls | Historical row |
|---|---|---|---|---|---|
| GPT-6.1 Sol | Lift Lv.1–2; Support Lv.1–3; Transport Lv.1–3 | 5 | 40 | 40 + 120 | Completed GPT-only Lift Lv.3, five designs |
| GPT-5 | All three tasks × all three levels | 5 | 45 | 45 + 135 | None |

The reused Sol condition is labelled `historical_reuse`; it is not tested or charged again. Its five original seeds, all completed revision programs and physics CSV/raw files are pinned by hash. Its old repairs are never injected into the new tasks. New settings use fresh starting responses, not the older one-shot matrix. These are five-sample experiments, not the paper's 64-sample reproduction.

## Level 3 construction-tree campaign

Plan with `-ConstructionTree` for five fresh GPT-6.1 Sol designs each on
Lift, Support, and Transport Level 3. The runner sends the tree contract for
generation and every repair. Its adapter compiles parent attachments and
two-ended connectors into BuildArena builder operations. Lift retains
independent engine and chassis trees with cross-component braces. Support
uses one connected structure. Transport includes the original control binding
and schedule. The original task assets, physics pipeline, and scorers apply.
Repairs use the existing evidence policy, including up to sixteen screenshots.
Both the submitted tree and the compiled program are saved. See the
[construction-tree prompt](code/prompts/buildarena_construction_tree.md).

Open the ignored local file `openai.local.config` and paste the official
platform key as the value of `api_key` under `[openai]`. The separate
`[openrouter]` section supplies Jev credentials in workflows that use Jev.
`OPENAI_API_KEY` and `OPENROUTER_API_KEY`, when set, override their own
sections. `Api-Check` checks OpenAI model access without a generation request.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$driver = '.\code\scripts\buildarena_gpt_matrix.py'
& $py -u -X utf8 $driver plan --construction-tree
$runDir = (Get-Content -Raw '.\outputs\buildarena_observer\gpt_matrix\latest_sol_level3_tree.json' | ConvertFrom-Json).run
& $py -u -X utf8 $driver api-check --run-dir $runDir
& $py -u -X utf8 $driver check --run-dir $runDir
& $py -u -X utf8 $driver run --run-dir $runDir --game-ready
```

Use the already saved run directory to skip Plan. The campaign report gives
cumulative passes at generation and after each of the three possible repairs.
For a same-provider operation-list control, a separate Plan with
`--level3-only` uses the existing operation-list prompt and fresh samples.
The completed historical Sol results used OpenRouter. Comparing directly
against them changes both representation and API route.

## Transport Level 2 construction-tree campaign

Use `plan --transport-level2` for five fresh Transport/medium designs with the
same direct OpenAI Sol repair protocol. The prompt retains the original 50-mass
cargo, outbound northeast goal, and control bindings. This campaign evaluates
one physics run per built revision. Use `latest_sol_transport_l2_tree.json` in
the matrix output folder to find the saved run for `api-check`, `check`, and `run`.

## GPT-5 construction-tree campaign across all nine settings

Use `plan --model openai/gpt-5 --all-levels-tree` for five fresh designs per
task and level. The all-level tree campaign uses one connected tree for Lift
Levels 1 and 2 and the existing two-tree assembly for Lift Level 3. Support and
Transport use one connected tree. Transport includes the control schedule in
the same model response. The run uses direct OpenAI, no Jev, and at most three
repairs per design. Its pointer is `latest_gpt5_all_tree.json`.

## Set up Besiege

1. Open the existing standalone Besiege installation. Keep Lua Scripting and BuildArenaObserver enabled with the installed Observer v2.
2. Enter the Level Editor, with a level visible. Stop physics; hide the Lua panel; close the Level Editor side panel and any dialogs. Set speed to 100% and retain the calibrated fullscreen layout.
3. Run only one campaign/physics terminal at a time. Keep the device awake. Besiege is brought to the foreground automatically. Leave the mouse/keyboard alone during physics and captures.

For a migrated setup, `buildarena.local.json` holds the installed Besiege folder and the measured fullscreen size and click positions. Each new matrix campaign saves a copy for Observer communications and game inputs. This is separate from the API key file.

New matrix campaigns use compact setting directories. On Windows the profiled capture pipeline uses extended paths for copies, metadata, hashing and repair image reads. Windows long-path policy does not need to be enabled.

The runner loads the required support level automatically and uses the existing flat level for Lift/Transport. It imports the correct prepared machine, runs embedded Lua/control inputs, captures evidence and applies the original scorers. No manual switching between task levels is required. Each actual physical test saves six before views, six after views and available timed views. Repairs receive up to sixteen selected original images. When construction fails before physics, logs/tool geometry are used; new photos of an unbuilt structure cannot exist. Earlier valid physical evidence may be used and is labelled with its revision.

## Create campaigns offline

Use these only to create a **new** experiment. Plan writes local files and prints a dated planning allowance; it sends no inference or game inputs. If campaigns have already been prepared, use their saved paths and skip Plan.

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'

.\code\scripts\run_buildarena_gpt_matrix.ps1 -Stage Plan -Model 'openai/gpt-6.1-sol' -ReuseCompletedLiftHard
$solRun = (Get-Content '.\outputs\buildarena_observer\gpt_matrix\latest_sol.json' -Raw | ConvertFrom-Json).run

.\code\scripts\run_buildarena_gpt_matrix.ps1 -Stage Plan -Model 'openai/gpt-5'
$gpt5Run = (Get-Content '.\outputs\buildarena_observer\gpt_matrix\latest_gpt5.json' -Raw | ConvertFrom-Json).run
```

Each setting is run completely before the next, and each design is generated, tested and repaired before the next design starts. The order is Lift Lv.1–3, Support Lv.1–3, Transport Lv.1–3. Reused Lift Lv.3 is skipped.

## Run GPT-6.1 Sol first

```powershell
.\code\scripts\run_buildarena_gpt_matrix.ps1 -Stage Check -RunDir $solRun
.\code\scripts\run_buildarena_gpt_matrix.ps1 -Stage Run -RunDir $solRun
```

Check verifies prompts/source/protocol/imported evidence and pings the Observer. It makes no paid calls and starts no physics. Run prints an API allowance before paid requests; each setting also prints its own allowance. Rates are refreshed from the public model catalog when available. The allowance uses full output/reasoning caps and generous input/image estimates: it is **not an enforced dollar cap or a guaranteed price**. There are no HTTP retries, and passing early reduces usage.

## Run GPT-5 after Sol finishes

Reset the stopped game/panel state if needed, then:

```powershell
.\code\scripts\run_buildarena_gpt_matrix.ps1 -Stage Check -RunDir $gpt5Run
.\code\scripts\run_buildarena_gpt_matrix.ps1 -Stage Run -RunDir $gpt5Run
```

The saved OpenRouter key is loaded only during Run. Model selection controls both fresh generation and every repair; GPT-5 does not use Sol for its repairs.

## Progress, results and recovery

The terminal prints `SETTING x/9`, `DESIGN x/5` and repair progress. Campaign `report.md` is updated at setting boundaries and on a stopped run. A read-only Status command also reads the current design manifests, without writing into active batch reports:

```powershell
.\code\scripts\run_buildarena_gpt_matrix.ps1 -Stage Status -RunDir $solRun
Get-Content (Join-Path $solRun 'report.md')
```

Do not switch away from Besiege during a physical test to issue a status command. Read the saved report after a pause/end or monitor from another device. The live terminal already records progress.

Each campaign retains `campaign.json`, `summary.json`, `report.md` and one `settings` subfolder per new task/level. Each setting contains five design folders with full prompts, generation responses, repairs, construction logs, evidence/selected-image lists, screenshots, raw telemetry and official analysis. Console transcripts are saved under `outputs/buildarena_observer/console_logs/gpt_matrix_*.log`.

Reports show mean final parts, success rate, mean task indicator and mean repairs **per setting**, with the requested five-design denominator. Pending/infrastructure errors are not assigned failure scores. A terminal ungenerated/unbuildable design contributes zero parts/indicator and a failed outcome; `final_physics_scored` exposes which final outcomes were actually measured. Indicators are TWR for Lift Lv.1, maximum height for Lift Lv.2–3, maximum supported load for Support, and maximum displacement for Transport. Different indicators are never pooled into a cross-task mean. Raw official scores remain unchanged.

Ctrl+C stops the foreground runner. After a failure, inspect its saved traceback and reset the game. Rerun **Run with the same RunDir**; completed settings/designs are skipped and stored returned requests are reused. Interrupted physics/preparation and an API submission without a known response require inspection/recovery before resuming: the runner deliberately stops rather than silently starting another paid request or game test. Do not use Plan to resume. An explicit Stop writes durable STOP files into the campaign/new children and leaves historical sources untouched; a later resume then requires deliberate inspection/removal of those STOP files.

All presets retain the existing prompts, camera protocol and original task success rules. This change expands scheduling and reporting; no new scientific success claim is made before experiments run.

## Recovery recorded on 16 November

The first Sol trajectory returned its initial design and first repair, then stopped while saving a level-loader screenshot. Campaign nesting made the PNG filename exceed Windows' traditional 260-character limit. The initial build had failed construction; the returned repair was prepared successfully but had not begun physics.

Screenshot saving now uses a Windows extended-path file handle. Both existing campaigns were migrated to this exact logging-only patch, with old manifests and migration receipts under each campaign's `recovery` folder. Sol's pending revision was restored to `prepared`; its used repair count stays one, all ten initial/repair request artifacts remain byte-identical, and GPT-5 is still unstarted. No inference or physical test was repeated during recovery.

Close the level-load dialog left by the crash with Escape, close any editor side panel, leave physics stopped/Lua hidden, and execute Run with the same saved campaign path. The next step is testing the saved repaired structure. The helper `code/scripts/recover_gpt_matrix_screenshot.py` deliberately refuses unrelated errors, changed candidates or any evidence that physics/capture may already have started; do not use it as a general reset command.

## Interrupted first GPT-5 generation

The first user-launched GPT-5 request on 16 November left `started.json` and its request payload but no response. Later runs correctly refused to submit a duplicate. The protected runner locks were free at recovery time, so no protected original runner was still active. There is no saved provider error or completion response establishing the original request's outcome or charge.

The interrupted first attempt has been archived byte-for-byte as `design_01/initial_generation_attempt_01`, with old accounting/manifests and a receipt under the campaign's `recovery/initial_...` folder. Its billing status remains **unknown**, and reports include it as a missing-cost attempt. The same campaign is prepared for one explicit new generation request when the user next executes Run. This recovery made no model or game calls. It retains five design slots per setting and the three-repair limit, rather than treating missing infrastructure output as a physical failure.

Generation now prints waiting/elapsed messages every fifteen seconds. GPT-5 can take several minutes. Do not interrupt and restart while that request is still running. HTTP calls still have no automatic retry. The maximum campaign attempt count now includes the one archived uncertain attempt, and known reported cost excludes its unknown charge. `recover_gpt_initial.py` is deliberately limited to one audited restart of this first-design interruption, refuses existing responses/children/active runners and cannot silently reset an already retried attempt. Use the existing RunDir, never a new Plan to bypass an unresolved call.

## GPT-5 repair timeout recovered on 17 November

The returned first initial call took 166.14 seconds. Its usage recorded 19,134 output tokens, including 18,176 reasoning tokens, and USD 0.1983275. The program then failed a construction-tool operation, so the first repair had text/geometry evidence and no images. That repair ran from 11:49:42 to 12:56:54 Singapore time before `httpx.ReadTimeout`, approximately 67 minutes. The old `httpx.Timeout(900)` limited inactivity between response chunks, not total wall time. The logs do not identify whether the long delay arose in the provider, gateway or network.

The user explicitly chose to retain the current reasoning setting. No reasoning override, model change, prompt reduction or output-token reduction has been introduced. The new GPT-5 campaign transport reads HTTP response bytes incrementally while preserving the original API `stream:false` payload. It enforces a cancellable **900-second overall deadline**, prints elapsed/received-byte progress every fifteen seconds for generation and repairs, and saves sanitized `http_progress.json`, allowed response headers and `response.partial` diagnostics. Partial output is never executed as a completed response. There are no automatic HTTP retries. This bounds a stalled request; model/provider generation latency can still take minutes.

The already-returned generation and all thirteen request/program files were preserved. The timed-out first repair remains an unknown-cost, consumed request slot, with an explicit infrastructure marker. The next user Run starts **repair 2**, leaving two of the original three request slots. It does not regenerate the first design or replay the hour-long request. Keep this infrastructure loss distinguishable from completed model reviews when comparing models. Both the older interrupted initial charge and this repair charge remain unknown. New known cost stays USD 0.1983275.

The campaign, all nine settings and the existing child received backed-up, exact-hash transport migrations. New GPT-5 campaign plans also pin the transport module and deadline. The original benchmark scorer and game adapters remain unchanged. `recover_gpt_repair_timeout.py` refuses other stages, responses already saved, changed source/candidate hashes and active runners. The prepared campaign still requires the user to launch Run; no inference or physical test was launched during recovery.
