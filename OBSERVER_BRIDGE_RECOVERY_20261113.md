# Observer command publication recovery, 13 November 2026

The Sol batch lift_hard_sol_20261113_155849_18ad stopped when Windows denied atomic replacement of the observer bridge request.json during the initial release command for design 3, revision 1. The observer polls that file each frame; a temporary sharing lock is consistent with the traceback. This is a local infrastructure failure, not a failed bridge/rocket score or API error.

## Fix and saved state

ObserverBridge now retries only the local atomic publication, using the same complete pending file and UUID. It permits twenty attempts with about 2.5 seconds of bounded backoff. A persistent denial still raises and retains the pending file. It does not resend inference or repeat physics. Observer source/binary and game configuration are unchanged; no reinstall or restart is required for this Python-side fix.

Design 1 passed after two reviews. Design 2 reached three reviews without passing. Design 3 has one completed review and its saved repair was constructed, but its physical test never started: the traceback is in the first load/release command, no capture directory or physics time was recorded, no corresponding observer capture exists and the prepared BSG hash matches. Designs 4 and 5 remain pending.

The offline recovery tool validated all other pinned sources, prompts/seeds and settled API requests; acquired both runner locks; backed up batch/child manifests; retained the original error; updated only the exact bridge patch pin; and changed design 3 revision 1 from infrastructure_error to prepared. It preserved review counters, original designs, all paid requests/responses and completed physical evidence. Request-file hashes were checked after recovery. This is a recorded compatibility migration for this exact fix, not a general permission to edit source pins.

Metadata backup and migration proof: outputs/buildarena_observer/batches/lift_hard_sol_20261113_155849_18ad/recovery/observer_publish_20261113_162801/. Original adapter source: outputs/observer_bridge_fix/adaptive_game_before_retry.py. All current parent/child source, prompt and seed checks pass. Seven bridge/recovery tests and fourteen capture regressions passed; Python compilation passed. No live API, game commands or physics were run during recovery.

## Resume the same batch

Besiege must be stopped, Lua hidden, Level Editor side panel closed, speed 100%, with the calibrated fullscreen layout. Do not create another Plan. Run one terminal runner:

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
$solBatch = (Resolve-Path '.\outputs\buildarena_observer\batches\lift_hard_sol_20261113_155849_18ad').Path
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Check -BatchDir $solBatch
.\code\scripts\run_buildarena_adaptive_batch.ps1 -Stage Run -BatchDir $solBatch
```

Completed designs are skipped. The next action is the physical test of design 3's already-paid repair, followed by any remaining authorized review rounds and designs 4/5. The rerun prints its estimate before inference. Later paid calls can still be needed for remaining designs and repairs; the earlier initial/repair calls are not bought again.
