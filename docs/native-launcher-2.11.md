# OrbisCraft 2.11 — demand-backed GPU memory candidate

Native base PS4, firmware 11.00. Private development candidate; physical 2.11 rendering and sustained stability are **not verified**. No FPS improvement claim. Do not call this crash fixed until a real run and its logs establish that.

## Preserved 2.10 FINAL failure

Collection: `G:/OrbisCraft-Builds/native-launcher-console-2.10/all-20261024T084702618570Z/receipt.json` — 462 whitelisted files, zero collection errors, no growing files. Each run remains separate. Exact outcome: `artifacts/native-launcher-2.10-outcome-v1.json`.

Completed 2.10 FINAL session 1792831012356698 binds build a21029f9-e9e0-4d27-89dd-22547d5e7476 and the delivered final-v2 package. This is a Java-reported render failure followed by requested exit -1, with a zero-byte native fault file; it is not evidence of a native segmentation fault or Java heap OOME. The first terminal exception is `IllegalStateException: Orbis GPU buffer allocation failed: requested=21530880 actual=0`, in Sodium arena growth/pending chunk uploads. All dimensions were saved at 08:46:15.

The smaller ImmediatelyFast ring **was active**: requested 256 MiB, actual 64 MiB. MakeUp was enabled during startup, but the final crash report says shaders **off**. Do not blame the user or prescribe turning off shaders as the root fix.

The first VA refusal requested 23,494,656 bytes in a 1,040,171,008-byte public aperture. Live ranges occupied 858,332,912 bytes, total free space was 181,838,096 bytes, but the largest hole was only 22,937,600 bytes. Later the minimum 21,561,344-byte reservation exceeded the then-largest 21,200,896-byte hole. Physical allocations also failed: 33 refusals, raw -2147352541, tracked direct-memory peak 4,794,908,672 bytes versus 4,831,838,208 capacity. These are separate physical exhaustion and virtual fragmentation observations. The exit census of 272,384,000 free bytes / 103,792,640 largest span follows partial cleanup and is not peak headroom.

Mesh snapshot: 66 arenas; 388,252,072 used and 421,110,144 allocated bytes; 499 resizes, four failed transactions, 2,082,856,512 bytes copied. The backed Java reservation remains 2,164,260,864 bytes. A smaller Java Xms does not undo that physical reservation.

## Implementation

The legacy adapter physically allocated an entire 1 GiB ONION window and additionally allocated GARLIC backing over VRAM BO ranges, retaining the underlying ONION allocation until process exit. That duplicates backing and fixes the graphics VA aperture near 1 GiB. Two-ended placement and the smaller temporary upload ring do not remove that physical duplication.

New original source: `native/launcher-v211/gpu_demand_memory.h`, wired into `ac_orbis_drm.c`.

- Reserve a **2 GiB virtual address window**, aligned within one 4 GiB address32 window, using public OpenOrbis declarations. This is not a 2 GiB physical allocation or map.
- Before GPU use, sequentially try one 16 KiB ONION and one 16 KiB GARLIC page at the same reserved location: checked fixed map, guarded CPU protection query, write/read sentinel, replacement by an inaccessible reservation, then physical release. CPU tests do not establish GPU access or completed rendering.
- Physically back the exact private driver slice, **33,570,816 bytes**: one 16 KiB label page plus sixteen 2 MiB command-buffer slots. A compile-time equality check binds this size to the actual driver layout.
- Back each live BO with exact page-rounded physical memory, ONION for CPU-oriented GTT or WC_GARLIC for VRAM as before. Maintain requested GPU map permissions and existing submit store fences. No invented overall 1 GiB GPU cap and no reduced render distance.
- Track ownership with monotonic mapping-lifetime IDs, independent of recycled BO handles or pointers. Reject unsupported aliases and bounds/alignment errors explicitly.
- Preserve the latest-submission completion checks and retirement/VA lock order. Replace a completed BO mapping with an inaccessible reservation **before** returning its physical pages. If revoke/release fails, retain its queue entry and VA; if the queue is full, refuse early release. Unexpected FIXED addresses are quarantined until process exit.
- A clean unsupported startup preflight may use the retained legacy adapter with an explicit failure marker. Uncertain cleanup stops initialization rather than mixing allocators. A fallback run is not a verification of the new mode.
- Emit `orbis-demand: enabled=1 ...` only after the CPU preflight. Coarse ten-second/failure telemetry records live/peak ONION/GARLIC backing, allocation/map/reserve/release errors and raw codes. `virtualWindow` is address capacity, **not available physical RAM**; private bytes and live backing are reported separately. Use the existing process census for actual pool availability.

Only `ac_orbis_drm.c.o` changes in the delivered RADV archive relative to 2.10. All other archive members are byte-checked; the original delivered object is reproduced byte-identically before substitution. Other linked native archives remain unchanged. `launcher-gpu-demand-2.11-v3.json` binds the final native policy; earlier v1/v2 native-policy and build-v1 receipts are internal, superseded candidates, never requested for installation.

All game-side Java helpers remain byte-identical to 2.10 apart from version strings. This includes the working controller batching, 208 whole-vertex/index mesh alignment and transactional resize, 206 framebuffer replacement and resolution path, genuine 49-mod pack and Controlify, smaller 64 MiB upload ring, screenshots, C1, 2 GiB heap, audio/network stack and save algorithms. No worlds/configuration are modified remotely. Rescue PSJV00003 and prior launcher packages remain available.

## Checks and reproducibility

Run `python native/launcher-v211/build_demand_memory.py`, `verify_demand_memory.py`, then `build.py v2`. Existing named receipts are immutable: a rebuild needs fresh revisions and rebound validators, not overwriting evidence. Outputs go to G:/OrbisCraft-Builds. Do not run historical rebuild scripts or `prepare_benchmark_copies.py`.

The native reference exercises every one-shot bootstrap API failure, partial-map/revoke/release failures, duplicate and unknown owners, bounds, broken FIXED behavior, repeated mixed-domain lifetimes, and release-before-revocation detection. A second fixture executes the **actual production drain and unmap functions**, testing incomplete latest GPU completion, queue overflow, failed cleanup, orphan mappings blocking VA reuse and lock balance. Kernel APIs and GPU labels are host fixtures, not physical PS4 execution. Native/Java build, genuine upstream FO49 Knot/Mixin, mesh sentinel/rollback, upload ring wrapping, screenshot, UI/input, authentication redaction/handoff, archive and TLS/module regression results are separately bound to the final build.

Packaging checks PKG crypto, SELF/lifecycle/TLS structure, extracted bytes, own 96-byte keystone, all 49 genuine mod JARs, no fixture classes, no proprietary Minecraft client/assets, and full FTP SHA-256 readback. These prove delivery integrity, not gameplay stability. Source/object receipts cover the new change; inherited whole-engine provenance is still partial, not a clean public build claim.

Public API research references, not physical proof and no implementation copied: [OpenOrbis libkernel declarations](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/master/include/orbis/libkernel.h), [shadPS4 kernel memory implementation](https://github.com/shadps4-emu/shadPS4/blob/main/src/core/libraries/kernel/memory.cpp). Emulator semantics require real-console validation.

## Next physical test

Only after upload/readback verification: install `/data/pkg/OrbisCraft-Launcher-2.11.pkg` manually. Open existing Bench 204 Fabric Smooth with unchanged settings. Explore for 3–5 minutes, check geometry/controller/audio, then Save and Quit/reopen if stable, and Quit Game. No new world, reset, screenshot or resolution exercise. Leave a failure visible with FTP enabled. Collect every new v211 session and verify whether demand mode actually enabled, the exact first failure, physical/VA headroom, submitted/completed GPU work and save/exit markers. Do not infer stability from reaching the menu.

## Delivered candidate

Final build **bcfe96d1-a2a9-4a32-9681-230297e21fd0**, build/package/reference revision **v2**, native-policy **v3**. Local package `G:/OrbisCraft-Builds/native-launcher-package-2.11/run-20261024T090858348919Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`.

Uploaded `/data/pkg/OrbisCraft-Launcher-2.11.pkg`, **831,651,840 bytes**, SHA-256 **7745d4929098d98ffa9e4a35a0122124efcac823feaf3c046529c22923902e1f**. Full console readback matches. 1,953 extracted payload checks, crypto, own keystone, source/payload preservation and final PC regression checks pass. Delivery receipt `artifacts/native-launcher-delivery-2.11-v2.json`. Installation, GPU execution and sustained gameplay of this candidate remain **physical test pending**.
