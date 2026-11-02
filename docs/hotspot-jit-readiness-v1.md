# HotSpot JIT continuation map

Current runtime: Java 17 HotSpot Zero interpreter. The compiled 1.41 candidate
does not enable JIT. The static audit native/jit-readiness-audit-v1/audit.py
records actual compilation flags and source families in
artifacts/jit-readiness-static-audit-v1.json, binds the current VM archive hash,
and verifies upstream Zero's UseCompiler policy at the pinned source commit.
This is build evidence, not a console benchmark.

The existing current compile metadata uses ZERO and bsd_zero CPU/OS sources,
with no C1/C2 compiler flag units or x86 CPU/OS implementation units. Therefore
adding a launcher option cannot activate an absent x86 compiler backend.
Existing executable-memory probes and Java/GC/JNI tests establish useful
individual prerequisites, not generated Java method execution or JIT safety.

The intended performance path remains an independent HotSpot x86-64 port.
Investigate C1 first as a bounded bring-up candidate; decide C2/tiering after
correctness and measurements. Keep the accepted Zero archive, images, source
patches and console receipts available as the compatibility baseline. Do not
switch gameplay or claim PC-like performance because the GPU works.

Work needed before accepting JIT:

1. Produce a consistent x86-64 VM build with an explicit selected compiler,
   generated CPU/runtime stubs and actual Orbis OS integration. Audit all
   unresolved functions and source/ABI adaptations; do not silently stub them.
2. Validate code-cache reservation/commit/protection and generated call/return
   behavior on the console. Retain results for allocation failures and cleanup.
3. Validate stack frames, safepoints, barriers, native transitions, exceptions,
   deoptimization and fault/stack-overflow handling with that actual backend.
4. Demonstrate that real Java methods compile and execute, with identifiable
   compiled-method evidence and interpreted-vs-compiled result comparisons.
5. Exercise multithreaded JNI/GC stress and the accepted combined GPU/input/
   audio/filesystem/network workload, then measure actual Minecraft behavior.

This is a continuation plan, not a completed port or an implementation date.
Only measured frame times, memory use and sustained gameplay can justify a
playability or shader-performance claim. No arbitrary fixed number of test
packages is implied by the current evidence.
