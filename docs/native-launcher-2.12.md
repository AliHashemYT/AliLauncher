# OrbisCraft 2.12 — repair the rejected graphics reservation

Native base PS4 firmware11.00; private development candidate. Physical212 GPU execution, memory savings, shader support and sustained stability are **not verified**. The delivered211 source/package remains immutable and available, as does standalone rescue PSJV00003. No worlds, instance settings or mod JARs are changed remotely.

## Three separate physical211 sessions

Archive `G:/OrbisCraft-Builds/native-launcher-console-2.11/all-20261024T094038319401Z/receipt.json`: **550 stable whitelisted files, zero errors**. Full bindings and measurements: `artifacts/native-launcher-2.11-outcome-v1.json`. All3 games bind211 build **bcfe96d1-a2a9-4a32-9681-230297e21fd0**. Startup/frontend sessions are retained separately, not treated as extra gameplay tests. Account/vault/SaveData/token payloads were not collected.

| Game run | Setting / attribution | Outcome | Actual first terminal path |
|---|---|---|---|
|1792833543297507|16 chunks per user report; shader off in crash report|Java exit -1, native fault file empty|Sodium arena growth: GPU buffer requested43,787,520, actual0|
|1792833894331918|MakeUp-UltraFast9.6 shader Apply, directly recorded|Java exit -1, native fault file empty|Texture GL_OUT_OF_MEMORY, then failed Sodium staging-buffer map while Iris reloads|
|1792834456331305|10 chunks per user report, shaders off in log|Original game stop, normal exit0|No Vulkan or direct physical allocation failures|

Per-run render distance was not independently captured; do not present the user-reported16/10 settings as instrumented values. Shader attribution and exit codes are directly recorded. All3 include save-completion markers. No Java heap OOME or nonempty native-fault record is present. The JNA/OSHI native-library warning appears even in the successful session and is **not** the first terminal error. "Ticking current controller" in the shader crash describes which UI callback invoked Apply, not evidence of the old controller-polling FPS regression.

**Critical correction:** no run exercised211 demand-backed GPU memory. Every driver says `orbis-demand: startup-rejected stage=1 raw=0x80020016 reservationHeld=0 legacyFallbackAllowed=1`. The initial call used NULL hint,2GiB length,2GiB alignment,flags0; the console returned EINVAL and211 used its legacy1GiB fully backed arena. The evidence does not isolate which argument the kernel refused. No211 RAM-saving or demand-path GPU pass may be claimed.

The16-chunk failure's first VA refusal requested46,710,784 bytes; public aperture1,040,171,008,live827,580,144,free212,590,864,largest39,370,752,retired0. Three direct physical refusals were also recorded. Physical tracked peak4,730,650,624 bytes. Mesh snapshot336,180,968 used /366,823,296 allocated.

The shader run requested8,372,224 bytes with largestVAhole7,634,944; live973,905,648 of1,040,171,008. Eighteen direct physical refusals and52 wrappedVulkan refusals; logicalVk peak972,537,904; direct tracked peak4,795,957,248. Exit census171,868,160 free/largest54,542,336 follows cleanup, not peak headroom. Texture GL_R11F_G11F_B10F allocation failures precede the staging map failure.

The successful run has zero allocation failures; logicalVk peak650,035,232 and direct tracked peak4,556,111,872; all Vk allocations are balanced by exit. Last measured world frame window:36.73FPS,1%low3.74FPS,369intervals overabout10s, including UI/present waits. The last pre-failure world windows are22.68FPS and21.05FPS, but scenes/workloads differ; these are not controlled before/after speed comparisons. All render-thread extent samples report1920x1080 throughGLFW/EGL/viewport; those samples alone do not prove scanout pixel content. Vk andphysical counters overlap and must not be added. The census's scanout/GPU subsets are not independent totals.

## Implemented reservation repair

Original OrbisCraft source `native/launcher-v212/gpu_demand_memory.h` / `ac_orbis_drm.c`:

- Use **nonzero nonfixed address hints and16KiB alignment**. Never use MAP_FIXED to claim an arbitrary initial address or overwrite another allocator's reservation. The kernel's returned address is authoritative, not the hint.
- Check page arithmetic, canonical range and containment in one4GiB high32 address window, as required by this driver's address32_hi policy. Release a successful but unsuitable reservation before retry; if cleanup fails, stop and keep ownership recorded.
- Bound selection to12attempts:4hints per preferred2GiB,1792MiB and1536MiB **virtual** windows. Smaller windows are address-capacity fallbacks, not physical allocations and not advertised extra available GPU RAM. Native logs record exact input hint/bytes/flags/alignment,returnedaddress and rawerror for every initial attempt.
- Retain211's sequential16KiBONION/GARLIC CPU protection/sentinel/revocation preflight; private physical backing is exactly33,570,816 bytes (labels plus16x2MiBstaging), compile-time bound to native layout. Map exact live BO pages on ONION/GARLIC without the legacy whole1GiB backing duplicate.
- Preserve unique mapping IDs, bounds/alias rejection, latestGPU-completion gating, reservation-before-physical-release, failed-cleanup ownership, queue overflow quarantine and VA-reuse protection. CPU preflight cannot establish GPU execution.
- Default212 **does not silently fall back to the known-failing legacy path**. If no checked adapter enables, GPU initialization stops with logged stage/rawerror. An explicit developer-only `ORBIS_DEMAND_ALLOW_LEGACY` environment opt-in can retain the old path for investigation; it is not set by launcher defaults.211/rescue remains the working10-chunk fallback.

No terrain algorithms, draw distance, shader defaults,heap size or worker counts are changed. All actual Java helper bodies beyond version strings, authentic FO49/Controlify JARs, controller FPS repair,208mesh alignment/transactionalresize,206framebuffer/resolution,64MiBuploadring,C1,backed2GiBheap,audio/LAN/saving remain. OnlyRADV `ac_orbis_drm.c.o` changes relative211; the delivered211 object is first reproduced byte-identically, and every other archive member and linked library is checked unchanged.

## Verification and delivery gates

Final native policy revisionv1; build/package/reference revisionv2. Internal build-v1 was not delivered; the byte-preservation audit caught and corrected copied Java line endings before final linking. Native frontend source comparisons explicitly normalize line endings and permit version strings only. Existing frozen receipts may not be overwritten; a rebuild requires a fresh revision and all binding updates. Outputs G:/OrbisCraft-Builds. No benchmark-copy preparation or world reset/move.

`DemandMemoryReference.c` checks nonzero hint/page alignment, all-reservation-refused bounded termination, first-hint rejection/retry, smaller accepted virtual window, kernel returning a cross-high32 range, cleanup failure retention,20one-shot boot failure points, broken FIXED behavior, unknown/duplicate ownership, bounds,200mixeddomainlifetimes and release-before-revocation detection. The second fixture executes the exact production retirement/unmap functions with incompleteGPUwork, cleanup failure,queuefull,orphanVAguard and lock balance. API/GPU-label doubles are **PC only**, not Orbis execution. Existing genuineFO49/Knot/Mixin, mesh/graphics/copy/ring/screenshot, controller batching, UI/input/auth, archive, installer and TLS/module checks must bind the final build. Crypto, extracted bytes, own96-bytekeystone,49modJARpreservation, nofixtures/proprietaryclient/assets and fullFTP SHA256 readback precede a manual installation request.

Public research interfaces: [OpenOrbis libkernel declarations](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/master/include/orbis/libkernel.h), [shadPS4 memory API](https://github.com/shadps4-emu/shadPS4/blob/main/src/core/libraries/kernel/memory.cpp). Emulator validation accepted211's parameters; realhardware rejected them. This difference is why console evidence remains authoritative. No third-party implementation copied. Whole inherited engine public-build provenance remains partial.

## Next physical test

Only after delivery verification, install `/data/pkg/OrbisCraft-Launcher-2.12.pkg` manually. ExistingBench204FabricSmooth, same resolution/graphics, **16chunks with shaders off** to match the ordinary failing workload. No world reset/newworld/screenshot/resolution exercise. Explore3–5min; if stable Save and Quit/reopen and Quit Game. KeepFTP enabled and leave any startup error/failure visible without relaunching. The positive `orbis-demand: enabled=1` marker and actual GPU frames must be confirmed before assigning any result to the new memory path. Shader validation follows ordinary stability; no shader support claim yet.

## Delivered package

Build **f538468c-8e1d-4d03-8e58-1d67ffbcf9de**, final build/package/tests **v2**, native policy **v1**. Local package `G:/OrbisCraft-Builds/native-launcher-package-2.12/run-20261024T095404382884Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`.

Uploaded `/data/pkg/OrbisCraft-Launcher-2.12.pkg`, **831,062,016 bytes**, SHA-256 **d241b5146e7a53e122b960663fae555af2710a0cac3d9f0c7615783d655336e9**; full console readback matches. Crypto, all1,944 extracted payloads, ownkeystone,FO49andlinked-sourcepreservation checks pass. Actual packaged driver/header/test sources match current final inputs. Nativeactivation/GPUexecution/16-chunkstability/shadersremain **physical test pending**. Receipt `artifacts/native-launcher-delivery-2.12-v2.json`; final handoff freezes exact source, receipts and current documentation. Post-package delivery documentation records transfer results without altering the packaged runtime.
