# Overnight experiment protocol

All measurements in this directory are local development results. The user authorized unattended game runs for this session. No paid model was invoked. The goal is to improve functional performance and determine which changes to the search help at a fixed launch budget. There is no blind benchmark split in these results.

[Live BuildArena and Movement results](status.md) · [Trial ledger](trials.csv) · [Other BesiegeField trials](field.csv) · [Original study plan](../search_plan_20261222/roadmap.md)

## Separate sources of evidence

* The earlier user-run [nine-setting replay](../all1_20261222/README.md) measures previously chosen machines. Treat it as an engineering reference. Exclude old editor flights from Barren Expanse training.
* Phase 0 tests the equipment. The first flight tracker, 63, was picked for visibility. Tracker 17 checks sensitivity on the same machines. Neither is a blind validation. The Support checks have two charged, unconfirmed starts. Preserve the original receipts when a fresh diagnostic succeeds.
* Use tracker 20261222 on every new BuildArena discovery arm. Uniform proposals use seed 90337 independently. Compute the score through the original analyzer. Retain peak height, pass, and the analyzer's flag separately. A flagged pass is ineligible. Missing telemetry is missing. No retest can silently replace an attempt.
* The official Transport statistic is maximum displacement. Also report the additional route check using 2 m tolerance at the destination and, for L3, at the subsequent return. Record actual scene triggers separately from BesiegeField's feedback metrics. Lower terminal separation is better on targeted throwing.
* The Windows game is 1.90-25333. Differences in releases and capture plumbing limit comparison with historical paper results. A local result on a specific input cannot establish state of the art. Compare like summaries and distinguish a launch budget from a count of designs or final revisions.

## Experiment groups

| Directory under outputs/fast | Question | Treatment |
|---|---|---|
| sky1, sky17, r1, cars | Do the same designs behave as expected? | Flight visibility, two bridges and two cars across four roads |
| n1 | Does hand ranking help on the original design grid? | u uniform, r original, eight starts per arm per setting |
| n2 | Does broader geometry or a changed ordering help? | u and r on expanded grids, v with changed physics ranking before pruning |
| n3 | Does feedback help? | Use v slots 1–4 and two successive pairs from two measured parents. Compare with continuing v. bridgecheck and softcheck separately repeat the unconfirmed starts. |
| n4 | Can motion history improve the stability prior? | h fixed prior versus l learned correction. Use 80 historical and eight diagnostic labels. Exclude those exact geometries from 3,502 candidate configurations. |
| n5 | Can the method cover missing tasks? | Lift L1 and L2 variations and differential steering with or without cargo. Separate pilots and corrected engines. Two early Transport prototypes failed the original overlap test. |
| n6 | Does an outcome predictor help before pruning? | 0 original and 1 expanded. a mechanical versus b with ridge correction. Fit on prior development receipts, discard missing and flagged data, collapse duplicate geometries. The original Lift fit included four sky1 visibility examples. The later offline control excluded them. Previously proposed tuples are excluded from the new comparison. |
| n7 | Do targeted mechanical changes beat the records? | Separate guided experiments on compact propulsion, mast length, bearing stays, and bracing. Never count guided seeds as autonomous discoveries. |
| n8 | Can archived Sol outputs be compared locally? | Replay only final instructions with fresh names, the same game and common tracker. Retain builder errors. BuildArena search did not read the reconstructed Sol designs. Movement in n4 used the separate BesiegeField Sol history as labeled development data. |
| n9 | How sensitive are individual machines? | Repeat instrumented exports with only the machine identifier replaced. Verify original bytes after substituting it back. Track distinct numerical traces, flags and outcomes. |
| field | Can small construction grammars produce valid designs on the remaining 26 levels? | Original validator, author-supplied levels, Windows monitor and task feedback. Flag historical geometry matches. No more than three initial proposals per setting. |

A program and an exported pose may coincide between comparison arms. Their simulations remain independent draws. The original ranking returned the same eight L3 Lift geometries before and after expanding the grid. Treat that as a repeatability check. Feedback shares the four physical observations with its comparator, so a paired eight-attempt arm requires four additional simulations. Each adaptive decision saves the measured parent, edit and all untested alternatives. Unselected candidates have no true score.

## Guided engineering and interpretation

Within n7, the local flight experiments use a Gaussian process over heater spacing, offset and cant. The frozen and adaptive policies share the first four choices. Utility combines height with penalties for monitored part separation and lateral drift. The distinct radial, compact and cross-level flight series are additional engineering trials. Never attribute their scores to the original ranked grid.

For Transport the upstream exporter can union wheel bindings. Compare every requested key with the exported machine. The revised generator uses common drive controls, wheel polarity, separate tray orientation and measured corrections to drive time. A route completion and a final endpoint within 2 m are separate observations. The upstream one_piece field measures dispersion across all pair lengths at one instant. The separate pair_range in [transport.csv](transport.csv) measures the largest change of any particular pair across time.

For Support the supplied levels lock DisableBounds on. The local editor can still display a red grid and refuse to start. After two unconfirmed starts and an additional diagnostic refusal, the runner verifies the stopped saved machine, level hash, objects and Free Build button before arming. The score is load before the first drop below 4 m. The ramp reaches 1,500 before the run ends. Always distinguish full-duration survival, flags, and eligible peaks. Treat deep under-deck structures as potentially affected by contact below the span. Use shallow and bank-tower repeats to check whether high scores require that geometry.

The initial BesiegeField plans were all built before their trajectories were observed. Additional batches have separate names and frozen screens. A batch guided by a measurement or a different level is development work. Each new physical start consumes budget even if the program matches a prior trial. The overlap check compares component types, attachment sockets and parentage after ignoring sibling order. It does not certify mechanical novelty.

## Controls for continuation

Use the repository's BuildArena Python environment. The local search group driver enforces a time-zone-aware cutoff and checks outputs/fast/STOP between runs. The game's foreground check, scene inventory, launch receipts and original time horizon remain mandatory. The driver retries only a still-unlaunched import. Check the monitor and exact machine identity before any recovery. Archive incomplete attempts. A restart must preserve the stopped machine and any unsaved work.

The code for preparation and monitoring is in [code/scripts](../../code/scripts/). The independent checker reconstructs numerical rows from raw data, verifies the blueprint and reruns the scoring functions. Run it after groups close.

```powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
& $py -B code/scripts/search_results.py
& $py -B code/scripts/field_study.py report
& $py -B code/scripts/recheck_search.py
```

## How to interpret improvement

The studies target familiar tasks. New variants and fresh tracker seeds do not constitute a new task distribution. Exclude direct reuse from the autonomous claim, and separately mark independent rediscovery. No comparison here can qualify a change to the updater itself. That requires fresh problems, matched resources, a frozen acceptance criterion and two executed, linked changes to the procedure that makes future updates. A better trajectory on one layout provides evidence of optimization only.

## Additional development experiments

The second Movement comparison applied a Gaussian process learned on the 64 n4 trials to a common pool of 19,584 candidates. The training targets were centered within each road. The model input encoded geometry and level. The prior and learned arms shared a diversity constraint. Predictions, uncertainty and the exact design tree were fixed before each eight-launch arm. The saved [mobility summary](mobility.csv) measures the error only on selected designs.

The [student replay](teacher_screen.csv) uses a separate objective. A failed or flagged result contributes zero eligibility utility. Its raw height or load is never used as a positive label. The original development estimator instead omitted flags. Log both choices when reproducing. The student replay made no new launches.

The additional flight batches tested four jets on the high mount, seven-part separation near 1.85 m and ten-part separation near 1.70 m. Read [flight checks](flight_checks.csv) for the sample coverage and maximum observed separation. The sampler sees four blocks. It cannot certify that every untracked block survived. For Transport the steers and ranges groups differ only in drive duration. The sustained drive diagnostic is excluded from the main solver leaderboard. The first tuning preparation called tuneh had a repeated geometry and no complete plan. The replacement preciseh used eight distinct inputs. No preliminary receipt from tuneh entered scoring.

BesiegeField extensions used fresh series names. Early throwing tests measured both the arm and boulder. The follow-ups changed the stop, added support columns or both. The first transfer ranked distance tasks by the fitted range and ring tasks by approach to the trigger centers. Delivery development changed axle spacing, wheel layers, differential drive, suspension or the contact block. Fetch moved the hook above the ground. Jump and Lift compared piston and jet mechanisms. Each exported candidate passed the original validator. The historical-match column reports identical geometry from the archived Sol run. Confirmation series each compiled the identical construction tree with a fresh machine ID.

### Additional ring check

The [ring audit](rings.csv) reads the boulder samples and the actual native progress and win events. For Catapult L9 and L10 the upright ring plane is at z = 50. For L11 the two planes are at z = 35 and 50. The corresponding trigger centers are one unit farther forward. A plane crossing requires two observed samples that bracket it in the forward direction. Linearly interpolate x and y and compute the radial distance from the center in that plane. Record whether the center is within a conservative 5 m window at every required crossing. This window is a secondary diagnostic. It is neither the official success criterion nor an estimate of the exact mesh radius. A win that ends the trace early can leave this check unverified. A missing crossing in such a trace does not establish subsequent failure.

### Rebuilding the review

Run these offline commands from the research repository after the measurement sessions close. The inputs include the original output tree and raw measurements on this computer.

~~~powershell
$py = '.\baseline\BuildArena\.venv\Scripts\python.exe'
foreach ($name in 'field_study','field_confirm','field_mobility','transport_study') {
    & $py -B ".\code\scripts\$name.py" report
    if ($LASTEXITCODE -ne 0) { throw "Failed $name" }
}
foreach ($name in 'search_results','summarize_search','overnight_report','teacher_screen','flight_evidence','field_rings','edit_review','label_replay','budget_sensitivity','recheck_search','study_review','package_study','overlap_study') {
    & $py -B ".\code\scripts\$name.py"
    if ($LASTEXITCODE -ne 0) { throw "Failed $name" }
}
~~~

## Structural overlap and qualification

The [overlap audit](overlap.csv) reads all 1,074 discovery inputs. For BuildArena the signature sorts component IDs, relative positions, orientation vectors and connector vectors rounded to 0.0001. It ignores global translation, order, generated IDs and key schedules. Field uses component types, parent relationships and socket IDs ignoring sibling order. Matching geometry can therefore include distinct control policies.

References include the 488 fit1 observations, earlier r1, flight, both sky groups, cars, all1 and the two supplied Lift files saved under chiral and xbrace. Controls include 43 local Sol finals and 410 scored Field revisions. The [first-use check](first_use.csv) excludes those signatures and keeps the first discovery timestamp for each remaining signature within each benchmark, across all settings. Chronological order favors earlier levels. It is unrelated to how often a complete solver will succeed after a memory reset.

### Deciding whether adaptation helps

The historical adaptation thread remains open after eight attempts across three research weeks. Suspend additional claims based on repeats of these settings. For a decisive comparison, freeze the starting controller, permitted inventory, telemetry, verifier and eight-launch budget. Draw new groups of layouts and objectives before evaluating. Keep parents, mirrored layouts, descendant edits and generated skills together. Use three conditions on each held-out group.

1. Run the frozen search with clean local state.
2. Use the frozen search plus an evaluator learned on development groups, resetting episode memory.
3. Use direct retrieval of development machines with the same repair and launch budget.

Measure within-setting paired differences in eligible score and goal achievement at 1, 2, 4 and 8 attempts. Use whole independent task groups as the units of uncertainty. Charge failed attempts. Stop each arm at eight. Confirm finalists in separate runs. Promote a change only on unexposed qualification groups if the uncertainty interval for the primary difference clears zero and the change preserves the required functional outcomes. Keep the final groups sealed until all methods freeze. Treat a tie or an inconclusive result as a reason to retain the baseline. A fixed trainer must demonstrate a benefit before testing a changed update procedure.
