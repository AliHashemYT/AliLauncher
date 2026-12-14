# Java 25 C2 + ParallelGC for game25: study (2026-12-14)

Read-only study (two researchers + one adversarial critique). Not built yet.

## How the Java 25 C1 VM is built today

Both studies describe the Java 25 build correctly. I checked the parts below myself.

**Source and toolchain**
- AliLauncher's own port of `.deps/openjdk25-freebsd`: freebsd/openjdk 2ec605459248a1a1414271800a5af2431cd2dabe, pinned in `H:/JAVA PS4/native/minecraft-263/source.lock.json`.
- It uses the generic `os/bsd`, `os/posix` and `os_cpu/bsd_x86` layers with Orbis overlays. It is not Cyrene's `os/orbis` layer.
- Cross-compiled with llvm-mingw clang++ (`--target=x86_64-pc-freebsd12-elf`) against the OpenOrbis 0.5.4 sysroot. The host JDK is `.deps/jdk25-host`.

**Recipe chain** (scripts in `H:/JAVA PS4/native/minecraft-263/`, receipts in `H:/JAVA PS4/artifacts/`)
1. `build_java25_slice.py --extended` → `java25-orbis-slice-v2.json` / `java25-orbis-extended-v1.json`.
   - Defines at line 39: `PRODUCT COMPILER1 CLIENT INCLUDE_PARALLELGC=0`, and turns off G1, Z, Shenandoah, Epsilon, JVMCI, JVMTI, CDS, JFR, NMT and VM_STRUCTS.
   - Force-includes `bytes_compat.hpp`, `orbis_declared_compat.h` and `hotspot-c1-orbis-v9/native_fpe_codes.hpp`.
   - `prepare_java25_os.py` makes `os_bsd_x86.cpp` read and write the signal context through `hotspot-c1-orbis-v4/context.hpp` word offsets.
2. `build_java25_platform.py` → platform-v5. Adapts `os_bsd`/`os_posix` and creates `java25-hotspot-primitives.cpp` (reserve/commit through `ps4java_game_reserve`/`protect`, plus the `os::init_2` gate).
3. `build_java25_core.py` → core-v1. Excludes opto, libadt, jvmci, cds, jfr, zero, adlc, `c2_*`, `runtime_*`, `bcEscapeAnalyzer`, `ciTypeFlow`, vmStructs and every GC except Serial.
4. `repair_java25_core.py` → core-v2. Uses `JVM_VARIANT="client"` and drops `gc/shared/c2`.
5. `relink_java25_core.py` → core-v3, `hotspot25-combined.o`.
6. `build_java25_assembly.py` → the assembly step.
7. Bootstrap v5, support v4 and smoke v5 (`java25-console-smoke-build-v5.json`). The smoke step's archive is the VM.

**Game link**
- `native/minecraft-263/game/build_game.py` builds `libhotspot25-game.a` and replaces two members: `game_policy.cpp` (1536 MiB) and the primitives.
- `native/mega258/build_games.py` re-applies the image gate.
- `native/mega263`, `mega264` and `mega265/build_game25.py` each patch the previous recipe's text and run it.
- The archive used is `G:/OrbisCraft-Builds/minecraft263-game258/run-20261213T073344101721Z/libhotspot25-game.a`.

**Correction to Study A: 2.65 is already built.** `artifacts/game25-265.json` and `docs/alilauncher-mega265.md` exist. 2.65 sets `ActiveProcessorCount=6` and `max.bg.threads=4`, adds `-Xlog:gc,safepoint` to `port25/j25-<run>-gc.log`, and adds GameSampler (`ALI265_PROFILE`/`GROUP`/`FRAME` lines in java.log). The user's "now it's faster" is very likely this 2.65 build. No 2.65 console logs are on disk yet.

**Options still in place in 2.65** (`G:/OrbisCraft-Builds/minecraft-game25-265/run-*/game_main.cpp` lines 146-160):
- `-Xms256m -Xmx1536m -XX:+UseSerialGC -Xrs -XX:CICompilerCount=2 -XX:CompileThreshold=500 -XX:UseAVX=0 -XX:ReservedCodeCacheSize=96m`
- A synchronous `-Xlog:jit+compilation=debug` file log.
- A `-Xint` path when `ALI25_REQUIRE_C1` is off.

**The gate** (primitives line 538) refuses to start unless `InitialHeapSize <= probe_heap_bytes && UseSerialGC && ReduceSignalUsage && ...`, with NUMA and large pages off.

**Memory**
- `native/minecraft-c1-v182/orbis_heap.cpp` sets `large=256 MiB`. Reservations of 256 MiB or more go to direct memory; smaller ones (the code cache included) use the anonymous, exec-capable path.
- game25.elf's `sceLibcHeapSize` is unlimited; game-c2.elf's is 512 MiB. I did not re-check this; both studies agree.

**Cyrene's JDK 25 port is on disk but unused**
- `G:/OrbisCraft-Builds/cyrene-jdk-study/patches/25/0001-orbis-port.patch`, with `build.py` features `compiler1,compiler2,serialgc,parallelgc`.
- Prebuilt `G:/OrbisCraft-Builds/cyrene-native-runtime-assets/jre25/jdk25/lib/server/libjvm.prx` (25.0.4).

## What the Java 17 C2 port needed

**The main correction to both studies:** the Java 17 C2 build did not add C2 to AliLauncher's own C1 tree. It was built on Cyrene's tree (battleblow jdk17u plus `patches/17/0001-orbis-port.patch`, Cyrene commit 82edc43), at `G:/OrbisCraft-Builds/alilauncher-c2-upstream17`. That tree's Orbis fixes to shared HotSpot code came along with it. A Java 25 C2 build on the BSD lineage has to port those fixes by hand.

**Cyrene's shared HotSpot fixes, in both its 17 and 25 patches.** I checked these hunks in both patch files.
- **MethodData shared lock.** `patches/17` adds `MethodData::orbis_shared_extra_data_lock` (around line 9557), and the 25 patch has the same fix.
  - Study B leaves this out completely.
  - Study A says it matters only for tiered. That is wrong: `cpu/x86/c2_globals_x86.hpp:39` sets `ProfileInterpreter=true`, so C2-only (`-TieredCompilation`) also creates MDOs.
  - JDK 25 creates each MDO's Mutex lazily (`methodData.cpp:1862-1866`, `new Mutex(nosafepoint-1)`). Each lock still takes a pthread mutex and condvar from libkernel's fixed pool and keeps it.
  - It is only safe when C1 runs alone: `compilerDefinitions.cpp:588-592` turns `ProfileInterpreter` off when `is_c1_simple_only()`. That gives a safe first boot mode (`TieredStopAtLevel=1`).
- **Static tables and flags.** `opto/optoreg.hpp` (`OptoReg::initialize`), `opto/type.hpp` (`Initialize_type_info`), `adlc/output_c.cpp`, `runtime/init.cpp` and `c2compiler.cpp` (restoring `CodeEntryAlignment`/`InteriorEntryAlignment`/`OptoLoopAlignment` when they read 0), and `globals.cpp` (developer flags materialised).
  - All of these are labelled as PRX-loading fixes.
  - game25 is a static ELF whose C1 VM already relies on C++ static constructors, so they are probably not needed. A startup assert costs nothing and should still be added.
- **Code-cache reservation fallback.** `memoryReserver.cpp` falls back to `reserve_memory_aligned` when the address space is fragmented.
- **`compileBroker.cpp` replay-file temp dir.** It never falls back to `/app0`. This only matters for C2 crash replay.
- **Other hunks** cover semaphore, os.cpp `os::malloc` into direct memory, and thread/safepoint/vmThread. They are mostly diagnostic probes.

**Recipe** (`H:/JAVA PS4/native/runtime-next251/`)
- `build_c2_slice.py`:
  - builds a host ADLC from `share/adlc/*.cpp` and `opto/opcodes.cpp`, then runs it on `x86_64.ad` + `x86.ad`;
  - rewrites the flags: drops `COMPILER1`, `CLIENT`, `BSD` and `PARALLELGC=0`, adds `ORBIS`, `COMPILER2` and `INCLUDE_PARALLELGC=1`, and renames bsd to orbis in includes.
- `build_c2_core.py`: a full rebuild of about 640 units with opto, libadt, gc/parallel, `bcEscapeAnalyzer` and `ciTypeFlow`. No C1-layout object is reused.
- `build_c2_prx.py` (Cyrene's `orbis_runtime`/`tls`/`dlfcn` and `prepare_jvm_link`) and `verify_c2_boundaries.py`.

**Embedding and console fixes, 2.52 to 2.61**
- 2.52: SIGFPE `si_code=2` (`orbis_fpe.h`). The Java 25 lineage already has this through `native_fpe_codes.hpp`.
- 2.53: `native/mega253/c2_embed.py` adds the built-in JNI registry hooks and rewrites the options to `+UseParallelGC ParallelGCThreads=2 -TieredCompilation CICompilerCount=2`.
- 2.55/2.56: the 120- vs 128-byte stat layout.
- 2.58: the static libverify lookup.
- 2.59: C2 `ChunkPool` malloc failure, fixed by raising the libc heap from 256 to 512 MiB. game25's libc heap is unlimited, but C2 arena memory still needs watching.
- 2.61: `ParallelGCThreads` raised to 4 after young pauses of about 100 ms.

**What the Java 17 port did not change**
- No C2-specific OS or signal work: `UseAVX=0` stays a flag, NUMA and large pages are off.
- Safepoint polling, stack banging and guard pages are shared with C1. The C1 Java 25 BSD layer already runs Loom, entry barriers and polling-page safepoints.

**Small corrections**
- Study B says the generated AD files need `-DNDEBUG` added. That is only because B passed `-DNDEBUG` to adlc: ADLC writes an `#ifndef NDEBUG #error` check for every `-D` it receives. I confirmed this in `scratchpad/c2probe/gen/adfiles/ad_x86.cpp:50761`. Either leave `-DNDEBUG` out of the adlc call (as Study A did) or define it the same way on both sides.
- Both studies' scratch compiles prove that the units compile. They do not prove the result links or runs.

## Options

### 0. Read the 2.65 measurements before building more (gc.log + ALI265_PROFILE)

- **Effort:** One console session that the user runs anyway, plus about 1 hour of analysis.

- **Risk:** None.

- **Expected gain:** No speed-up by itself. It keeps the next steps from guessing. The data already ships in 2.65 (verified in `native/mega265/build_game25.py` and `docs/alilauncher-mega265.md`).

- **Steps:**

1. In the normal console log collection, which the user runs (this study does not contact the PS4), pull `port25/j25-<run>-gc.log` and the `ALI265_PROFILE` / `ALI265_GROUP` / `ALI265_FRAME` lines in java.log from a 26.4 exploring session on 2.65.
2. Sort the cost into buckets:
   - share of wall time in Serial pauses (count, average and maximum pause);
   - Server thread RUNNABLE inside worldgen/ticking frames (compiler-bound);
   - Worker-Main threads busy vs waiting;
   - IO waits.
3. These numbers decide whether a ParallelGC-only step is worth shipping by itself, and how big the C2 win is likely to be.

- **Evidence:** native/mega265/build_game25.py line 32 (gc,safepoint log).
docs/alilauncher-mega265.md (GameSampler, 'Next' section).
No 2.65 console logs are on disk yet (searched H:/JAVA PS4 and G:/OrbisCraft-Builds).

### (c) 2.66 cheap levers on the existing C1+Serial game25.bin

- **Effort:** Half a day plus one console session.

- **Risk:** Low.
- Same VM and same gates.
- Every Serial young pause still stops the server thread, and a larger eden makes each pause somewhat longer while making them much rarer.
- If direct memory commits lazily, a 1536 MiB `-Xms` costs nothing extra; if not, physical memory use rises by about 1.2 GB. Check free memory in the 2.65 logs first.

- **Expected gain:** Small: roughly 10-30% less GC time and slightly better C1 code. It will not let chunks load ahead while exploring; C1 code quality is the ceiling.

- **Steps:**

1. New `native/mega266/build_game25.py` that patches the 2.65 recipe with `edit_once`.
2. Heap:
   - `-Xms256m` → `-Xms1536m`. The gate allows `InitialHeapSize <= policy`.
   - Add `-Xmn512m` (about 410 MB of eden vs about 85 MB now) and `-XX:MaxTenuringThreshold=6`.
3. C1 code quality, all product flags (`c1_globals.hpp:164-181`): `-XX:C1MaxInlineSize=70 -XX:C1MaxInlineLevel=12 -XX:C1InlineStackLimit=20`.
4. Logging:
   - Add `-Xlog:async`.
   - Lower `jit+compilation=debug` to `info`, or drop it (today it is a synchronous file log).
   - Keep the gc/safepoint log.
5. Leave these alone:
   - `ReservedCodeCacheSize` (must stay below 256 MiB or it moves to non-executable direct memory);
   - `TieredStopAtLevel` (does nothing: `TieredCompilation=false` in `c1_globals_x86.hpp:40`);
   - `UseParallelGC` (not compiled in, and the gate rejects it).
6. Rerun the 2.63-2.65 gates and the 29-check `run_test.py`, then package as 2.65 was packaged (only game25.bin changes).

- **Evidence:** G:/OrbisCraft-Builds/minecraft-game25-265/run-*/game_main.cpp:146-160.
Primitives gate at java25-hotspot-primitives.cpp:538.
.deps/openjdk25-freebsd/src/hotspot/share/c1/c1_globals.hpp:164-181.
cpu/x86/c1_globals_x86.hpp:40.
native/minecraft-c1-v182/orbis_heap.cpp:10 (large=256 MiB).

### (b) One Java 25 VM with C1+C2 and Serial+Parallel (game25-c2.bin) built on the existing BSD/Orbis lineage; recommended main track

- **Effort:** About 4-8 developer days, plus 3-6 console rounds.
- Java 17 needed releases 2.51 to 2.61, although several of those fixes (FPE, stat layout, libverify, libc heap) are already solved here.
- A full rebuild of about 770 units takes roughly 30-60 minutes.

- **Risk:** Moderate to high, contained by keeping game25.bin and the round-1 fallback mode.
- New on this lineage: C2 deoptimization and uncommon traps, larger compiled frames and stack banging, compiler-thread stack depth, and C2 arena memory.
- The MDO lock pool exhaustion is certain without the overlay. Study B misses it, and Study A wrongly limits it to tiered mode.
- ParallelGC commit/uncommit through `ps4java_game_protect` has only ever served SerialGC, so pin heap sizes.
- Static-init completeness of the opto tables in a static ELF is probably fine but unproven.

- **Expected gain:** Large, and the only option that targets the user's actual complaint (the server falling behind, chunks not loading ahead).
- This is the configuration behind the user's 'perfect' 1.20.1 (Java 17: C2, `-TieredCompilation`, ParallelGC with 4 threads).
- Expected 1.5-3x on worldgen, ticking and meshing code versus C1 level 1, plus parallel young pauses.
- This is an estimate; there is no measured 26.4 PS4 result.

- **Steps:**

1. Fork the `native/minecraft-263` `build_java25_*` chain into a new folder with new receipt and run names.
   - Slice: drop `CLIENT`, add `COMPILER2` (keep `COMPILER1`), set `INCLUDE_PARALLELGC=1`.
   - Add the ADLC stage from `runtime-next251/build_c2_slice.py`: `share/adlc/*.cpp` + `opto/opcodes.cpp`, run on `x86_64.ad` + `x86.ad` with `-D_ALLBSD_SOURCE -D_BSDONLY_SOURCE -DAMD64 -D_LP64`.
   - Do not pass `-DNDEBUG` to adlc, or else define it for the generated units too.
   - Include path `-I gen -I gen/adfiles`.
2. Core:
   - Remove the `opto`/`libadt`/`c2_`/`runtime_`/`bcEscapeAnalyzer`/`ciTypeFlow`/`gc/parallel` exclusions.
   - Add the 9 adfiles .cpp.
   - In repair: `JVM_VARIANT="server"`, keep `gc/shared/c2`.
   - Full layout-consistent rebuild: no C1 object reused, `java25_compilation.cpp` and every bootstrap/support/primitives/policy unit included.
   - After relink, check `llvm-nm -u` for new undefined symbols.
3. Source overlays from Cyrene's 25 patch. These are not optional:
   - **(i)** one shared MDO extra-data Mutex. Required for any mode where C2 is on, including `-TieredCompilation`.
   - **(ii)** the `memoryReserver` aligned-reserve fallback.
   - **(iii)** a startup assert, or `init.cpp`-style defaults, for `CodeEntryAlignment`/`OptoLoopAlignment`/`InteriorEntryAlignment` and a non-zero `Type::_type_info` and `OptoReg::opto2vm`.
4. Primitives gate: `UseSerialGC` → `(UseSerialGC || UseParallelGC)`. Re-apply the mega258 image gate.
   - In `java25_compilation.cpp`, accept CompLevel 4 or 1 wherever it checks `CompLevel_simple`.
5. Link `game25-c2.bin` with the `build_game25` swap pattern (2.65 recipe as the base). Assert the symbols `C2Compiler::compile_method`, `PSScavenge::invoke` and `ParallelScavengeHeap::initialize`.
6. Console bring-up with one binary, changing only flags:
   - **Round 1:** `-XX:TieredStopAtLevel=1 -XX:+UseSerialGC`, the current behaviour. `ProfileInterpreter` is turned off automatically (`compilerDefinitions.cpp:588`). This proves the rebuilt VM and link.
   - **Round 2:** add `-XX:+UseParallelGC -XX:ParallelGCThreads=4 -XX:-UseAdaptiveSizePolicy -Xms1536m -Xmn512m`.
   - **Round 3:** `-XX:-TieredCompilation` with C2 + Parallel, the proven Java 17 game-c2 mode. Run a 2.52-style correctness smoke first (IDIV/overflow, deopt, GC, DestroyJavaVM), then 26.4.
   - **Round 4:** tiered, with `CICompilerCount=3`.
   - In every C2 mode:
     - remove `-XX:CompileThreshold=500`;
     - set `-XX:ReservedCodeCacheSize=128m` (must stay below 256 MiB);
     - keep `UseAVX=0` and add `-XX:-UseFMA`;
     - set `-XX:CompilerThreadStackSize=2048`;
     - use `-Xlog:async` for gc and jit logs;
     - log RSS, since C2 arenas exhausted the 256 MiB libc heap in Java 17 at 2.59.
7. Keep game25.bin (2.65/2.66) as the default and rollback until round 3 passes on the console.

- **Evidence:** native/minecraft-263/build_java25_slice.py:39 (defines), build_java25_core.py, repair_java25_core.py.
native/runtime-next251/build_c2_slice.py, build_c2_core.py, build_c2_prx.py.
native/mega253/c2_embed.py.
G:/OrbisCraft-Builds/cyrene-jdk-study/patches/17/0001-orbis-port.patch around line 9557 (shared MDO lock in the 17 tree game-c2 was built from).
patches/25/0001-orbis-port.patch (methodData, optoreg.hpp, type.hpp, init.cpp, c2compiler.cpp, memoryReserver.cpp hunks).
.deps/openjdk25-freebsd/src/hotspot/cpu/x86/c2_globals_x86.hpp:39-40.
share/compiler/compilerDefinitions.cpp:588-592.
share/oops/methodData.cpp:1862-1866.
Scratch compile probes in <scratch>/feas and .../c2probe (compiles only, no link).

### (a) C1+ParallelGC only, as a separate deliverable

- **Effort:** 1-2 days plus 2 console rounds. Most of this work is the same as (b).

- **Risk:** Low to moderate. No MDOs are created (`ProfileInterpreter` is off in a C1-only build). The new parts are PS worker threads, mark-bitmap reservations and direct-heap commit/uncommit.

- **Expected gain:** Shorter, parallel young pauses and less stutter. Chunk generation stays limited by C1.

- **Steps:**

The same rebuild as (b) step 1, without COMPILER2 or ADLC, plus the gate change and ParallelGC options. Only worth shipping on its own if the 2.65 gc.log shows GC is a large share of server-thread time. Otherwise it is round 2 of (b) on the same binary.

- **Evidence:** cpu/x86/c1_globals_x86.hpp:50 (ProfileInterpreter=false).
Scratch compiles of the parallelScavengeHeap, psScavenge and psParallelCompact units.
docs/alilauncher-mega261.md.

### (d) Rebase on Cyrene's jdk25u os/orbis tree; rejected

- **Effort:** Very high.

- **Risk:** High. It throws away the console-proven Java 25 embedding.

- **Expected gain:** Same as (b). Use Cyrene's tree and its prebuilt libjvm.prx only as a reference for Orbis-specific C2 hazards.

- **Steps:**

Clone battleblow jdk25u b33cb4d, apply patches/25, run it through the runtime-next251 scripts, then re-port game25's natives, image gate and built-in registry onto os/orbis. Resolve the 25.0.4 VM vs 25.0.5 lib/modules mismatch.

- **Evidence:** G:/OrbisCraft-Builds/cyrene-jdk-study/build.py:76-79.
G:/OrbisCraft-Builds/cyrene-native-runtime-assets/jre25/jdk25/lib/server/libjvm.prx.


## Recommendation

**Biggest real speed-up: C2.** The user's complaint ("can't see where I'm going", the server says "Can't keep up", chunks don't load ahead) is compute-bound worldgen and ticking on C1 code. 2.65's extra cores and workers helped but cannot fix that. Only C2 does, ideally with ParallelGC: the Java 17 setup the user calls perfect. Start option (b) now as the main track:
- Build one Java 25 VM with C1+C2 and Serial+Parallel compiled in, from the existing `native/minecraft-263` BSD/Orbis lineage. Do not move to Cyrene's `os/orbis` tree.
- Add the ADLC stage.
- Port Cyrene's shared MDO extra-data lock as a required overlay. Neither study had this right: Study B leaves it out, and Study A says it only matters for tiered. It applies to every mode where C2 is on, because `ProfileInterpreter=true`. The Java 17 game-c2 build only had it because it was built on Cyrene's tree.
- Add the `memoryReserver` fallback and asserts that C2's alignment flags and opto tables are initialised.
- Open the primitives gate to `UseParallelGC`.
- Ship it as `game25-c2.bin` next to `game25.bin`.

**Bring it up in flag-only rounds on that one binary.** Each failure then has one cause, and only one rebuild is needed:
1. `TieredStopAtLevel=1` + Serial: the current behaviour, with no MDOs. This proves the rebuild and link.
2. Add ParallelGC with 4 threads and fixed heap sizes.
3. `-TieredCompilation` C2 + ParallelGC, the proven Java 17 mode. Run the correctness smoke first, then 26.4.
4. Tiered, with `CICompilerCount=3`.

In every C2 mode:
- remove `CompileThreshold=500`;
- set the code cache to 128m (it must stay below 256 MiB or it lands in non-executable direct memory);
- keep `UseAVX=0` and add `-UseFMA`;
- raise the compiler-thread stack to 2 MB;
- log RSS during warm-up.

**Realistic timeline: 4-8 developer days and 3-6 console rounds.** Do not promise it sooner.

**Meanwhile, two cheap steps.**
- Before any 2.66 build, get the 2.65 `gc.log` and `ALI265_PROFILE` numbers. 2.65 already did what Study A proposed as "2.65" (6 processors, 4 workers, GC/safepoint log). The user's "faster" is almost certainly 2.65, and those numbers tell whether GC or the compiler dominates.
- Optionally ship a small 2.66 on the existing `game25.bin`:
  - `-Xms1536m -Xmn512m`;
  - C1 inlining flags;
  - `-Xlog:async`, with the `jit+compilation` debug log lowered or dropped.

  It is low risk and worth a few percent, but tell the user plainly it will not fix exploring.

**Skip (a), C1+ParallelGC, as its own release** unless the 2.65 GC log shows Serial pauses taking a big share of server-thread time. Otherwise it is just round 2 of (b).

