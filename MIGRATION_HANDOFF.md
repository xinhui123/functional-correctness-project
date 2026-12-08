# BuildArena handoff — 17 November 2026

Read `WINDOWS_MIGRATION.md` for backup and restoration. This note preserves working context; authoritative results remain in saved manifests and raw evidence.

## User preferences and execution

- Windows, standalone Besiege 1.90; Steam cannot be installed. Local API-based generation through OpenRouter.
- User launches and monitors experiments in foreground PowerShell. Provide commands; do not launch inference, physical batches or detached jobs without a later explicit instruction.
- Print estimated API cost before paid inference. No automatic paid retries. Preserve interrupted requests and unknown billing.
- Research aim: fast, economical inference-time construction/repair and eventually transferable self-improvement. Within-design improvement exists; held-out transfer/RSI has not been established.
- Follow `AGENTS.md`, `MODE.md`, latest `LOGS` and `Discussion.md`. Mode is expert; full published-condition reproduction remains frozen. Do not reopen it or trigger research-goal finalization just for migration.

## Original locations

- Workspace: `C:\Users\dujw\Desktop\functional_correctness_project\research`.
- Actual research root: nested `research` beneath that workspace, containing `code`, `baseline`, `outputs`, `LOGS` and root reports.
- Game: `C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333`.
- Keys: research root `openai.local.config`, gitignored; do not print contents.
- Python: baseline `.venv`, Python 3.12.14, old interpreter supplied by Codex. Recreate on the new laptop.
- Chat: local-host thread `01a158cb-71ec-7cf1-9052-79581d61dc0a`, title Reproduce results with Build Arena.

## Workflow

One-shot generation uses combined/adapted BuildArena prompts: structured program JSON → original construction/assembly operations → BSG XML → Besiege physics → original task scorers. Prompt source `code/scripts/one_shot_prompts.py`, rendered/audited prompts `code/prompts/oneshot_v3`.

Adaptive versions add up to three repair rounds, stopping early on pass. GPT-only control repairs directly; Jev versions route repair/inspection strategy. Initial and repaired candidates, API payloads/responses/usage, deterministic errors, score outputs and multi-view before/after/during screenshots are logged. No shared learned memory has yet demonstrated transfer.

Core entry points: `run_buildarena_gpt_matrix.ps1`, `buildarena_gpt_matrix.py`, `buildarena_adaptive_batch.py`, `buildarena_adaptive.py`, `strategy_workflow.py`, `strategy_evidence.py`, `adaptive_game.py`. Observer source: `code/observer`. Game runtime mods: LuaScripting and BuildArenaObserver. Both installed mods and custom levels must migrate.

## Main experiments and reports

| Saved run/report | Meaning |
|---|---|
| `outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d` | Finished Sol GPT-only campaign: 40 fresh designs across 8 settings, 21/40 initial → 32/40 final passes. 80 API calls, reported USD 8.190058. Includes five reused historical Lift/hard outcomes for nine-setting reporting. |
| `outputs/buildarena_observer/strategy_reruns/lift_hard_gpt_only_20261113_185926_ba76` | Historical matched-start GPT-only Lift/hard control: 4/5 final passes. Combined Sol reporting is 36/45; those five starts were reused, not newly generated. |
| `outputs/buildarena_observer/gpt_matrix/gpt5_20261116_115408_6df5` | GPT-5 all-nine-setting campaign, 45 slots. Saved preparation snapshot: first Lift/soft design marked running, four pending; all other 40 pending. Saved state alone does not prove a live process. Inspect current logs/locks before action. |
| `GPT_ONLY_MATRIX.md`, `GPT_ONLY_COMPARISON.md`, `SUPPORT_RESULTS.md` | Campaign setup, matched Jev comparison, original/one-shot Support physics and token/cost comparisons. |
| `outputs/buildarena/oneshot_matrix_20261105_1453ddf44b` | Earlier 90-design Sol/GPT-5 one-shot matrix; preserves 27 construction failures and 63 physics-scored exports. |
| `outputs/progress_update_20261116/deliverables/BuildArena_Progress_Update.pptx` | Boss progress slides with source/audit materials retained alongside them. |

GPT-only Sol fresh-setting outcomes: Lift L1/L2 and Support L1/L2/L3 each 5/5; Transport L1 4/5, L2 0/5, L3 3/5. Historical Lift L3 is 4/5. These are small samples, not the paper's n=64 reproduction. Current paired Lift/hard control was GPT-only 4/5 versus Jev 2/5; Jev benefit has not been demonstrated.

## Current GPT-5 recovery context

Before the latest saved running marker, initial generation returned in 166.14 seconds, USD 0.1983275, and failed deterministic construction at a twist operation. An earlier interrupted initial request and first repair timeout have unknown billing. First repair ran about 67 minutes without a returned response. Recovery preserved all evidence and consumed repair slot one; the planned resume starts repair two with two slots left. Check current saved files before assuming that earlier recovery state is still current.

`bounded_openrouter.py` now enforces a cancellable 900-second total request deadline, prints progress every 15 seconds and preserves sanitized HTTP diagnostics/partial data. GPT-5 reasoning was deliberately retained unchanged at the user's request. Do not force low reasoning to fix latency. No automatic HTTP retry. `test_gpt5_hello.py` provides an independent one-request paid connectivity test with a smaller default token/time allowance. No real connectivity claim was made by its mocked tests.

## Evaluation caveats

- Support indicator: original maximum supported ballast load; Lift L1: effective thrust-to-weight measure, upper levels: maximum height; Transport: maximum horizontal cargo displacement.
- Original Transport L2/L3 share the displacement >10 pass rule plus initial-height guard. Neither enforces exact arrival, return navigation or full cargo retention. L3's bigger cargo is fixed by the original task simulator, not chosen by GPT.
- The transport `one_piece` statistic is not reliable proof of breakup. Structural/geometry screenshots and telemetry are evidence; unsupported causal claims should remain hypotheses.
- Preserve failed deterministic exports and infrastructure failures separately from scored physical failures. Source/evidence hashes and absolute paths are part of provenance.

## First action on the new laptop

New user scope on 17 November: add BesiegeField **task assets only** to our own method on Windows; do not reproduce the authors' workflows or install SFT/RL. See `BESIEGEFIELD_TASKS.md` and `BESIEGEFIELD_PILOT.md`. Official checkout `baseline/BesiegeField` is at `08af6eb2b3d6dc843e8589046c0052291c13d268`; catalogue and 33 byte-identical staged `.blv` files are in `outputs/besiegefield_setup`. The initial car adapter is implemented, nine offline tests pass, and scene loading/fixture import/six stopped-state views are verified. Moving physics and paid inference remain user-launched: Smoke then Run on `outputs/besiegefield/car_20261117_163545_f8abc6`, also pointed to by `outputs/besiegefield/latest.json`. Other task families remain pending. The downloaded author plugin is inspection-only, not installed. Original BuildArena implementation/results remain unchanged.

Validate the backup and Python/game paths, then restore/calibrate the runtime on a working copy. Keep completed histories immutable. Audit relocation of the paused GPT-5 campaign before a user-launched resume; do not blanket-replace JSON paths, repin hashes or issue a new paid generation to bypass unresolved state. Use the readable conversation snapshot and private cold Codex archive if this original chat is unavailable.
