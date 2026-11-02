# Minecraft C1 1.69 crash: wrong target dispatch generator confirmed

Real base PS4 / firmware11.00, run `1839380`, build `31b3c382-b769-4556-a36e-18d8d1810167`. The full FTP logs were retrieved twice unchanged. Receipt: `D:/PS4-Java-Builds/minecraft-c1-console-1.69/run-20261022T043344521132Z/receipt.json`. Machine-readable cause and byte-identical link reproduction: `artifacts/minecraft-c1-1.69-crash-v1.json`.

The JVM reports SIGBUS at `0x24a51815b` in `BufferBlob::vtable chunks`, at its reported elapsed13.415682s. The main Java thread is initializing the module layer: `System.initPhase2 -> ModuleBootstrap -> ModuleLayer -> Configuration.reads -> Set.copyOf -> HashSet.add`. A real C1 `HashMap.hash(Object)` caller was active.67methods had compiled; only1026KiB of the64MiB code cache was used. There were no GC events and no captured out-of-memory failure. The64MiB permission/canary/restore/release gate passed.

`JNI_CreateJavaVM` had not returned. Neither the expanded in-game C1 suite nor Minecraft started. There was no world-loading attempt, completed game startup, watchdog expiry or controlled exit. The native fault file is empty because the JVM's own signal handler owned this crash; the associated fatal JVM log establishes it. Returning home is not success and the empty native file does not negate the fatal log.

## Root cause

The custom full-core inventory globbed both `*_x86_32.cpp` and `*_x86_64.cpp`. Most 32-bit variants failed to compile, but three succeeded under the AMD64 compilation flags: virtual/interface dispatch, programmable native invoker and programmable upcall. Those variants supplied eight duplicate strong symbols inside the archive. Static linking selected the earlier 32-bit vtable member.

The exact 1.69 executable was relinked with a map file and reproduced byte-for-byte. The map proves that `cpu-x86-vtableStubs_x86_32.o` supplied the dispatch implementation; its64-bit counterpart was not selected. The actual emitted bytes `48 8b 41 08` load a class pointer from RCX, followed by `ff 63 40` to jump through the selected method. The AMD64 Java call passes the receiver in RSI. The wrong stub also bypasses the compressed-class-pointer load/decode used by the proper64-bit implementation. The fatal register/byte evidence matches that incorrect32-bit source exactly.

Upstream OpenJDK's `make/hotspot/lib/CompileJvm.gmk` explicitly excludes `x86_32` for x86_64 builds. The experimental custom builder missed this exclusion. This is a source-selection error in our port, not a demonstrated GPU, world, Java heap or hardware failure.

## Bundled correction

The new1.70archive removes all three wrong-architecture members and retains the other568members byte-for-byte. This preserves the native BSD FPE fix, all C1/GC/safepoint code and the1GiB heap policy. The archive's strong-symbol audit now finds zero duplicates. The final link map must select the64-bit virtual/interface generator. A new future full-build entry point in `native/hotspot-c1-orbis-v10` applies the upstream exclusion before compilation, including to reusable source units; it has not redundantly rebuilt the unchanged full core.

A new regression in the actual Minecraft VM warms eight receiver classes through compiled virtual/interface/hash call sites, checks16392results, exercises HashSet operations and verifies three null-receiver exceptions. JNI checks require actual installed in-use level1C1 methods, status31. It follows the unchanged seven-phase C1 suite and gates Minecraft startup. PC interpreter and real host C1 semantic/code-generation checks pass; the host explicitly skips native target inspection. These are not PS4 results or a Minecraft speed claim.

The1.68success remains valid for its explicitly filtered tested methods; it never proved unrestricted virtual dispatch. The1.70console test remains the real Minecraft integration with the existing hardware renderer, visible cursor, USB input, native libraries, network/filesystem fixes and isolated pregenerated demo profile. Gameplay remains interactive with manual Quit. Original working Zero/runtime sources and all earlier packages/evidence are preserved.
