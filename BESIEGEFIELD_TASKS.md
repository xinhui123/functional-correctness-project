# BesiegeField tasks with our own method on Windows

Scope confirmed by user on 17 November 2026: reuse benchmark task assets and constraints, use our own GPT-6.1 Sol design/repair policy, and run on this Windows laptop. Reproducing the authors' agent workflow, published results, SFT/RL or Linux headless runtime is not required.

## Prepared assets

- Official repository: https://github.com/Godheritage/BesiegeField
- Local checkout: `baseline/BesiegeField`, upstream commit `08af6eb2b3d6dc843e8589046c0052291c13d268`; source files unchanged.
- Task source: `environments/env_files/level_menus.json`, with all original descriptions, allowed block IDs, targets, control commands, default automatic-wheel settings and other task fields retained.
- Exported catalogue: `outputs/besiegefield_setup/tasks.json`.
- Staged level copies: `outputs/besiegefield_setup/task_levels`. All 33 XML files parse and each staged copy is SHA-256 identical to its source.
- Staging is preparation only. No levels have been installed in the running game; no game compatibility, score equivalence or successful physical execution has been demonstrated.
- The author-linked Linux plugin archive was downloaded for inspection under `outputs/besiegefield_setup`, with provenance/hash receipt. It was not installed and is not needed for task-catalogue extraction.

| Repository task group | Entries | Task theme |
|---|---:|---|
| car | 5 | Movement through different tracks/obstacles |
| catapult | 11 | Throwing a boulder under different scene constraints |
| delivery | 9 | Transporting an external object to a destination |
| fetch | 1 | Retrieving an object from a well |
| jump | 1 | Jumping over an approaching obstacle |
| lift | 2 | Lifting an external cube/object |
| fly | 2 | Flying to a target region |
| cogplate | 2 | Completing a gear transmission on a fixed initial board |

These are 33 menu entries in eight repository groups, including variants such as `cogplate_level0` and nonconsecutive lift levels. Do not describe them as the exact published evaluation subset without checking that subset. BesiegeField lift is an object-lifting task; it is not interchangeable with BuildArena rocket-lift.

## Reuse versus adaptation

| Reuse unchanged where possible | Adapt/validate on Windows |
|---|---|
| Original task text, `.blv` scenes, allowed parts, fixed initial structures and targets | Load every selected scene in standalone Besiege 1.90, checking geometry, spawn position and targets |
| Original control sequence and automatic-wheel intent | Translate plugin `SwitchKey`, start/stop and automatic wheel commands into the native Windows/Lua runner |
| Original block library and JSON-to-BSG tools, if useful | Connect our generator to a representation/compiler that supports all required parts |
| Metric definitions and original control/timing conditions | Collect the required object trajectories/events and compute scores with checked units and horizons |
| Our existing generation/repair orchestration and multi-view evidence approach | Task-specific telemetry, reset, termination and success/score adapters |

The current BuildArena construction configuration contains only eight configured block types. Simply replacing its task prompt cannot support all BesiegeField tasks. Their standalone construction-tree JSON/BSG compiler is a useful tool to reuse independently of their LLM-agent workflow; that avoids introducing SFT, RL, local model weights or GPU inference requirements.

The authors' documented runtime is Linux Besiege 1.60 with older executables and a BepInEx/TCP plugin. That launch stack cannot be treated as our Windows 1.90 backend. An independent Windows task runner can avoid that dependency, but the task-specific instrumentation and controls still have to be implemented and verified. Do not install the Linux loader into the working game.

Scoring needs code inspection rather than copying menu labels alone: `win_condition` is not a complete executable evaluator. The repository has custom car/boulder score functions, and its environment processing also uses object trajectories and level-win events. In particular, the boulder score includes checks/factors beyond raw throwing distance. Keep continuous task score separate from a declared binary success criterion.

## Integration sequence

1. Begin with `car/car_level1`: stage/import its scene under its `bf_...` filename and visually check geometry/spawn. Run a fixed hand-built or known candidate, with no model call, to validate displacement telemetry, controls and reset.
2. Add `catapult/catapult_level1`: test boulder identification, launch control, trajectory/landing capture and the intended score. Screenshots supplement rather than replace numeric telemetry.
3. Connect our GPT-6.1 Sol generator/repair loop only after those free checks pass. Print API allowance before user-launched inference and log the full original task specification, source/scene hashes, candidate, controls, telemetry, images and each repair.
4. Generalize the adapters to the remaining groups. Preserve fixed gear-board structures and allowed parts, cargo/target definitions and task-specific controls. Verify each group independently.
5. Report results as **our method on Windows-adapted BesiegeField tasks**, including game version and any scene/control/metric deviations. This does not require reproduction of the authors' model/workflow scores.

The initial Windows car pilot is now implemented; see `BESIEGEFIELD_PILOT.md`. Original scene loading, a seven-part fixture import and six stopped-state camera captures are verified; moving telemetry and live Sol inference still require the user's Smoke then Run stages. The complete cross-family benchmark runner is not implemented yet. No paid requests or moving physics tests were launched by the assistant.
