# OrbisCraft 2.09 — GPU-address fragmentation and screenshot repair candidate

Native base PS4 / FW 11.00. **Final candidate is build/package revision v2. Internal v1 was never uploaded. Physical 2.09 stability and screenshot results are pending.** Preserve the user-confirmed recovery of ordinary rendering in 2.08, genuine FO49/Controlify, controller FPS fix, C1, 2 GiB, audio/LAN and all saves.

## Two real 2.08 crashes, preserved separately

All **364** whitelisted diagnostic files were archived without errors or changing sizes at `H:/PS4-Java-Builds/native-launcher-console-2.08/all-20261024T064807100879Z/receipt.json`. The user reports normal-looking rendering followed by an unexpected return to the launcher. Both runs bind delivered build **683dd511-b915-4d75-a5dd-6fffc0dbd6b0** and request Java exit **-1**. Native fault files are empty. Neither records a Java `OutOfMemoryError`; neither repeats invalid buffer copies. Full sanitized evidence: `artifacts/native-launcher-2.08-outcome-v1.json`.

| Run | First fatal path | GPU-address evidence |
|---|---|---|
| 1792823770257423 | Fabrishot `CaptureTask.onRenderTick` → `MinecraftInterface.resize` to **3840×2160** → secondary framebuffer allocation → `GL_FRAMEBUFFER_UNSUPPORTED` after GL texture OOM | First failed reservation **33,439,744** bytes, arena **1,040,171,008**, live **943,103,728**, free **97,067,280**, largest hole **28,540,928**, retired 0 |
| 1792824112316456 | Pending chunk upload → `SodiumArena.resize` → `GpuStorage.allocate`, final minimum request **31,933,440** bytes, actual store 0 | First failed reservation **34,619,392** bytes, live **943,054,576**, free **97,116,432**, largest hole **28,803,072**, retired 0; checked padding/minimum retries both eventually fail |

The first “4K” dimensions came from the screenshot mod's temporary render-target expansion. They do not establish physical 4K HDMI output. OSHI's unsupported-OS exception occurs while collecting crash-report hardware details; it is not the first gameplay failure. Native syncobj wait-expiry warnings also exist and are retained separately; the wrapped Vulkan fence-timeout counters are zero. No native GPU fault or watchdog termination is established.

Both native censuses record **zero physical direct-allocation failures**. Physical tracked peak is 4,669,276,160 / 4,707,598,336 bytes against a 4,831,838,208-byte direct pool. Exit free totals 252,329,984 / 357,695,488 bytes include partial shutdown and are not steady gameplay headroom. The physically held Java reservation remains 2,164,260,864 bytes. Graphics/scanout mappings overlap backing classifications and must not be added again. These results support addressing finite VA fragmentation first; they do not justify raising the heap or eagerly backing a larger GPU arena.

## Focused changes

### VA placement without more physical memory

`gpu_va_policy.h` places ordinary reservations up to 8 MiB from the high end of a fitting gap and larger reservations from the low end. Small long-lived allocations therefore need not be interleaved throughout repeatedly resized large buffers. This is a placement threshold, **not a memory cap or hard partition**: both groups may use every fitting hole. Required-address requests, alignment, guard pages, no-reuse diagnostics, retirement and GPU completion rules remain enforced.

The arena size, physical allocation/bus types, mappings, resource teardown and fence functions are unchanged. A single bounded VA-layout snapshot is written on the first allocation failure; normal allocations do not produce per-allocation disk logs. A one-time warning identifies the new default policy on hardware. The finite arena still exists; this policy cannot promise success if live storage genuinely exceeds capacity or another fragmentation pattern remains.

`build_placement.py` reproduces the delivered `ac_orbis_drm.c.o` byte-for-byte, then replaces only that member in the retained RADV archive. Every other member, including the 2.03 alignment and WSI changes, remains identical. Gallium/Zink's 2.07 unused-cache archive is unchanged. `launcher-gpu-placement-2.09-v2.json` binds the exact objects, source, header and commands. Internal v1 was superseded during PC review to explicitly retain the no-reuse diagnostic's first-allocation routing; only v2 may be delivered.

### Fabrishot current-resolution capture

Only the exact upstream Fabrishot 1.10.0 `CaptureTask` class hash is adapted, before ordinary Mixins. The first temporary resize is passed through `ScreenshotPolicy`: an upscale request uses the current render dimensions instead. A chat notice and sanitized log state the actual dimensions and that capture upscaling is unsupported in this build. Smaller capture requests retain their original dimensions. Both original restore calls, native PNG/STB writer, filenames and callbacks remain. Standard **F2** and ordinary 720p/900p/1080p fullscreen controls are not hooked by this change. No 4K success is fabricated.

### Preserve working behavior

The actual `MeshGrowth` and `SodiumArena` sources/classes match 2.08, retaining whole-vertex/index alignment. `FramebufferGuard`, checked storage, controller batching, DS4 identity/migration, fair mesh scheduling, heap and user graphics settings remain. Upstream 49 mod JARs are identical. No instance, original world or progressed Bench 204 copy is reset, moved or overwritten. Rescue PSJV00003 and earlier packages remain available.

## Verification and limits

PC checks pass: 30,000 allocator layouts; a deliberately synthetic mixed-lifetime fragmentation case using the actual failed reservation size; and the exact production allocation function with default/no-reuse routing, required addresses, guard pages and incomplete completion. The old policy fails that synthetic case and the candidate fits it. **This is not a captured PS4 allocation sequence or a measured console improvement.** Mapping/retirement source is compared byte-for-byte with 2.08.

The actual delivered 2.07 bridge still reproduces misaligned mesh addressing; the retained 2.08 helpers pass the genuine Sodium arena/vertex-format test with no bad addresses. Genuine FO49/Knot/Mixin resolves the new Fabrishot hook, signed Vanilla checks pass, and isolated screenshot fixtures verify the real class transform, dimension handling and notice dispatch. These fixtures do not prove a console image was written. Existing controller/ImmediatelyFast, input/UI/store, authentication/TLS, archive and resource checks remain bound to final build **2.09-v2**.

Package crypto, extracted bytes, own keystone, fixture exclusion and full FTP SHA-256 readback are required before the manual test. Historical whole-engine clean public-build provenance remains partial. Physical 2.09 memory stability, rendering, capture and performance are unverified.

## Short console test

Install only the final `/data/pkg/OrbisCraft-Launcher-2.09.pkg`. Use **Bench 204 Fabric Smooth**, unchanged settings, and explore for 3–5 minutes. Check terrain, controls/audio and unexpected exits. If stable, Save and Quit and reopen. An optional **F9** after saving tests Fabrishot at the current resolution; its notice must identify the real size. F2 remains the standard screenshot path. No reset, new-world generation or repeat resolution exercise is needed. Leave a failure visible with FTP enabled and avoid opening an older build before log collection. No automated console control/install/launch is performed.

## Delivery confirmed

**`/data/pkg/OrbisCraft-Launcher-2.09.pkg`**, **829,161,472 bytes**, SHA-256 **`a574ebb011b4b91b8f2c824a8d53c5c946c0325607c5ad1dfaeb5f2d594e8e68`**. Final build ID **860cea33-d01c-40cc-9b3b-d3ea727860d6**, build/package/keystone/delivery revision **v2**. Crypto validation and all **1,915** extracted-payload comparisons pass. Own application keystone, 49 identical mod JARs, final screenshot helper and fixture exclusion pass. No non-source payload is added/removed relative to 2.08; only executable, bridge, SFO and three build/readme/manifest files change.

Full FTP readback at **192.168.1.18:2121** matches the size and SHA-256 (`artifacts/native-launcher-delivery-2.09-v2.json`). Local package: `H:/PS4-Java-Builds/native-launcher-package-2.09/run-20261024T070928789818Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`. No installation, launch or console input was performed. Final source/evidence are bound by `native-launcher-handoff-2.09-v2.json`. Post-package host verification/finalizer and delivery-document updates do not modify the compiled runtime. Physical 2.09 stability, screenshots and performance remain pending.
