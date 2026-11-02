# C1 audit before the expanded 1.67 test

This is a source and object audit, not an additional console execution. It found
no confirmed VM defect requiring a speculative adapter change before the next
short test. Keep the working 1.66 VM, 64 MiB heap policy, SerialGC, AVX disabled
and FMA disabled while validating the paths below.

## What 1.66 establishes

Actual console run `1716308`, build `844744df-ec64-4317-97fd-05a10fdc9c86`,
records result 7, native method status 31, 144 integer edge checks, checksum
`-42015391744`, elapsed `32199964` ns and successful DestroyJavaVM. The native
inspection in `native/hotspot-c1-validation-v6/status.cpp:13` enters VM state,
resolves the real Method, locks the code cache, and checks an installed, in-use
level-1 C1 nmethod. This is meaningful first compiled-method evidence.

The timed outer driver remains interpreted. There is no matched Zero/C1
benchmark, full compiled object/exception/GC validation, or Minecraft speedup
measurement. Legacy summary fields describing unrun tests must not be promoted
to passes.

## Source findings and required tests

| Path | Existing mechanism | What the next test must establish |
|---|---|---|
| Signal context | `native/hotspot-c1-orbis-v4/context.hpp:8` validates the observed FW11.00 selectors, context length and PC/SP/FP prefix; only PC word 28 is writable. The x86 handler rejects invalid contexts at `os_bsd_x86.cpp:407`. | Warmed compiled implicit-null and integer divide-by-zero must become caught Java exceptions and continue. This tests real fault routing, rather than a synthetic signal or context-array check. |
| Safepoints | `native/hotspot-c1-orbis-v4/os_bsd_x86.cpp:493` recognizes the polling address and asks SharedRuntime for its poll stub. | Run compiled Java loops while another thread requests GC; require completion and intact references afterward. A successful polling-page allocation alone is insufficient. |
| Frame roots | `.deps/openjdk17-bsd/src/hotspot/os_cpu/bsd_x86/thread_bsd_x86.cpp:29` builds the last Java frame from its anchor; `:47` prefers a walkable anchor and validates context-derived frames. | Keep an object only in a compiled worker local across a collection, then validate its fields. Avoid a static alias independently rooting that object. Require a real collection-count increase, not just a call to System.gc. |
| Write barriers | `.deps/openjdk17-bsd/src/hotspot/share/gc/shared/c1/cardTableBarrierSetC1.cpp:38` emits the actual in-heap post barrier and card-table dirty store. These real C1 implementations were added by the v7 link. | Perform compiled object/array reference stores, retain an old owner across collections, and verify newly assigned referents remain correct. Include array bounds and null checks. |
| Thread identity and JNI | `build/openjdk-ps4/overlays/orbis_threads.cpp:42` records the stack, initializes thread-current/TLS, installs the signal mask and FPU state before `call_run`. `.deps/openjdk17-bsd/src/hotspot/share/runtime/thread.cpp:327` initializes compiler TLS and the pthread key. | Multiple Java workers should execute compiled methods, identify themselves through JNI, synchronize, and return without losing exceptions or references. Main-thread JNI success does not establish every worker transition. |
| FP/SSE state | `.deps/openjdk17-bsd/src/hotspot/cpu/x86/c1_Runtime1_x86.cpp:429` saves live registers, including XMM state. The context adapter deliberately defines no FP-state layout. | Test input-dependent float/double values, NaN comparisons, infinities and signed zero, including values live across JNI calls and GC. Preserve AVX/FMA exclusions until broader state handling is measured. |
| Stack location | `native/hotspot-c1-orbis-v7/stack-and-map.cpp:31` uses the real pthread stack attributes and aborts on failure. The actual OS object disassembly retains RBP in `os::current_frame` and `_get_previous_fp`. | Exercise nested compiled calls and worker stacks. Do not introduce frame-pointer changes based only on generic compiler assumptions. A deliberate StackOverflowError/guard recovery test is a later explicit gate if not included in this bundle. |

The generated polling implementation is
`D:/PS4-Java-Builds/zero-runtime/run-20261009T091535535719Z/zero-safepoint-mechanism.cpp`.
Lines 76-83 record successful PROT_NONE protection of the intentionally
inaccessible polling page and READ protection of its neighbor. Therefore
`pollingBadProtectCode=0` means that protection operation succeeded; it is not a
negative test that unexpectedly allowed access. Lines 89-90 select those pages
for armed/disarmed polls. This explains the field without changing its meaning.

## Evidence boundaries for 1.67

Record each phase durably before entering it, require an actual installed C1
method after warmup, and preserve both passing and failing phase records.
Benchmark identical interpreted and compiled workloads inside the same x86 VM
with equal iterations and checksums; compile the loop driver when measuring
compiled loop throughput. Record raw times and compilation identities before
reporting any ratio. Such a ratio still does not predict game FPS.

Use bounded joins, allocation and GC attempts. A spinning loop can advance
execution counters without making useful progress; a System.gc request can
return without collecting. Full gameplay integration should follow compiled
root/GC/safepoint and transition evidence. Existing Minecraft, GPU/input, files,
saves and previously accepted packages remain unchanged by this audit.

The final expanded suite may establish compiled reference stores and full-GC
survival without proving the generational card barrier separately. A full GC
can traverse old-generation objects even if a remembered-set barrier were
broken. An actual old-to-young barrier claim needs verified owner/referent
generations plus a young collection after the store, without an intervening
full GC. Otherwise retain that narrower limitation explicitly. The concurrent
compiled-worker root test should use Java-only work and volatile coordination
inside its wait loop; repeated JNI or Thread.yield calls there would permit GC
at native/VM transitions instead of exercising the intended compiled loop.
