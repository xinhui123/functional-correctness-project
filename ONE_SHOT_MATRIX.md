# One shot generation across all BuildArena settings

Current authorized batch: **90 independent designs**. Models `openai/gpt-5` and `openai/gpt-6.1-sol`; tasks Transport, Support and Lift; levels soft/easy, medium and hard; five designs per model/task/level.

Run directory: `outputs/buildarena/oneshot_matrix_20261105_1453ddf44b`.
Initial Python PID: **37340**. Launched through this chat's command session; no detached service or Windows scheduled task was created.

The estimate printed before generation was **USD 37.39706250**: GPT-5 17.38088750 and Sol 20.0161750. This assumes full output caps and conservative input allowances; it is a planning estimate rather than an enforced dollar cap. The checked key allowance was USD 58.193777. No retry or model repair request is sent automatically. Each response is capped at 32768 completion tokens including reasoning. Four network requests can run concurrently; original geometry execution is serial to avoid shared-state/logging conflicts.

## Completed batch

The batch finished all 90 responses in **46.44 minutes**. **63 structures exported; 27 generation/construction failures are retained** (three generation-format/control-contract errors and 24 construction failures). GPT-5 exported 29/45 at reported USD 6.28848425; Sol exported 34/45 at USD 2.8878370; total USD **9.17632125**. No physical tests or model repair calls were run. The original source hashes, all planned request prompts, 90 unique provider responses, native XML/part counts and export copies passed the final audit.

Final outputs are `generation_summary.md/csv`, `per_design_generation.csv`, `structure_index.csv`, `final_audit.json`, native files in `exports/` and full evidence in `designs/`. A ZIP of the complete saved batch is adjacent to the run folder, `oneshot_matrix_20261105_1453ddf44b.zip`. The original generator process has exited. The monitoring and stop commands below are retained as operating instructions for future runs; no new run is started by status/report commands.

## Physics evaluation handoff, 5 November

Completion update, checked 6 November: all 63 exported candidates have valid scored physical tests; 27 generation/construction failures retained; no pending/error records. GPT-5 passed 4/45 attempts and Sol 19/45. The final 60-design command ran 18:19:13–18:55:48 Singapore time (36 min 35 s); all recorded evaluation commands total about 40 min 06 s excluding user gaps. [Final table and runtime audit](outputs/buildarena/oneshot_matrix_20261105_1453ddf44b/physics_evaluation/final_summary.md) includes the paper-style level layout and per-setting counts. The original handoff state below is historical.

All 63 exports have been prepared using the original task-specific preprocessors; 27 construction failures remain in the 90-attempt denominator. A Support/hard interactive preview ran, but telemetry copying was interrupted, so zero physical results have been scored for this matrix. See [MATRIX_PHYSICS.md](MATRIX_PHYSICS.md) for the user-launched PowerShell runner, initial single-design check, manual environment switching, group commands, logs and resume instructions. No inference is needed for evaluation. User preference: future experiments are launched by the user in a visible terminal rather than by the assistant.

## Monitor and stop

In another PowerShell terminal:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
$runDir = 'C:\Users\dujw\Desktop\functional_correctness_project\research\research\outputs\buildarena\oneshot_matrix_20261105_1453ddf44b'

# Current model/task/level counts and reported costs; no model calls.
.\baseline\BuildArena\.venv\Scripts\python.exe -X utf8 .\code\scripts\buildarena_one_shot_matrix.py status --run-dir $runDir

# Follow the live console. Ctrl+C stops following the log, not the generator.
Get-Content (Join-Path $runDir 'console.log') -Tail 20 -Wait

# Stop submitting new requests; already active requests finish and are saved.
.\baseline\BuildArena\.venv\Scripts\python.exe -X utf8 .\code\scripts\buildarena_one_shot_matrix.py stop --run-dir $runDir
```

Do not launch a second `run` command while the listed PID is active. A STOP marker intentionally prevents further submission. The runner refuses to repeat unresolved previous requests automatically; recover their saved responses or inspect their billing before any manual retry decision. A rate-limit, account or network error halts new submissions and drains already active requests. A construction/parse failure is retained as that design's one-shot outcome; remaining independent designs continue.

## Prompt and execution conditions

Each prompt contains the exact selected task from upstream `levels.yaml`, original Planner, Drafter, Draft Reviewer, Builder and Guidance role text from `prompt.yaml`, original geometry method signatures/docstrings, and a deterministic JSON output contract. Transport additionally includes the original Controller prompt and returns its controls in the same response. No agent conversation or simulation feedback is used.

Single-machine designs use the previously tested operation-list executor and unchanged BuildArena geometry methods, with collision checks enabled. Direction aliases are deterministically resolved to original faces. Support Lv.2/3 uses one connected structure, which is within the allowed maximum of three. The full response has a 2000-operation guard instead of the original per-agent conversation ceiling.

Lift/hard **does not flatten the two-substructure requirement**: the response contains independent `engine` and `chassis` programs plus assembly operations. These are built separately and joined through the original `Assembly` API with model-selected transforms and cross-component braces. No adapter chooses placement or adds reinforcement.

Transport includes validated `control_config` and `control_sequence` in its one response. They use original block actions, valid keys and a schedule within the 30-second test window. A `control_1.json` file is saved for the original Transport simulator. Unlike the original task prompt's up-to-three control trials, this generation condition contains one schedule and no feedback optimization.

These are combined-prompt one-shot conditions, not a reproduction of the paper's multi-agent workflow. Models receive the same prompt for a given task/level; temperature and reasoning settings are omitted so provider defaults apply. Original prompts/code and runner hashes are recorded. No RSI is included.

## Saved evidence

- `manifest.json`: authoritative job states, model/task/level, parts, usage, cost, API timings, source hashes and artifact paths.
- `progress.md` / `progress.csv`: current counts for all 18 conditions. Exported means construction completed, not physical success.
- `console.log`: submission and completion messages, with the initial cost estimate.
- `prompts/<task>_<level>/`: exact original task, combined prompt and extracted source role prompts.
- `designs/<model>_<task>_<level>_<sample>/`: request body without authorization headers, raw provider response, visible response, parsed design, execution result, operation/construction logs, errors when applicable and per-job metadata.
- Transport designs also contain `control_1.json` and control execution logs.
- Lift/hard designs contain independent component execution records plus assembly logs.
- BSG and original operation-history JSON files are saved in the per-condition project under `baseline/BuildArena/datacache/`; exact paths are in job metadata. Partial builds are retained separately and are not completed candidates.

This command only generates and exports structures. It does not copy files into the game installation, control Besiege or claim physical success. Subsequent physics evaluation must retain every requested design, including construction failures, in the denominator.

## Reproduce planning

```powershell
.\baseline\BuildArena\.venv\Scripts\python.exe -u -X utf8 .\code\scripts\buildarena_one_shot_matrix.py plan --samples 5 --workers 4 --max-tokens 32768
```

`plan` reads the public model catalog and creates a new directory, but makes no inference request and loads no API key. Running that new plan is a separate paid batch. Preserve the current run rather than creating replacement designs to improve its results.
