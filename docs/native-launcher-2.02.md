# OrbisCraft 2.02 â€” controller compatibility and GPU allocation candidate

Native base PS4, firmware 11.00. This candidate preserves 2.01 and the standalone rescue app. It is **not a physical PS4 pass** until the next manual test. No world files or console settings are changed by building or uploading it.

## Preserved physical evidence

All three 2.01 gameplay runs are archived separately in `H:/PS4-Java-Builds/native-launcher-console-2.01/all-20261024T001012693626Z/`. Their receipt and analysis are bound by `artifacts/native-launcher-2.01-outcome-v1.json`.

| Run ID | Controlify missing-class exceptions | GPU device-VA failures | Last telemetry time |
|---|---:|---:|---:|
| 1792798608190092 | 1110 | 6232 | 846.861 s |
| 1792799497185220 | 130 | 30 | 504.014 s |
| 1792800045187572 | 204 | 564 | 332.600 s |

The user physically confirms FO gameplay, improved FPS relative to Vanilla, genuine controller input, Generic controller identification, input-active FPS collapse, missing/flickering faces, and a PS4 error screen. These are user observations, not PC results.

No run contains a normal Minecraft exit record. The native fault files are empty; no fatal JVM stack or signal/address was captured. **The exact cause of the reported PS4 process crash remains unresolved.** The second run separately ends with the render thread waiting inside a Netty promise after the world cleared; that does not prove the cause of another run's PS4 error screen.

## Changes

### Real Controlify and ImmediatelyFast

Controlify 1.6.0 calls `net.raphimc.immediatelyfast.feature.batching.BatchingBuffers`, but the installed IF 1.2.1 implementation is relocated under `fabric.net.*`. This produces repeated exceptions from Controlify HUD rendering. The installed IF exposes a real public API.

The new loader derives `fabric-loader-0.16.14-orbis.3.jar` from the previous Orbis loader. Exactly two raw-byte call sites in `KnotClassDelegate.getPreMixinClassByteArray` invoke `ModCompatibility.transform` before normal Fabric/Mixin processing. Only exact SHA-256 matched Controlify classes are adapted. Every unrelated class and unknown class revision remains unchanged.

Two Controlify batching methods now invoke `ImmediatelyFastApi.getApiImpl().getBatching().beginHudBatching/endHudBatching`. They call real batching behavior; errors are not suppressed and neither mod is disabled. All 49 upstream FO mod JARs retain their bytes. No custom controller mod is added.

### DualShock identity

The second adapter returns Controlify's own `ControllerType` with `dualshock4` theme only when the native bridge reports **all three**: name `Orbis DualShock 4`, the existing Orbis virtual GUID, and a valid GLFW standardized gamepad mapping. Other devices keep the original HID/SDL discovery route. USB vendor/product IDs are not fabricated. Controlify still runs its genuine GLFW gamepad driver.

Existing mappings/calibration are preserved. Touchpad click remains the standardized Back input. Public OpenOrbis headers expose `scePadSetVibration` and sampled orientation/touch fields, but this Controlify GLFW path does not supply SDL rumble/gyro capabilities. Rumble, gyro, absolute touch, battery and hotplug behavior are **not newly claimed as verified**. The old per-launch configuration migration is byte-identical to 2.00.

### GPU address exhaustion and resource lifetime

Real logs show `out of device VA`, `GL_OUT_OF_MEMORY in glBufferData`, then copies into zero-sized buffers; the first run also fails swapchain recreation with `VK_ERROR_OUT_OF_DEVICE_MEMORY`. This is consistent with missing geometry and is a confirmed allocation failure path. It is not proof of every visual artifact's cause.

The driver reserves a fixed 1 GiB address arena. Its budget differs from physical direct memory and Vulkan logical allocations. The old first-fit allocator fragmented that arena. A source audit also found that the retirement function removed retired ranges from the allocation list **before** restoring/protecting their mappings, allowing another allocation to reuse an address while cleanup was still pending.

2.02 changes only `ac_orbis_drm.c.o` in the consumed RADV archive:

- Best-fit placement preserves larger free holes, with exact-address, alignment, 32-bit window and guard-page constraints retained.
- Mapping restoration and access revocation complete under retire â†’ VA lock order before ranges become reusable.
- Allocation first drains already completed retirements. Under actual pressure, one bounded 50 ms GPU wait is permitted only when retired ranges exist, outside allocation locks. A timeout never authorizes reuse.
- Failure logs report request size, live/retired bytes, total free address space, largest hole and retry counts. Periodic information-level samples may depend on Mesa's log filter; allocation failures remain error-level.

The arena size and physical memory types are unchanged. No buffer in flight is intentionally reclaimed. No shader mod is disabled, terrain algorithm changed, resolution reduced or render distance altered.

The original consumed object was reproduced byte-for-byte using its recorded `__DATE__`/`__TIME__` diagnostic strings before applying changes. Every other RADV/WSI archive member is checked byte-identical. The final native identity header records the new actual driver archive hash.

## Memory, timing and remaining work

The three final direct-pool snapshots show approximately 179, 268 and 238 MiB free, with largest spans 149, 126 and 206 MiB respectively. The pool capacity is 4608 MiB. Java physically holds about 2064 MiB for the 2048 MiB heap reservation and alignment. In the second run, four 128 MiB direct allocations fail with native code `-2147352541`; the largest observed free span is only 126 MiB at the final sample.

GPU mapped bytes, scanout mappings and Vulkan logical bytes overlap; **do not add them together**. No 3â€“4 GiB heap, hard 1 GiB GPU cap or new physical capacity claim is introduced.

All runs show six allowed cores and a Java processor cap of four. The cumulative native event-poll wrapper averages about 47, 180 and 269 microseconds per call, but excludes joystick getter calls outside that wrapper. It does not exonerate every scePad/JNI operation. Controller-active versus idle performance still needs a controlled physical comparison after fixing the proven exception loop.

Fabric's legacy chunk-stage counters are empty. They cannot rank noise, lighting, meshing or disk stages. Existing render-stack sampling, GC, CPU, allocation and presentation telemetry remains active. **2.02 does not claim a measured world-generation speedup, controller FPS gain, repaired PS4 crash or eliminated graphics artifacts.** Follow-up shared chunk profiling must account for Fabric/Mixin method ownership without breaking transformations. Do not reintroduce method-renaming wrappers indiscriminately.

## PC verification and limits

- Exact placement policy: 30,000 randomized layouts, independent occupied-byte oracle, replay/alignment/bounds and retired-range constraints.
- Exact production retirement function: incomplete fence retains resources; restoration/protection precedes publishing reusable addresses; lock order checked.
- Genuine FO49/Knot/Mixin fixture: actual Controlify methods perform 10,000 paired IF public-API calls; real glyph resources present, injected DS4 bytecode verified, unknown hash untouched. The IF receiver is temporarily replaced by a counting proxy **only in the PC fixture**, restored afterward; no GL rendering or physical controller pass is inferred.
- Existing account/TLS/ownership, native input/UI/store, metadata, file handling, headless YACL Color and package extraction checks are retained.

Native build: `python native/launcher-v202/build.py` (final revision v5). Dependency policy builders and verification scripts live beside it; their immutable receipts bind commands, source, output hashes and limitations. The source includes original public project notices. Historical whole-runtime clean-build provenance remains partial.

## Failure matrix

| Feature | Observed / cause supported by evidence | Implementation | PC result | Physical 2.02 result | Remaining blocker |
|---|---|---|---|---|---|
| Controller-active FPS | Repeated Controlify → old IF package exceptions | Real IF public-API dispatch in two hash-guarded methods | 10,000 actual method pairs, genuine Knot/Mixin pass | Pending | Controlled idle/active FPS comparison |
| DS4 recognition | Native standardized DS4 works; Controlify lacks USB HID identity on Orbis | Exact native name/GUID/mapping → genuine DS4 type/theme | Injected bytecode verified; real glyphs present | Pending | Displayed type, mappings and reconnect check |
| Missing faces | Real GPU VA allocation failures and zero-sized destination buffer errors | Best fit, completed retirement and protection-before-reuse | Exact allocator and retirement tests pass | Pending | Saturation/fragmentation metrics and visual comparison |
| Shared chunk speed | Slow on both according to user; Fabric stage instrumentation empty | Existing sampling preserved; no terrain shortcuts | No speedup claimed | Pending / unresolved | Valid shared stage and end-to-end chunk timing |
| PS4 crash | Error screen, no clean exit record; no captured fatal address | Confirmed defects repaired, fault and per-run evidence preserved | Does not reproduce OS/GPU fatal event | Pending / unresolved | Native/JVM/kernel fatal evidence |

## Next manual PS4 test

Install only `/data/pkg/OrbisCraft-Launcher-2.02.pkg` after its delivery receipt is present. Use the existing FO test instance without resetting worlds. At the title/Controlify page check DS4 name and PlayStation prompts. Use F7 while repeating the same short look/movement sequence first with keyboard/mouse and then with DS4, about 30 seconds each. Treat this as an exploratory input comparison, not a strict matched FPS benchmark. Explore briefly, check missing/flickering faces and audio, then Save and Quit â†’ reopen â†’ Quit Game if stable. Leave a failure state with FTP enabled; do not launch an older build before collection.

Runtime evidence must show both `ORBIS_MOD_COMPAT applied` records, the new actual driver hash and per-run allocation/frame telemetry. A successful upload or PC check is not a physical pass.

## Additional archived-run analysis

`scripts/analyze-launcher-runtime.py` reads sanitized archives without network or save operations, maps intermediary class owners through pinned official mappings, and separates stack observations from CPU durations. Its output is `H:/PS4-Java-Builds/native-launcher-console-2.01/runtime-analysis-20261024.json`. The three 2.01 final GC totals are 8.589, 13.652 and 7.881 seconds; they cover different whole runs and are not matched loading windows. Cumulative WSI completion wait divided by present calls is 7.85, 14.19 and 16.91 ms. This is wait time, not hardware utilization or pure GPU execution time. Sparse stacks do not establish a ranked chunk-stage bottleneck. This supplementary analysis was produced after package staging; it does not change packaged runtime bytes.

## Verified delivery

- Remote: `/data/pkg/OrbisCraft-Launcher-2.02.pkg`
- Size: `824705024` bytes
- SHA-256: `f5cca182b6d5dbbbbb723026a46820932cbe0de3c4d94bcf409304a2f56c3bf4`
- Receipt: `artifacts/native-launcher-delivery-2.02-v2.json` (full-file FTP readback, installation/launch not performed).
- Native build ID: `1221a039-365f-4981-97d8-5f5ab17cec2f`
- 1849 package payloads verified by extraction; own-app SaveData keystone preserved.
