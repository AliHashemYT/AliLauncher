# Native service bridge review

Reviewed `native/launcher-v186/core/services.cpp`, `services.h`, `catalog_ui.cpp` and current Java worker. These are source findings, not physical PS4 evidence. The parent owns fixes in `core/`; this review does not change those files.

## Must address before packaging

1. **Catalog row bounds and full manifest.** Java now defaults to all official entries (bounded to 2048), not 100/300. `readDisplay` currently ignores rows >=300 and files >512 KiB. Raise bounds together to 2048 rows / 2 MiB, or implement true paged requests preserving `offset,total` and a reachable next-page action. Otherwise the launcher cannot display the full catalog despite downloading it. `display.ini` fields are exactly `row.N.id,title,description,version,status,enabled,actionId`, and `imports.list` uses the absolute checked import path as `actionId`.

2. **Resume is not successful-operation replay.** `lc_services_control(3)` currently requeues the existing request whenever `!running`, including completed install/create/export operations. A completed modpack import would replay the same destination ID and fail; a successful export would collide with its existing output. Allow resume only for a recorded failed/paused/cancelled outcome, with a live worker. Never retry if `workerEnded` is set. The UI must say `Retry` for errors and `Complete` for completed jobs. Per-job `.pending` leftovers and unknown transaction state deliberately fail closed.

3. **Queued/running publication on resume.** Resume currently sets `queued=true` before `done=false`; a worker can finish and set `done=true` before the UI stores `done=false`, losing completion. Set `done=false` and all request state first, then publish `queued.store(true, release)` last. The same publication ordering should be followed by initial submit: initialize `running`, `outcome`, job paths and `done` before `queued` is released. The worker observes `queued` with acquire.

4. **Worker early-return is not a completed job.** `serviceThread` only sets `done=true` when bootstrap returns nonzero. If `orbiscraft_services_loop` returns zero without consuming an expected queued request, `running` can remain true forever. On every worker exit, report a terminal state when a job is still queued/running and no result exists, even if the VM bootstrap itself returned zero. Conversely, normal shutdown after `stop=true` should not be misreported as a failed completed job.

5. **Stop/join idempotence and permanent state.** `lc_services_stop` can call `pthread_join` more than once because `started` remains true and no `joined` flag exists. Once a service JVM has been stopped/destroyed, a second frontend job must not attempt to create another JVM in the same process. Treat `stopped/joined` as terminal, and use fresh-process restart if game launch fails or the frontend must recover after stopping. Keep the existing standalone rescue path. Do not reset `started` and reinitialize HotSpot.

6. **Stop timeout is not permission to continue cleanup.** The 35-second loop covers ordinary bounded connect/read waits, but DNS resolution/provider work can outlive it. If `lc_services_stop()` returns ETIMEDOUT, do not free Java/runtime state, unload libraries, clear service locks, or continue into game launch within that live process. Preserve the job error and offer clean process restart/PS4 normal close. A caller may use the supported fresh `loadExec` strategy only when its platform semantics safely terminate the old process.

7. **Stale lock recovery only after proving no worker exists.** Java serializes jobs with `root/service.lock`. Forced app closure may leave it. Native initialization may offer a safe recovery action when no worker has ever started in that process and no game is active, with a record that a previous process ended. Do not automatically unlink it while the Java worker is live, because that enables concurrent installers. An `active.lock` likewise blocks mod mutations by design.

8. **Check service directory/file types.** `mkdir(jobs)` accepting EEXIST does not establish that `jobs` is a real directory; `jobPath` and flag writes currently use normal `fopen`. Reuse the existing nofollow/store helpers for creating directories and flags. Check parent components with `lstat`; reject links/special files; flags should be O_CREAT|O_EXCL|O_NOFOLLOW regular files. Java rejects unsafe request/result paths, but native should not write before validation.

9. **JNI allocation failure.** Check `NewStringUTF` results and exceptions before invoking `CallStaticIntMethod`; otherwise OOME can send null arguments and obscure the original failure. Clear/report the Java exception only after storing an explicit failure code. A failed FindClass/GetStaticMethodID should be logged with job/run identity without token-bearing request bodies.

10. **Memory reservation remains significant.** The bridge requests a 1536 MiB heap through the current PS4 adapter, which physically backs its reservation. The frontend is still live and scans out frames. One service JVM is reused across jobs, but it must be destroyed before starting another game process; do not infer that a low service `Xms` leaves the rest available to the GPU. Measure frontend/service memory before increasing this budget.

## UI correctness and recovery

- `lc_search` currently sends `type:""` for the All version filter. Java now explicitly treats empty as `all`; either side may normalize it. Filters should remain visible rather than silently showing no rows.
- On successful mods actions the Java display contains actual installed rows. After a successful new pack/import, call store reload and select the new instance; generic result display may have zero rows. Do not treat zero display rows as operation failure.
- Result JSON is authoritative. On an error, parse the bounded `error.message/code` or provide a native flattened error view; current generic “Service failed or paused” loses actionable hash/compatibility errors. Do not log provider response bodies or auth tokens.
- Reset `serviceTitle/serviceMessage` before a new job or failed read. Otherwise an old successful catalog message can remain behind a failed install.
- Downloads needs `progress.json` polling while `running=true`; `lc_services_poll` only waits for completion. Show byte progress and pause/cancel state without reading a partial metadata file (`atomic` rename makes completed versions safe).
- `lastRequest` includes only non-secret catalogue/install fields. Never extend this field to retain auth tokens. Account worker state remains separate.
- Installed bundled first-party mod key is `local:orbiscraft_controller`. Java `mods.toggle/uninstall` now accepts that explicit local key. `mods.update` rejects local keys with an explanation rather than querying a repository with a fabricated ID. Managed Modrinth projects use actual project IDs.
- “Verified playable on PS4” in the version catalog describes the existing vanilla 1.20.1 engine. Fabric and every newly bundled mod remain Experimental until hardware logs prove them. Do not imply that a version catalog status verifies all loaders.

## Accepted design properties

- Single dedicated native worker thread and one reused service JVM avoid blocking native input/rendering and avoid illegal repeated HotSpot initialization.
- `queued` acquire/release plus `done` release/acquire can safely publish ordinary `jobPath/outcome` fields once the resume publication ordering is fixed and the UI does not mutate `jobPath` while running.
- Java returns one bounded non-secret response and display projection per job. It independently rejects active-game mutations, unsafe paths, duplicate IDs, unsigned/mismatched downloads and unsupported pack loaders.
- Fresh-process launcher→game→launcher is the appropriate lifecycle strategy to test physically. PC JNI/source checks alone do not establish Orbis `sceSystemServiceLoadExec` behavior.

## Verification recommendation

Run a host state-machine fixture for submit→complete→second job, pause→retry, cancel→retry, startup failure→retry refusal, stop timeout, stop/join twice, stale-lock recovery and all 920 catalog rows. Then a physical PS4 test must exercise native input while a real HTTPS catalog request/download is running, followed by game launch and normal return. Label these separately from worker PC tests.
