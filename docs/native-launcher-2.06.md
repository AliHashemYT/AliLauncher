# OrbisCraft 2.06 — graphics allocation and framebuffer recovery

Native base PS4 / firmware 11.00 candidate. **2.06 physical results are pending.** The user reports 2.05 chunk generation feels decent, but geometry is corrupted before any resolution change; fullscreen/resolution changes can be ignored and a retry crashed. Preserve the chunk queue policy and controller FPS fix. No new terrain, distance, heap, worker-count or renderer rewrite.

## Physical 2.05 evidence

All 260 whitelisted files were preserved separately at `H:/PS4-Java-Builds/native-launcher-console-2.05/all-20261024T045745920146Z/receipt.json`, with no collection errors or changing file sizes. New run **1792817244211779**, verified build **df391bc9-b886-4b75-aff8-cc70a63590ca**. Sanitized diagnosis: `artifacts/native-launcher-2.05-outcome-v1.json`.

| Console evidence | Observation |
|---|---|
| First native GPU-address failure | Request 20,742,144 bytes; arena 1,040,171,008; live 978,050,800; free 62,120,208; largest hole 13,795,328; retired 0 |
| First OpenGL storage OOM | 04:53:21, render thread, `glBufferData` |
| Following geometry corruption | `glCopyBufferSubData` attempts copies into/from zero-sized buffers |
| Fullscreen failure | 04:55:18, depth and RGBA texture allocation OOM, then `GL_FRAMEBUFFER_UNSUPPORTED` in RenderTarget resize through Window fullscreen toggle |
| Error counts | 514 GL OOM, 3,844 invalid-value, 88,028 incomplete-framebuffer operation messages |
| Native sampling | 50 samples; recorded dimensions remain 1280x720, native resize-success/failure counters 0 |
| Exit evidence | Empty native fault file, no game-exit JSON. A normal exit or precise terminal native fault is **not** established |

This is confirmed finite GPU-address capacity/fragmentation followed by invalid storage use. It is not proof that every earlier visual defect has this cause. Java heap headroom does not provide GPU address space. The first failure has free space overall but no sufficiently large contiguous address span. No physical-allocation failure is recorded in the associated census. Driver timed-syncobj expiry messages are separate from the wrapped Vulkan fence counter; they alone do not prove a permanently hung GPU.

All 2.05 dimension samples are 720p. Successful native 900p/1080p output is not established by this run. No controlled chunk-speed or FPS improvement is claimed from different workloads or the user's subjective report.

## Repairs

`native/launcher-v206/fabric/GraphicsPatches.java` accepts only exact original hashes from `GraphicsHashes.java`, before normal Fabric Mixin transforms. Genuine FO 5.2.8's 49 JARs stay byte-identical. Signed Vanilla game classes are still read through JarVerifier with their signers. Unknown bytes remain original and produce an explicit skipped-patch message.

- Sodium region arenas start with one quarter of their previous **unused reservation**, then grow as needed. The absolute growth increment remains the previous size. No mesh data is dropped, render distance reduced, graphics preset changed, GPU cap imposed, or fixed driver arena enlarged. Actual memory savings and any reallocation cost require the physical test.
- `GpuStorage` validates actual GL buffer storage before Sodium updates its Java size metadata. Both arena allocation and fallback staging uploads are covered. On a failed store it performs one pressure-only completion/retry; persistent failure is an explicit Java error. It cannot continue copies into nonexistent storage. This does not manufacture allocation success or guarantee unlimited terrain fits.
- `SodiumArena` allocates the replacement before mutating live offsets. Failed allocation/copy restores offsets and links and releases only the replacement. Successful copies commit before deleting the old buffer. Original segments, vertex/index bytes, frees and normal GPU ownership remain intact. No GPU copy or completion signal is skipped.
- `FramebufferGuard` retains a valid same-sized framebuffer during fullscreen-state toggles. For a real size change, the old attachments remain alive until vanilla's replacement allocation and completeness checks succeed. Failure deletes the partial replacement and restores the old state. A failure on the actual main target requests the old native window size; failure on another target remains explicit and cannot resize the console to a shadow texture's dimensions. All GL operations stay on the original render-thread path.
- Coarse `GPU_STORAGE` counters expose mesh used/reserved bytes, resize transactions, failed allocations and framebuffer rollback. They are non-atomic observations, not total graphics memory accounting or pixel proof. No per-block disk logging is added.

The existing native EGL/VideoOut/WSI rollback remains in place. The repair addresses the confirmed Java framebuffer destruction under memory pressure; it is not a new claim that host EGL fixtures prove HDMI output. Broader physical resize defects remain possible until tested.

## PC verification and limits

Final source/build binding is **2.06-v3**. Internal v1/v2 were never uploaded. `launcher-graphics-reference-2.06-v3.json` executes the genuine transformed Sodium constructor and original segment objects with byte-store CommandList doubles: injected allocation and copy failures, offset restoration, no premature old-buffer deletion, preserved sentinel bytes and invalid-capacity rejection. Separate GL/GLFW boundary fixtures exercise framebuffer and staging failure recovery; fixture classes are excluded from the packaged bridge. They are not PS4 rendering tests.

Real FO49/Knot/Mixin verification resolves the patched framebuffer classes, executes their state bridge, and verifies genuine Sodium classes. The signed Vanilla loader verifies nine classes and executes the same bridge. Existing real Controlify/ImmediatelyFast 10,000 batching pairs, fair queue/cancellation, auth/redaction/TLS/storage/input and package checks remain separately bound. No physical 2.06 pixels, FPS, memory reduction, resolution change or save/exit pass is claimed before the user tests it.

Native driver, GLFW, input/audio/network and C1 VM archives match delivered 2.05. The 2 GiB physically backed heap, settings, genuine mods, calibrated DS4 identity and all save directories remain. No benchmark copies are reset or overwritten. Standalone rescue **PSJV00003** and the previous packages remain available. Public reproducibility of every historical whole-engine dependency is still incomplete.

## Focused physical test

Use the progressed **Bench 204 Fabric Smooth** copy. First keep resolution/distance unchanged and check geometry while moving and breaking blocks briefly. Save and Quit before testing 720p → 900p → 1080p → 720p and F11 at the title; F8 retains the native 720p recovery path. Note ignored changes, black output or errors. If stable, reopen once and confirm audio/controller response, then Quit Game normally. Do not reset original worlds or run fresh world generation. Leave any error/freeze visible with FTP enabled.

Delivery target is `/data/pkg/OrbisCraft-Launcher-2.06.pkg`. Only the final package/delivery receipt and later confirmed paragraph establish upload and full-file SHA-256 readback. No automated console installation or control is performed.

## Delivery confirmed

**`/data/pkg/OrbisCraft-Launcher-2.06.pkg`** — **829227008 bytes**, full-file SHA-256 **`41efb2eb9138b7bf07ceb67811ec6d9ac61cc546ef38e653263137f8674f4fb8`**. Final native/Java build **2.06-v3**, ID **47d62217-96cb-461d-b4b8-5af717214f19**. Package crypto, all **1910** extracted payload comparisons, own application keystone,49 genuine mod JARs and fixture exclusion passed. Full FTP readback passed at192.168.1.18:2121; no installation, launch or console input performed. All physical2.06 graphics, memory-saving and resolution results remain pending. Local package: `H:/PS4-Java-Builds/native-launcher-package-2.06/run-20261024T051836093382Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`. Internalv1/v2 were never uploaded. Host collector/README/test-note and finalizer updates after packaging are handoff maintenance; compiled runtime and its consumed source bindings remain exactfinalbuild-v3.
