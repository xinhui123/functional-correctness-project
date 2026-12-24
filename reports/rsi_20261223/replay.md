# Reproducing the comparison

This is a local research pilot with frozen scoring rules. It tests how small search programs learn to order machines from measurements. None of the commands below calls a generative model. The main [protocol](protocol.md), [rule enumeration](capacity_protocol.md), [voting comparison](vote_protocol.md) and [flight confirmation](confirmation_protocol.md) have different evidentiary roles.

## Offline verification of the existing run

Use the nested research checkout on the measurement computer. The stored receipts refer to the original Windows installation and absolute capture paths. Keep the overnight reference data in place. Use the exact Python environment that shipped with this checkout.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MPLCONFIGDIR = Join-Path $env:TEMP 'ba-audit-mpl'

& $py -B -m unittest discover -s code/tests -p 'test_recursive*.py'
& $py -B -m unittest discover -s code/tests -p 'test_rsi*.py'
& $py -B -m unittest discover -s code/tests -p 'test_besiegefield_rsi*.py'

& $py -B -u code/scripts/recursive_audit.py
& $py -B -u code/scripts/recursive_capacity.py report
& $py -B -u code/scripts/recursive_vote.py report
& $py -B -u code/scripts/recursive_confirm.py report
& $py -B -u code/scripts/recursive_similarity.py
& $py -B -u code/scripts/recursive_package.py
```

Stop on a nonzero exit code. These commands regenerate derived reporting files only. The initial report entry point failed before reading any deployment labels because it referenced an archive import that was local to the sealing function. The audit entry point verifies the original reporting file against the voting manifest and supplies that same archive function from recursive_trials.py. The locked code, rankers, scores and input files are unchanged. The audit reconstructs the raw Lift CSV, reruns the BuildArena analyzer, rechecks the recorded scene and cannon strengths, verifies the supplied Delivery level file hashes, and reruns the BesiegeField outcome analysis. It replays the nominal and disabled proposals from the historical evidence, the calibration decisions and all 720 complete orderings across five groupings, two domains, nine methods and eight test pools. Local timestamps and checksums detect accidental changes within this checkout. They are not an external preregistration service.

## Recorded collection sequence

The comparison data live in [rsitest](../../outputs/fast/rsitest). The launchers are resumable on unlaunched machines and refuse a partial receipt. A fresh physical replication would need a separate checkout or separate output roots with empty experiment folders. Preserve the existing locks. The primary and secondary commitments intentionally refuse to run over measured targets.

| Stage | Script under code/scripts and arguments | Inputs and outputs |
|---|---|---|
| Build | recursive_trials.py plan delivery 0 12, then plan lift 0 12 | Twelve pools of eight per domain |
| Develop | recursive_lineage.py | Two proposed edits per archived grouping and qualification logs |
| Calibrate Delivery | recursive_trials.py run delivery 0 4 | 32 trials in released editor levels |
| Seal contract | recursive_experiment.py seal | Code, inputs, historical evidence and primary protocol |
| Acquire | recursive_experiment.py delivery | Locked rankers and all Delivery orders |
| Calibrate Lift | recursive_trials.py run lift 0 4 | 32 Barren Expanse flights |
| Acquire | recursive_experiment.py lift | Locked rankers and all Lift orders |
| Freeze diagnostics | recursive_capacity.py seal | All 216 rules per benchmark and twelve ranker predictions |
| Release | recursive_experiment.py release | Links the two primary decisions to the same contract |
| Deploy Lift | recursive_trials.py run lift 4 12 | 64 tests |
| Separate supplementary study | recursive_vote.py seal | Added after calibration during Lift block 4, restricted to still-unmeasured blocks 6–11 |
| Repeat Lift | recursive_confirm.py plan, then run | Five new flights each on the best shared L2 and L3 picks |
| Deploy Delivery | recursive_trials.py run delivery 4 12 | 64 tests |

The compact table lists dependencies. Planning and archive work overlapped calibration. The authoritative timestamps are in [contract.json](../../outputs/fast/rsitest/contract.json), [release.json](../../outputs/fast/rsitest/release.json), [capacity.json](../../outputs/fast/rsitest/capacity.json), [vote/commit.json](../../outputs/fast/rsitest/vote/commit.json), the receipts and the [progress log](../../outputs/fast/rsitest/progress.txt). A separate new replication can seal the voting comparison even before the first Lift deployment.

## Reading the traces

A line beginning with “Starting” is the entry into a loader. The launch time inside the matching receipt is the physics start. During calibration the direct switch from the editor to Barren Expanse yielded an unresponsive machine loader. The observer confirmed that the session was stopped and clean. After a normal restart the title screen initially had no responding observer. Entering an empty editor initialized the installed observers. Returning via the main menu allowed the standard benchmark switch to load Barren Expanse cleanly. The first Lift candidate remained prepared until the verified import. No measurements were dropped to resolve this. The subsequent switch back to Delivery used the benchmark runner.

For each measurement, [trials.csv](trials.csv) links the original receipt, prepared blueprint and raw digest. For each test pool, [deployment.csv](deployment.csv) lists the chosen slots at each budget. The baseline uses the initial graph, M1 and M2 use its research copies, and the disabled control substitutes the earlier operation when nominating the second copy. All are fitted from the same calibration records.

## Limits of the split

Each layout has a distinct signature under the benchmark-specific generation checks. [similarity.csv](similarity.csv) additionally checks the exported block poses against the earlier Lift and Delivery archive. The secondary comparison matches blocks of the same type using minimum squared distance on centered positions, two orientation axes and connector vectors. The pose score mixes units and serves only to pick the nearest example with the same inventory. Maximum center shift is then measured in game units for that assignment. No global rotation was optimized. This cannot exclude near copies, common templates, or reuse of mechanical knowledge.
