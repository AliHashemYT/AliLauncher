# OrbisCraft 1.81 — focused follow-up to two physical 1.80 sessions

This is a private development candidate for base PS4 firmware11.00, Minecraft Java1.20.1. Do not redistribute its legitimately obtained local Minecraft files. No firmware, account, system DNS or save reset is required. No remote controller automation is used.

## Physical evidence collected first

`artifacts/minecraft-c1-1.80-outcome-v1.json` binds both separate session receipts, all raw files, the bounded available kernel log and the read-only profile backup. The two runs have build49fb8ce8-d1d2-440f-8a4b-e0ab26d62496 and package SHA2567389a75ef8dcd0b53f4fd4b99bbd9cc456417f63601f77f3d8c28cae9c901662. Collection produced no file-change or retrieval errors. The backup preserves81 files/66,014,604bytes, including current saves, options, screenshots and crash reports. Per-file stability is checked; this is not claimed an atomic filesystem snapshot.

Run1792698417203407 failed; run1792698645714476 completed normally. Their evidence must never be merged into one apparent normal shutdown.

### Unexpected exit: confirmed graphics allocation failure

At19:50:04UTC, the first run reports `GL_OUT_OF_MEMORY` in RGBA8/depth texture allocation, followed by failure to load `minecraft:shaders/post/transparency.json`, target6, `GL_FRAMEBUFFER_UNSUPPORTED`. The crash report identifies **Fabulous** graphics and1920×1080. This was not merely Fancy, even though Fancy is a supported working configuration.

The fatal Minecraft handler stopped the server at19:50:06, reported all dimensions saved at19:50:22, wrote `crash-2026-10-22_19.50.24-client.txt`, and invoked the real JVM exit hook with code−1. The native shell-exit request follows. No native fault record or received termination signal accompanies this run. The successful session's later code0 exit does not explain this failure. Kernel-ring cleanup messages are not independently attributed without matching time/title.

The first failing allocation sample has10 Vulkan allocation failures, largest contiguous direct-memory free span5,423,104bytes (5.17MiB), flexible available282,066,944bytes and logical tracked Vulkan peak595,247,296bytes. Java still had approximately814MiB free in its1484MiB committed heap; this was not evidence of Java heap exhaustion. Flip counters ended submitted4683/acknowledged4682, with no fence timeout or completion failure.

The other run accepted the real PC peer192.168.1.190 at19:57:07, produced nonzero error-free AudioOut PCM, presented native1920×1080 frames, saved at19:58:05 and stopped normally. Its minimum observed largest direct free span was682MiB and tracked Vulkan allocation failures stayed zero. This confirms that these two memory situations were different; it does not prove a2GiB Java heap safe.

## Real PS4 measurements

| Measurement | 1.79 physical baseline | 1.80 physical run1 | 1.80 physical run2 |
|---|---:|---:|---:|
| Existing-world loading observation → world/player observation |48.242s,46.796s|52.558s|53.307s|
| Vanilla spawn preparation |31.983s,30.486s|33.380s|34.778s|
| Chunk deserialization, summed thread CPU |not instrumented|15.046s|16.665s|
| Region reads, summed thread CPU |not instrumented|3.221s|3.867s|
| Lighting task batches, summed thread CPU |not instrumented|3.392s|3.494s|
| Chunk deserialization, inclusive call wall time |not instrumented|22.508s|25.407s|

These are saved-world entries, not new terrain benchmarks. The observer has roughly2s phase-sampling granularity. Stage totals include overlapping parent/child calls and workers, so do not sum them into a critical path. Completed method calls are not unique chunks. Future latency is neither CPU time nor a direct wait measurement.

The largest measured saved-loading stage is chunk deserialization. The additional1.80 initial heap did **not** establish a real performance improvement; comparisons also use evolving saves and are not controlled same-location trials. Sampled loading-window GC increased approximately12.0–12.6s in1.80 versus11.0–12.2s in1.79, with non-identical sample windows. Raw VM GC lines are retained; the separate GC files are empty and are not presented as GC-free runs.

Crucially,1.80 disabled most chunk counters once world entry completed. Consequently **new-terrain throughput and a ranked gameplay-worldgen bottleneck cannot be recovered from1.80**. No claim that noise, biomes or structures were the slowest exploration stage is supported.1.81 corrects this gap rather than re-labeling saved chunk decoding as generation.

## What 1.81 changes

1. **Graphics stability guard.** The original Minecraft graphics-option allowed-values/validation path offers Fast and Fancy and rejects Fabulous. A saved Fabulous selection falls back through the original option default (Fancy). This prevents the confirmed high-memory transparency configuration. Native1080p, safe720p/F8 recovery and existing display code remain. This is a restriction of the unsupported configuration, not a claim that general fragmentation or all native OOM conditions are fixed.
2. **Bounded immutable BlockState decode cache.** The real `BlockState.CODEC` is wrapped at static initialization. Only full-success NBT-compound decodes using original NbtOps with exact input remainder identity are cached. Keys are deep-copied; values are canonical immutable BlockStates. No PalettedContainer, chunk, mutable world NBT or biome/terrain output is shared. Errors/partial results, lifecycle, current-input remainder identity and encoding are preserved. Capacity2048, concurrent map with no global LRU lock; insertion failure does not turn an error into success. JsonOps/RegistryOps/non-compounds bypass. `ps4java.palette.cache=false` disables it for controlled references.
3. **Actual exploration profiling.** Existing coarse chunk stages continue during gameplay, including noise/biomes/structures/surface/features, lighting, saved data and status futures. Additional coarse client mesh-task/rebuild and vertex-upload methods are timed. Counters report cumulative CPU/call-wall/future latency, pending work, errors and observation overhead every10s; no per-voxel or per-chunk disk trace is added.
4. **Transition evidence.** Native bounded64-row ring records input callback correlation, setScreen request/actual field assignment/end, first eligible render frame and real VideoOut submitted flip/observed acknowledgment. Changes are emitted with sparse telemetry. Frame wall time includes present waits and is not GPU busy time. Acknowledgment observation is an upper bound, not a camera measurement. The retained C1 proof queries the renamed original render body `enn.orbiscraft$frame$f(Z)V`, not the small timing wrapper.

No terrain formula, seed policy, chunk status prerequisites, save format, region durability, fsync policy, client/server scheduling or world-generation result is intentionally changed. The interpreter/C1 archive, GPU/Mesa/WSI, AudioOut, LAN implementation and screenshot/process patch directory are carried byte-identically. Heavy legacy diagnostic suites remain disabled in normal gameplay. There is no arbitrary gameplay timeout.

## PC verification and limits

`artifacts/game-performance-reference-1.81-v1.json` contains the actual signed-game loader test and four sequential matched saved-world controls using Windows Java17 C1 level1/SerialGC, four reported processors and Xms1024/Xmx1536. OS disk caches were not purged. These are PC results, **not PS4 performance estimates**.

| PC measurement |Cache off|Cache on|
|---|---:|---:|
|4096 actual saved palette entries ×10, median of5 samples|114.25ms|10.32ms|
|Spawn preparation, two matched snapshots each|7.972s /7.885s|6.885s /6.995s|
|Deserialization inclusive call wall time|4.922s /4.893s|3.834s /3.955s|
|World-open inclusive call wall time|10.850s /11.051s|9.758s /9.909s|

The microbenchmark tests repeated decode work, not total world generation. Full Windows world loads improved in these sequential trials, but disk-cache variation and small sample size limit attribution. No physical1.81 speedup or sustained stability has yet been measured.

Correctness checks use real registries and saved palette values: original/cached canonical state identity, input mutation after insertion, error/partial preservation, lifecycle, unchanged encode and list codec results, concurrent callers and hard capacity. The hash-guarded custom loader retains original CodeSource/signers and passes `-Xverify:all`; original JAR bytes remain unchanged. Graphics option validation accepts Fancy and rejects Fabulous. Actual native transition code is tested for nested/failed setters, frames begun before assignment, pending versus acknowledged flips, ring wraparound, depth bounds and errno preservation.

Other retained checks cover real RegisterNatives failure, cooperative termination,78 worker lifecycle checks, runtime config rejection, malformed/duplicate/NaN/wrong-run evidence, exact render-body C1 descriptor, native code-cache/export checks, framebuffer/FPS guards and the actual linked libc allocator graph. Global allocator hooks remain disabled; the historical reentrant allocator deadlock remains reproduced on PC. Strict cross-run fresh-terrain determinism was not established in the historical controls; no new terrain algorithm is introduced here to infer otherwise.

## Memory and CPU policy

Keep Xms1024MiB / Xmx1536MiB, SerialGC, one C1 compiler, four reported processors and the unchanged physical six-core affinity. The native direct pool reports capacity4,831,838,208bytes, **not that amount freely available to Java**. Six accessible cores do not imply six useful worldgen workers.2GiB is not declared safe, and3–4GiB is not attempted. The failed Fabulous run makes increasing Java reservation particularly unjustified until native/GPU headroom is demonstrated with the guarded configuration.

Precise per-stage data during exploration and transition timing require the next real session. No before/after transition or new-chunk performance number is fabricated from1.80's missing counters. CPU submission/fence/present measurements are not AMD utilization percentages; hardware GPU timestamps remain unavailable.

In the successful1.80 session,10-second gameplay samples after the first20seconds span19.9–47.3FPS and approximately1.85–5.03 fully occupied CPU-core equivalents. Reporting four processors therefore did not pin the entire process to four physical cores. Cumulative fsync call wall time was45.5ms over29calls; this run does not support an fsync-storm diagnosis. Render callbacks/uploads/present categories overlap and change by scene; they do not independently establish a GPU-bound frame.

## Rebuild, delivery and next test

Current recipe: `native/minecraft-c1-v181/build_v5.py`. Verification: `verify_v3.py`, `reference_static.py`, `reference_game.py`. The completed build and references have unique immutable artifact receipts; do not overwrite them. Exact helper/bridge bytes tested in the earlier Java reference are compared against the final candidate. Historical copied recipes and prior references remain distinguishable; source provenance is partial because of inherited historical builder divergence, not claimed a clean full public rebuild yet.

`reference_exact.py` additionally replaces the PC agent's profiling/policy/transition classes with the exact sparse-image-compiled classes extracted from the final target bridge. The original-codec/verifier/policy checks and another real saved-world/normal-save/exit pass are bound in `artifacts/game-exact-target-reference-1.81-v1.json`. This closes the host-versus-target Java compilation difference without treating Windows native rendering as a PS4 test. Use `package-with-runtime.py` to set the existing OpenOrbis and .NET major-roll-forward environment before invoking the package recipe.

Package: `package.py`, strict conversion/crypto/full extraction checks; `compare.py` checks the actual runtime delta. `stage.py` uploads a unique project PKG plus version-specific safe720p config and retrieves the entire PKG to verify its SHA256. It does not install, launch, change accounts/DNS or overwrite saves. `finalize.py` binds/freezes completed source, outputs and both1.80 session archives. Collect the next physical sessions with `collect-all-v3.py`; the evaluator requires the true render-body C1 descriptor.

One useful manual test: enter the existing save without resetting, explore previously unseen terrain for about2–3minutes, Save and Quit, reopen once, verify audio and PC LAN joining, then Quit Game normally. F7 is optional FPS and F8 remains safe720p recovery. No resolution exercise or heavyweight diagnostic rerun is requested. If it freezes or returns home unexpectedly, leave FTP enabled and preserve that state; collect every session separately before another build.
