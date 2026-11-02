# OrbisCraft Launcher 2.14 — fragmented GPU backing repair

Private native base PS4 candidate, firmware 11.00. No Linux. Preserve 2.13 as rollback.

## Physical 2.13 result

Full read-only collection: G:/OrbisCraft-Builds/native-launcher-console-2.13/all-20261024T110843567804Z/receipt.json. 608 stable whitelisted files, zero errors. Separate directories retain each run. No private account/vault/token/SaveData contents were retrieved. Completed gameplay run1792839405232368 binds delivered2.13 buildc783e2e9-5ea7-41c0-aa0e-6c2b9a5eb07d. Runs1792839383621605 and1792839993645081 contain startup/front-end records only; no gameplay exit is inferred for them.

The user reports much better behavior followed by return to the launcher. The actual demand allocator and coherent ONION/GARLIC guard preflight enabled, with14,545 GPU submissions and1,411 guard mappings by the failure window. No validation, guard, map, revoke or release errors are recorded. This is real PS4 execution of the2.13 path, not just a PC reference. It does not certify all workloads or sustained stability.

The player joined at11:00:45. At11:05:38 (293seconds later), a45,973,504-byte direct allocation was refused with raw0x80020023/stage12. Seven subsequent46,219,264-byte requests were also refused. Sodium ultimately requested46,206,720bytes of GL buffer storage, received0, and threw IllegalStateException from GpuStorage.allocate during transactional arena growth/chunk upload. GL_OUT_OF_MEMORY is recorded. Java requested exit-1; the native fault file is empty. Server shutdown completed all-dimensions saving at11:06:28. This is an allocation-driven Java exit, not a demonstrated native GPU/JVM fault or gameplay timer. Shaders were off, Fancy and1920x1080 were recorded. No Java heap OOME is shown.

At the first failure sample, the bounded physical scan observed205,586,432free bytes in65spans, largest observed38,830,080bytes, smaller than the46,219,264-byte request. It stopped at128queries, so it is incomplete: these are observed values, not a certified complete pool map. Combined with the actual kernel refusal and single-span allocation policy, fragmentation is the best-supported limitation. Tracked direct peak4,663,918,592bytes versus poolcapacity4,831,838,208; Java physically held2,164,260,864. Exit free memory1,060,323,328bytes is after partial cleanup and cannot establish gameplay headroom. Logical wrapped Vulkan peak1,506,795,552bytes overlaps physical backing and must not be added to it. Mapping-ledger overflow878 means mapped-residency classification is incomplete; allocation tracking is a separate table.

Last three world frame windows:20.96/20.34/26.31FPS,1% lows6.86/5.12/8.33, worst intervals180.806/244.510/133.628ms. They include world UI, present waits/caps and stalls, are not GPU busy percentages, and are not a matched comparison against another build. Spawn preparation recorded38,898ms. No performance gain is claimed for2.14 before a physical comparison.

## Repair

Keep the working monolithic allocation as the normal fast path. ONLY after a contiguous physical allocation is actually refused, attempt smaller physical ranges (initially8MiB, bounded reductions retaining resource alignment) for exactly the same GPU virtual address and requested page-rounded bytes. Obtain all backing before mapping it. The logical BO remains contiguous in GPU/CPU virtual space; the physical ranges may be scattered. No graphics memory cap, dummy allocation, reduced draw distance or skipped mesh is introduced.

The read-only guard maps the first page of the first physical range. Primary BO address/size/owner remain unchanged. Every page must map successfully before success is returned; unknown aliases and overlap still fail. Latest GPU completion remains required. Revoke guard and full primary range before releasing any backing. Partial physical-release failure retains per-piece ownership and the entire VA owner; retries never double-free previously released pieces. An uncertain FIXED contract quarantines backing. Genuine insufficient total memory still fails and rolls back safely; this repair cannot create extra RAM or promise unlimited settings.

Counters separate contiguous refusals from recovered segmented allocations, unrecovered attempts, cumulative/live/peak segment counts and the original refused size/raw code. Existing aggregate rate limiting remains ten seconds; no per-frame/per-piece flushes added.

Correct the telemetry ledger at its actual kernel boundary: successful fixed MapDirectMemory replacements remove old views, and successful fixed ReserveVirtualRange revocations now retire their old views. Failed calls leave the ledger intact. Sequence cutoffs preserve concurrent newer records; errno is preserved. Extend the existing coarse free-span census from128 to512bounded queries. This improves measurement; it does not alter actual memory mappings, game allocation policy or claim all memory is tracked.

## Scope and preservation

Only RADV ac_orbis_drm.c.o is replaced in the native driver archive; the delivered2.13 object is reproduced byte-identically first. All other RADV members and linked native archives are unchanged. The only additional native runtime behavior change is the memory-census wrapper/accounting above, linked via --wrap=sceKernelReserveVirtualRange. Java helper bodies beyond version strings and critical compiled helper classes match2.13. All49 authentic FO/Controlify mod JARs remain identical.

Preserve C1, physically backed2GiBheap, Xms1024MiB,4JavaCPUs/6allowedcores, metadata/code-cache limits,206resolution/1080p/720precovery,208alignedmeshtransactions,64MiBtemporaryuploadring,controllerFPSbatching,audio,TCP/UDP/LAN/login/screenshots/saving. No world/config/instance modifications, benchmark-copy preparation, heap increase, shader-setting changes, renderer rewrite or worker-count change. Original/progressed Bench204 saves and rescuePSJV00003 remain intact. Never run prepare_benchmark_copies.py or reset/move worlds.

## Verification

Host references reproduce2.13's failure for the exact46,219,264-byte rounded request in a pool with enough total memory but only smaller free ranges.2.14 recovers with six physical ranges; every addressed byte and first-page guard sentinel is checked in a mapping model. One-MiB spans, aggregate shortage, each of13kernel calls in the successful pressure path, failed revoke, failed release, partial release retry and broken FIXED quarantine are exercised. The retained RADV create sequence and flag translation plus actual production demand branch execute the real46,206,720-byte request with fragmentation recovery. Actual production retirement/unmap runs with a segmented BO, guard, pending GPU completion and release failure. These use strict kernel doubles, not physical GPU execution.

The actual census wrappers pass5,000fixed-map/reservation cycles without registry overflow, retain views on failed reservation, and retain prior canary/alias/partialfree/race/errno tests. The native executable strictly links. Required final checks include realFO49Knot/Mixin,Controller/input/UI,graphics/mesh/ring/screenshot,auth/TLS/archive/installer and preservation. No PC result establishes PS4 frame rate or segmented-GPU correctness. Full PKG crypto/extraction/keystone/payload checks and FTP SHA256 readback precede manual installation.

Source native/launcher-v214; build.py,build_demand_memory.py; verify_fragment_backing.py(finalv2reference),verify_guard_alias.py,verify_demand_memory.py,verify_census.py. The native policy receipt and executable/package receipts bind exact inputs. Historical whole-engine clean public build provenance remains partial; this is not a public redistribution claim. First internal fragment referencev1 omitted two extra failure scenarios later added in authoritativev2; all outputs are retained, and package gates requirev2. No internal earlier2.14candidate was delivered.

## Physical candidate test pending

After verified delivery, install only /data/pkg/OrbisCraft-Launcher-2.14.pkg. Existing Bench204FabricSmooth,16chunks,shadersOFF,same resolution/graphics. Explore8–10minutes to exceed the prior293-second failure window. Check terrain/controller/audio, then Save and Quit/reopen once/QuitGame if stable. No original-save reset/newworld/F9/resolution exercise. Leave any failure visible with FTP192.168.1.18:2121; do not launch another build before collection.

Inspect actual split recovery counters, first error, GPU submissions/presents and complete/partial memory census. A stable short run is progress, not proof of crash freedom or shader support. No physical2.14GPU/long-session/stability/FPS result exists yet.
