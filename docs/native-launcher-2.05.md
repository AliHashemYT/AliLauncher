# OrbisCraft 2.05 — bounded block-edit scheduling

Candidate for native base PS4 / firmware 11.00. Physical 2.05 results are pending. This is a focused latency experiment, not a claim that ghost blocks, all frame stalls or slow world generation are solved.

## Preserved console evidence

Collection: `H:/PS4-Java-Builds/native-launcher-console-2.04/all-20261024T041402213625Z/receipt.json`. Sanitized outcome: `H:/JAVA PS4/artifacts/native-launcher-2.04-outcome-v2.json`. Two separate 2.04 gameplay sessions were found. Both requested exit 0 and returned through the normal fresh-launcher path. Neither records GPU allocation failures, fence timeouts or an OOM. No separate Fabric Baseline run was found. The user reported delayed block disappearance and FPS drops in Fabric Smooth and Vanilla; a possible chunk gain was not noticeable or measured.

| Physical 2.04 observation | FO Fabric run 1792814159199412 | Vanilla run 1792814679220736 |
|---|---:|---:|
| Successful logical client break calls observed | 16 | 40 |
| Mean synchronous server-break method elapsed | 0.853 ms | 0.957 ms |
| Mean synchronous mesh-rebuild method elapsed | 119.506 ms | 67.574 ms |
| Inclusive summed mesh thread CPU | 425.177 s | 61.959 s |
| Inclusive summed terrain-noise CPU | 151.132 s | 0.521 s |
| Minecraft spawn preparation | 31.980 s | 30.484 s |
| Minimum complete, non-atomic direct-pool free census | 229.61 MiB | 757.45 MiB |
| GPU allocation failures / fence timeouts | 0 / 0 | 0 / 0 |

Durations and activities differ; CPU totals overlap. They are not a matched throughput comparison. FO used two mesh workers. Its window/EGL/viewport/Minecraft target changed from 1920x1080 to 1280x720 during the run, with several renderer worker restarts. Consequently its FPS windows cannot establish a fixed-resolution before/after gain. Physical scanout/pixel evidence remains separate from queried dimensions. No heap increase follows from the free-memory census.

For 15 chronological Fabric block/section correlations, rebuild began about 19–352 ms after the logical action; most were about 160–350 ms. Subsequent correlated completed frames were about 179–558 ms after the action. These are section associations, not proof of which pixels appeared. One old trace was nonmonotonic because a later mesh overwrote earlier timestamps; exclude it. Vanilla had no valid upload-to-frame correlation in 2.04, so its exact ghost-block lifetime is unknown. Short server-break calls do not mean all server tick/queue delays are short.

This supports targeting mesh queue delay and render-thread rebuild work. It does not prove every reported stall is caused by that queue. GC, lighting, native upload and rendering costs remain observable contributors. World region writes/fsync were not disabled.

## Changes

- `fabric/MeshWorkQueue.java` replaces only the exact pinned Sodium builder's work deque, when the existing asynchronous candidate policy is enabled. Genuine `WrappedTask`, task, future, cancellation, worker context and resource cleanup objects remain owned by Sodium. Real IMPORTANT_REBUILD rebuild and empty-section jobs enter an urgent FIFO. Initial/general jobs keep FIFO ordering. At most four urgent dequeues can precede a waiting background job. Already-running work is not preempted.
- The exact `submitRebuildTasks` budget call permits at most one queued urgent edit beyond the ordinary worker-count queue budget, and only while no urgent job is already queued. Thus old background work cannot entirely exclude a new nearby edit; there is no unlimited admission bypass. Original explicit immediate barriers and deferred upload ownership remain unchanged. The existing per-instance `async.nearby=false` Fabric baseline retains the original queue and budget. Explicit worker settings remain respected; no CPU affinity/Java processor/heap change.
- `fabric/VanillaRenderPatches.java` changes one signed/hash-checked call in Vanilla `LevelRenderer.compileChunks`: ordinary nearby mesh work uses Vanilla's own asynchronous high-priority/cancellation/buffer-pool path rather than compiling it synchronously on the render thread. Explicit synchronous operations elsewhere remain intact. This affects the normal compile call, not terrain, lighting math, saved data or GPU buffer contents. It can move visibility to a subsequent frame; physical testing must check both responsiveness AND delayed geometry, not trade one silently for the other. Fabric's Mixin renderer class is not given this Vanilla patch.
- `StreamTrace` seals completed action timestamps against later unrelated rebuilds. It recognizes Vanilla render-task section origins and observes its original upload-future completion. A following completed frame still is not a camera visibility guarantee. `MESH_QUEUE` logs bounded aggregate admission/dequeue/wait/error counters from the coarse observer, with no per-task disk logging.

Original 2.04 class-name cache and token-safe batched logging remain. Controlify's working ImmediatelyFast API batching, exact DS4 identity/calibration migration, C1 runtime and all native engine archives are preserved. Genuine FO49 JARs, audio, networking/authentication, 2 GiB heap and rescue app are unchanged. No custom controller mod, Safe Mode, world reset, render-distance reduction or artificial graphics cap.

## Verification

Final native build: `artifacts/native-launcher-build-2.05-v3.json`. Host checks execute the genuine transformed Sodium constructor, genuine upstream task/future objects and real classifier: urgent FIFO order, background service after four urgent jobs, bounded edit admission, unchanged cancellation/future identity, last-solid-block empty-section priority, baseline FIFO switch and 10,000 concurrent exactly-once jobs. This does not execute GPU meshing or demonstrate console FPS gains.

Real FO49/Knot/Mixin checks pass all 17 retained stage classes, the actual Controlify/ImmediatelyFast 10,000 batching pairs, DS4 adapter and real upstream mod entrypoint class resolution. Six actual signed Vanilla classes verify through the real loader, including the nearby rebuild call site. Return/exception/future identity, nested hooks and sealed action correlation are checked. UI/input isolation, auth/token filtering/TLS fixtures, storage/handoff, file budget, module/archive integration and exact native archive preservation are bound separately to this final build. PC-only evidence is never a physical game pass. The older review's generic installer/helper-bytecode wording must not be read as byte identity for the deliberately changed runtime ChunkProfileLoader; installer derivation methods and installation algorithm remain unchanged.

## Test and rollback

Use the existing **Bench 204 Fabric Smooth** and **Bench 204 Vanilla** copies. No new profiles or save replacement are needed. Keep the same resolution, graphics and distance for comparison. After nearby terrain settles, break/place blocks for about 30 seconds, note FPS stalls and whether the broken block remains visible, then Save and Quit/reopen and Quit Game. Check controller response/audio. No fresh-world generation or lengthy exploration exercise is required for this block-edit test. Original worlds, progressed copies, 2.04 PKG and standalone rescue remain available. Leave an error/freeze visible with FTP enabled. All 2.05 physical results remain pending.

Delivery target: `/data/pkg/OrbisCraft-Launcher-2.05.pkg`; final local package and SHA-256 are recorded only after package validation and full FTP readback. No automatic PS4 installation/control is used. Historical whole-engine public-build provenance remains partial; the new adapter source/build receipts do not certify a clean public rebuild of every dependency.

## Delivery confirmed

**`/data/pkg/OrbisCraft-Launcher-2.05.pkg`** — **830406656 bytes**, full-file SHA-256 **`14861070edab6b0fac7f07d06394a7e2c572e426e5363e8874f6ce362c9edceb`**. Native build ID **`df391bc9-b886-4b75-aff8-cc70a63590ca`**, build/package/keystone/delivery **2.05-v3**. All **1910** extracted payload comparisons and package crypto validation passed. No installation or launch performed; physical block-delay/FPS/geometry results remain pending. Native engine archives match delivered2.04 exactly. Local package: `H:/PS4-Java-Builds/native-launcher-package-2.05/run-20261024T043716120413Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`. Internal v1/v2 candidates were never uploaded; only the final v3 package is bound by this delivery. The finalizer/handoff and this paragraph are post-transfer records.
