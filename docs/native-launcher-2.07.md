# OrbisCraft 2.07 — reduce mesh allocation and copy churn

Native base PS4, firmware 11.00. This is a focused terrain-streaming/memory candidate, not a new renderer or world-generation algorithm. **Physical 2.07 performance and stability are unverified.** Preserve the working 2.06 resolution repair and the controller FPS fix.

## Physical 2.06 result

The user confirmed resolution switching is fixed, then clarified that “chunks very bad” means **very slow terrain appearance**, not confirmed visual corruption. The game returned to the launcher. The new run is **1792819716239046**, bound to build **47d62217-96cb-461d-b4b8-5af717214f19**. All 288 whitelisted diagnostic files were archived separately, with no retrieval errors or changing sizes:

`H:/PS4-Java-Builds/native-launcher-console-2.06/all-20261024T053450202916Z/receipt.json`

Sanitized diagnosis: `artifacts/native-launcher-2.06-outcome-v1.json`. Read-only aggregate analysis and parser checks: `artifacts/launcher-streaming-analysis-reference-2.07-v1.json`. No account/vault/SaveData payloads were collected.

| Evidence | Observed result |
|---|---|
| First fatal Java exception, console 05:33:20 | `IllegalStateException: Orbis GPU buffer allocation failed: requested=54931200 actual=0` |
| Fatal path | `GpuStorage.allocate` → `SodiumArena.resize` → Sodium arena upload → pending chunk uploads → Minecraft crash handler |
| Shutdown | Actual JVM exit hook, requested exit **-1**; no termination signal, gameplay deadline disabled, empty native fault record |
| Mesh storage | **638** resize transactions; last live sample 54 arenas, 232,466,856 used bytes / 243,475,024 allocated bytes |
| GPU logical allocations | 889,737,248 live / 968,892,448 peak bytes; 14 recorded failures; cumulative allocated 6,447,906,880 bytes |
| Physical direct-pool census | Capacity 4,831,838,208 bytes; free 107,446,272 bytes across 29 spans; largest span **24,690,688** bytes |
| Physical backing | Java held 2,164,260,864 bytes; GPU-accessible mapped 1,723,072,512 bytes; 22 recorded direct allocation failures, raw code `-2147352541` (`0x80020023`) |
| Native GPU-address failure example | Requested 39,780,352 bytes; fixed arena 1,040,171,008; free 81,223,952; largest hole 36,765,696 |
| Presentation | Successful native transition and confirmation counter; window/GLFW/EGL/viewport and Java target **1920×1080**, no resize failure or rollback recorded |
| Prior corruption cascade | No recorded `GL_INVALID_VALUE` or incomplete-framebuffer operation messages in this run; the checked storage failure stopped invalid copies |

This establishes a checked Java crash caused by unavailable mesh storage, not an arbitrary timer or proven native signal. Both physical-memory pressure and fragmented finite GPU address space are recorded. A free-total number is not a sufficiently large contiguous span. Logical Vulkan allocations are not total physical GPU memory. The 1 GiB scanout-mapping classification overlaps the GPU arena; **do not add it again**. This is not evidence supporting a larger Java heap.

The complete session's inclusive concurrent mesh-rebuild CPU total is 138.714 seconds over 1,078 calls, versus 50.327 seconds over 157 noise calls. These overlapping totals are not per-chunk elapsed times or proof that all slow delivery is meshing. Queue/dependency waits, the integrated server and memory pressure remain relevant. The last queue observation includes 1,202 dequeued jobs and roughly 535 ms maximum queue wait. No matched route/FPS or world-entry speedup is established.

## Changes

### Mesh growth

`native/launcher-v207/fabric/MeshGrowth.java`, `SodiumArena.java` and the exact-hash `GraphicsPatches.java` adapter replace repeated small fixed growth with bounded geometric growth. A larger arena grows by approximately 25%, limited to 4 MiB per speculative step. An aggregate **32 MiB speculative-spare allowance** prevents this policy from accumulating unlimited unused padding. Required live geometry remains unrestricted by that allowance. When scattered free segments already provide enough total capacity, compact at the same capacity rather than enlarge unnecessarily.

The old live buffer remains available until the replacement allocation and original segment-copy path succeed. If speculative capacity fails its actual GL storage check, release the failed replacement and retry the minimum required capacity. Persistent failure remains an explicit error; arbitrary copy or logic exceptions are not swallowed. The previous storage validation, offset/link restoration, GPU completion and lifetime rules remain. No chunks, indices, vertices, lighting or save data are discarded.

Coarse `GPU_STORAGE` observations add copied bytes, resize wall time, same-capacity compactions and padding-fallback counts. They do not issue per-frame/per-chunk disk writes. Weakly registered arenas may remain observable until GC; the spare tally is conservative and non-atomic, not a physical-free-memory oracle.

### Unused native buffer cache

The pinned Zink source already retries allocation after cache cleanup. That behavior remains. The candidate changes the **unused reusable BO cache** from `total_mem/8` to `min(total_mem/8, 32 MiB)`, retaining original eviction, synchronization and ownership paths. This is **not** a cap on live GPU resources or a hard 1 GiB graphics budget. Coarse cache bytes/count observations are rate-limited to ten seconds.

`native/launcher-v207/build_zink_cache.py` reproduces the original `zink_bo.c.o` byte-for-byte before compiling the patch. Exactly that member changes in Gallium; the other **856** archive members remain identical. `artifacts/launcher-zink-cache-2.07-v1.json` binds the source, commands, objects and derived archive-set identity. The RADV allocator/VA/alignment policies are unchanged. The driver arena's physical backing/memory-type architecture is not rewritten, and no claim is made that every source of memory pressure is solved.

### Preserve the baseline

`FramebufferGuard.java` is byte-identical to physical-tested 2.06. The 2.05 fair chunk queue, worker count and Vanilla async call path remain. All 49 upstream FO/Controlify JARs, the fixed ImmediatelyFast controller batching, byte-identical controller migration/identity, C1, audio, network, auth, 2 GiB physically backed Java reservation and user settings remain. No new world snapshots are created or progressed copies reset. Rescue **PSJV00003**, prior launcher packages and original worlds remain available.

## PC checks and limitations

Final runtime build: `artifacts/native-launcher-build-2.07-v1.json`. Genuine pinned Sodium methods and original segment objects are exercised with CPU byte-store CommandList fixtures. For identical 1,024 uploads of 4,096 bytes:

| Controlled CPU replay | Previous growth | Candidate growth |
|---|---:|---:|
| Allocations | 253 | 17 |
| Mesh bytes copied | 534,675,456 | 18,407,424 |
| Peak fixture backing stores | 8,372,224 | 8,583,066 |

This establishes preserved bytes and less allocation/copy work **in the replay**. It does not establish PS4 FPS, terrain latency, peak physical memory or a matched exploration speedup. Extra spare capacity has a cost, measured here rather than hidden. Additional injection checks prove speculative allocation failure falls back to minimum capacity without destroying the old mesh. Prior allocation/copy failure, sentinel, offset and framebuffer rollback checks pass. Native unused-cache arithmetic boundaries pass.

Real FO49/Knot/Mixin verification, signed Vanilla class verification, genuine Controlify/ImmediatelyFast batching, queue fairness/cancellation, native input/UI/store/auth/TLS/archive/resource integration checks pass separately. GL boundary fixtures are test-only and excluded from the runtime bridge. These checks do not prove console HDMI output or gameplay. Whole historical engine public-build provenance remains partial; this is not a clean-public-build or release-ready claim.

## Focused console test

Install only `/data/pkg/OrbisCraft-Launcher-2.07.pkg` after the delivery receipt confirms full readback. Use the progressed **Bench 204 Fabric Smooth** world, the same current resolution/distance/settings and a matching 2–3 minute exploration route. Observe terrain appearance, severe frame stalls, visual errors, sound and controller response. If stable, Save and Quit, reopen once and Quit Game. **No repeat resolution exercise, reset, fresh-world generation or original-world replacement is needed.** Leave an error/freeze visible with FTP enabled. No console input/install/launch is automated.

Package crypto, extracted-payload comparisons, own keystone and full FTP SHA-256 readback must pass before requesting this test. A later delivery paragraph binds the exact file and hash. Physical 2.07 throughput, memory reduction and save stability remain pending until tested.

## Delivery confirmed

**`/data/pkg/OrbisCraft-Launcher-2.07.pkg`**, **827,392,000 bytes**, SHA-256 **`63b64358084cf72ab4366a1fba0cdb7ed93db2c7e42db6cbdd9d4fcd315c7515`**. Build **c5e9f115-856a-4f20-803f-31c4e2145122**, final runtime revision **2.07-v1**. Crypto validation and all **1,895** extracted-payload comparisons pass. The own 96-byte application keystone, all 49 genuine mod JARs, final bridge and fixture exclusion pass. Comparison against delivered 2.06 finds no added or removed non-source payload: only the executable, bridge, SFO and three build/readme/manifest files change. The lower file count is in accompanying source/evidence material, not removal of runtime files.

Full FTP readback at **192.168.1.18:2121** matches the package size and SHA-256 (`artifacts/native-launcher-delivery-2.07-v1.json`). No console installation, launch or input was performed. Local package: `H:/PS4-Java-Builds/native-launcher-package-2.07/run-20261024T055259286785Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`. Package/keystone/preservation/delivery receipts are authoritative. Post-package host verification, finalizer and delivery documentation updates do not change the compiled runtime or its consumed source bindings. Physical 2.07 results remain pending.
