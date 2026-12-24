# Reproducing the autonomous BesiegeField pilot

The corrected run is `fa2`. The original `fa1` stopped for a [control mapping correction](controls.md). The [proposal](README.md) predates the implementation. Its [JSON](plan.json) supplies the seeds, scope, schedule and ceilings. The controller checks the plan and pins it with the source code and input digests at launch. See [results](results.md) for the observed numbers and [the controller](../../code/scripts/field_autonomy/controller.py) for execution order.

## Inspect a recorded run

Use the nested research checkout as the working directory in PowerShell. These commands use the project Python environment and do not control the game.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$app = '.\code\scripts\run_field_bound.py'
$reports = '.\reports\field_autonomy_20261223'
& $py -B $app status
& $py -B $app replay
& $py -B "$reports\campaign_report.py" --verify
& $py -B "$reports\decision_bundle.py" verify
```

Use `status` during a run. Run the other three after completion. Replay reconstructs the training sets, updater versions, ordered picks and gates from the ledger. The reporter independently checks the supplied task definition, blueprint, simulated time, telemetry, native events and derived diagnostics for each valid receipt. Absolute paths in the native receipts refer to the original Windows installation. The portable choice replay uses a compressed set of model checkpoints and candidate features with the child labels removed. It works without the game or its capture files.

## Rebuild or resume this version

The corrected driver requires the preserved first-run ledger, source seal, control calibration records and original candidate pools. Its offline command creates a new `outputs/fast/fa2` from them and verifies the reduced launch allowance. Run it once per installation before sealing a new directory. A locked directory can resume or replay directly. Keep all existing directories intact. The initial run used `run_field_autonomy.py prepare`, `offline` and `run`. That original driver uses literal benchmark key names and should not be launched on a mismatched control profile.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$app = '.\code\scripts\run_field_bound.py'
& $py -B -m unittest discover -s .\code\tests -p 'test_field_*.py'
if ($LASTEXITCODE) { throw 'Controller tests failed' }
if (-not (Test-Path -LiteralPath .\outputs\fast\fa2\lock.json)) {
    & $py -B $app offline
    if ($LASTEXITCODE) { throw 'Offline validation failed' }
}
& $py -B -u $app run
```

The live command needs the calibrated interactive Windows desktop, Besiege running with the local observer and field monitor, and an idle game. It checks for a stopped editor and loads the supplied levels. Keep the desktop available while it runs. A file named `STOP` in the experiment directory or its parent blocks subsequent starts. A launch is charged before the start click. If interrupted, first establish that the game is stopped, then rerun the same command. An orphaned start is recovered only from matching evidence or charged as unavailable. A corrupt or mismatched receipt can halt the run for review. Never turn missing physics into a training failure.

After completion, rebuild the physical diagnostics and both evidence archives locally with the following commands.

```powershell
$reports = '.\reports\field_autonomy_20261223'
& $py -B "$reports\campaign_report.py" --verify
if ($LASTEXITCODE) { throw 'Evidence verification failed' }
& $py -B "$reports\diagnostics.py"
& $py -B "$reports\plot_paths.py"
& $py -B "$reports\gear_check.py"
& $py -B "$reports\decision_bundle.py" build
& $py -B "$reports\decision_bundle.py" verify
```

## What changes between stages

* **A** uses hand-written mechanical priors and deterministic exploration. The [generator](../../code/scripts/field_autonomy/designs.py) enumerates carts, cranes, aircraft and gear paths with legal block sockets. No language model proposes repairs.
* **B** ranks children by predicted value from 32 structural features. It fits 16 ridge regressions on bootstrap samples of whole parent groups. Training begins with fresh observations. Earlier work excludes duplicates and solved levels and provides offline checks.
* **C** predicts the value change for a parent, a proposed edit and the measured parent trajectory. A second ranking substitutes another trace. The training target is one for a win and 0.85 times bounded diagnostic progress otherwise. The latter is a heuristic.
* **D** combines the C prediction with an upper confidence score for the edit, conditioned on the parent observations. Across development groups every fourth scheduled selection is assigned to a seeded exploration draw. The ordering of the selected physical trials is randomized reproducibly.
* **E** fits the same grouped regression procedure to the outcomes of eight proposed changes to the updater on development folds. The knobs are regularization, outcome weighting, exploration and the mixture of repair and bandit predictions. The second proposal uses the first proposal as its starting rule. A disabled control measures dependence on the first change. Proposals are compared with the original rule and direct tuning. A second-generation proposal can be tested as a diagnostic even if the first one failed to qualify.

Only complete, eligible A–D groups train the models. E1, E2 and the final audit use predetermined alternatives shared by all policies. All policies rank those alternatives before child measurements. Qualification requires positive conservative net native wins over each required control, no family loss, changes in decisions, sufficient coverage and unique proposals. Generation two also requires acceptance of generation one and a changed nomination under the disabled control. A tie retains the incumbent. The first native win retires the setting immediately, which can leave some comparisons unresolved.

## Scope of inference

The six levels are familiar. These are fresh groups within previously studied tasks. Fixed grammars, the heuristic progress labels, digest-based duplicate checks and template-blocked inner folds do not eliminate all structural similarity. Groups sample a finite neighborhood. Some settings can exhaust the available gear placements before E. Neither a proof of optimality nor a generalization claim on new levels follows from this pilot. A fresh game launch can vary even when a recorded decision is fully reproducible.
