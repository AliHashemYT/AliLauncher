# OrbisCraft 2.08 — mesh-address alignment regression repair

Native base PS4, firmware 11.00. **Physical 2.08 rendering results are pending.** This candidate fixes a correctness defect introduced by the 2.07 mesh-growth calculation. It does not introduce a new renderer, worldgen algorithm, thread policy, heap size or graphics setting.

## Real 2.07 evidence

The user reports many visual glitches and terrain suddenly disappearing. All **316** whitelisted diagnostic files were archived separately without retrieval errors or changing sizes:

`H:/PS4-Java-Builds/native-launcher-console-2.07/all-20261024T061409528275Z/receipt.json`

New run **1792822028395917**, delivered build **c5e9f115-856a-4f20-803f-31c4e2145122**. Sanitized outcome: `artifacts/native-launcher-2.07-outcome-v1.json`. The run records Java exit **0**, all dimensions saved, an empty native fault record, zero recorded GL OOM/invalid-value/incomplete-framebuffer messages, zero wrapped Vulkan allocation failures and zero fence timeouts. Thus it does not reproduce 2.06's terminal storage allocation failure. A normal exit does not make its rendering correct.

Last live mesh observation: **62** arenas, 280,900,152 used bytes / **314,407,503** allocated bytes, 347 resizes, 17 same-capacity compactions, no failed transaction. The odd allocated total is already incompatible with all of these pinned vertex/index arenas retaining even their four-byte element boundaries.

Logical Vulkan peak was 899,481,632 bytes. No physical allocation failures were recorded. The complete exit census reports 786,366,464 direct-pool bytes free, largest span 471,859,200; this is **after game cleanup**, not gameplay headroom. Physical peak tracked use was 4,659,576,832 of a 4,831,838,208-byte direct pool. Java physically held 2,164,260,864 bytes. Mapped graphics/scanout classifications overlap other backing and must not be added again. No larger heap is justified. This was not a controlled matching exploration route, so differences from 2.06 are not claimed as measured speedups or total-memory savings.

## Root cause and repair

The pinned upstream `RegionChunkRenderer` computes its base vertex with **integer division of byte offset by vertex stride**. Its genuine compact format has a **20-byte stride**; index entries require four-byte alignment. Original region capacities and growth increments preserve those whole-element boundaries.

2.07's arbitrary 25% byte growth, 4 MiB step and spare-budget truncation could produce capacities not divisible by the element stride. Sodium allocates segments from the end of a free span and relocates them during compaction, so this also misaligns live mesh offsets. Correctly copying the bytes into a misaligned buffer does not repair the draw address: integer division points the renderer at the wrong bytes. This defect was missed by the earlier byte-copy/sentinel test, which used power-of-two payloads and did not validate the real renderer's addressing contract.

`MeshGrowth.java` and `SodiumArena.java` now retain each arena's **original allocation quantum**, derived from the greatest common divisor of its original capacity and resize increment. This conservatively preserves the original vertex/index boundaries without hardcoding a desktop vertex format. Required and speculative growth, same-capacity compaction, spare-budget limits and minimum-capacity fallback all retain that quantum. Invalid replacement capacity is rejected before allocating or mutating a live buffer. Allocation-failure rollback and old-buffer ownership remain intact. No geometry is dropped or altered to fit memory.

The bounded-growth and unused-cache policy remain; **every linked native archive is byte-identical to delivered 2.07**. Only these two runtime Java method bodies change beyond version/log-producer strings. `FramebufferGuard`, storage checks, fair mesh scheduling, the controller FPS batching repair and controller identity/migration remain byte-identical. Genuine FO49 and Controlify JARs, C1, audio/network/auth, 2 GiB physically backed heap, current resolution/distance/options and world files are preserved. No benchmark copy or original save is reset. Prior packages and rescue PSJV00003 remain available.

## Regression proof and PC checks

`launcher-mesh-alignment-reference-2.08-v1.json` binds the exact delivered 2.07 bridge, the final 2.08 bridge and test source/log. `MeshAlignmentReference.java` uses genuine Sodium arena/segment objects, the actual compact vertex format, original draw-bytecode contract, fragmented frees and checked CPU byte stores. It exercises relocation and interprets offsets as the renderer does:

| Controlled replay | Delivered 2.07 | Candidate 2.08 |
|---|---:|---:|
| Vertex uploads observed misaligned | 90 | 0 |
| Existing vertex meshes with wrong final draw addresses | 107 | 0 |
| Index uploads observed misaligned | 92 | 0 |
| Existing index meshes with wrong final element addresses | 107 | 0 |

The candidate verifies every addressed sentinel byte. Boundary tests cover different original quanta, padding-budget exhaustion, minimum retry and integer limits. The separate older synthetic growth replay still reduces allocations 253 → 17 and copies 534,675,456 → 19,070,976 bytes; peak CPU fixture stores increase 8,372,224 → 8,962,048 bytes. Those are fixture measurements, **not GPU pixels, PS4 FPS or proof that every possible rendering glitch is fixed**.

Genuine FO49/Knot/Mixin, signed Vanilla class verification, controller/ImmediatelyFast batching, queue fairness/cancellation, GL failure-injection rollback and input/UI/store/auth/TLS/archive checks pass separately. Physical geometry, performance and stability require the next console test. The read-only analysis reference **v2** is authoritative; v1's legacy `physical207Observed:false` label was corrected without changing the archived evidence. Whole historical engine public-build provenance remains partial.

## Focused physical test

After full package validation and FTP readback, install only `/data/pkg/OrbisCraft-Launcher-2.08.pkg`. Use **Bench 204 Fabric Smooth** with unchanged settings. First look and move around for 1–2 minutes and check whether terrain remains visible. If stable, briefly explore, check controller/audio, Save and Quit, reopen and Quit Game. No reset, new-world generation, long benchmark or repeat resolution exercise is needed. Leave a failure visible with FTP enabled. Installation and console input remain manual.

Package hash/path and delivery confirmation are appended only after crypto validation, extracted-file/keystone/fixture checks and full console readback. No physical 2.08 pass is claimed yet.

## Delivery confirmed

**`/data/pkg/OrbisCraft-Launcher-2.08.pkg`**, **827,654,144 bytes**, SHA-256 **`ce3a05a6187d72a2c64a84f5ef91dcf8bd6bf5f1443d8df233688535e601a57e`**. Final build **683dd511-b915-4d75-a5dd-6fffc0dbd6b0**, revision **2.08-v1**. Crypto validation, all **1,899** extracted-payload comparisons, own 96-byte keystone, original 49 mod JARs and reference-fixture exclusion pass. No non-source payload is added or removed relative to 2.07; only executable, bridge, SFO and the three build/readme/manifest files change.

Full FTP SHA-256 readback at **192.168.1.18:2121** passed (`artifacts/native-launcher-delivery-2.08-v1.json`). No console installation, launch or input was performed. Local package: `H:/PS4-Java-Builds/native-launcher-package-2.08/run-20261024T062349126443Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`. Final source/evidence are bound by `native-launcher-handoff-2.08-v1.json`. Post-package host verification/finalizer and delivery-document updates do not modify the packaged runtime. Physical 2.08 rendering remains pending.
