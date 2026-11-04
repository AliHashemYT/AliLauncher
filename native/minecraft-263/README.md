# AliLauncher by AliHashemYT — isolated native Minecraft 26.3 port

This directory is an in-progress Orbis port, not a playable Minecraft 26.3 release.
Stable AliLauncher 2.31, the Java17 C1 runtime, 1.8.9/1.20.1 profiles, account
storage and worlds are not replaced. Never open a previous world in the new port.

## Latest physical startup result

Dev 2.46 passes the JNI registry and creates Java25 successfully. The direct
public-discovery check then throws a Java exception; the old native handler
clears it without recording its type and returns Orbis EPROTO/code92. Java
shuts down cleanly before the actual Minecraft main or any presented frames.
The logs separately confirm a relative logs/latest.log path failure because
public discovery initializes logging before native game-directory setup.

Dev 2.47 repairs that startup-path ordering and preserves bounded exception
metadata before returning the real failure. PC JNI/error-redaction, no-follow
path and genuine public HTTPS checks pass. The exact 2.46 fatal throwable and
PS4 startup success remain unverified. See [the evidence and candidate](../../docs/minecraft263-dev247-startup.md).

On November 4, the subsequent code92 report still corresponds to active 2.46:
mounted application metadata identifies 2.46 and no matching 2.47 trace exists.
A further 2.46 run records the same public-discovery failure. This does not
establish that 2.47 ran or failed. Fully close the old application and test the
existing verified 2.47 package before producing another candidate. See
[the build correlation](../../docs/evidence/minecraft263-dev247-test-correlation.json).

## Current work — authentic26.3 client integration

The real-client candidate and its PC/native build evidence are documented in
[the integration notes](../../docs/minecraft-26.3-real-client.md). It invokes the
official Minecraft main in a separate Java25 process, with genuine native
shader/font/memory/audio providers. Its PS4 title screen is **not yet verified**.
The latest selected physical prerequisite is Java-owned Vulkan0.14:716 draws
and716 real VideoOut acknowledgments; see `docs/port-check-0.14.md`.

## Previous selected physical milestone — combined Java/LWJGL 0.12 passed

Physical0.12 now PASSED the selected combined integration test. User saw colors
and confirmed Home. Java run3027715842 and SDL child7425321923 share build
alilauncher-java25-lwjgl-fa4a03f7457e452d. Actual C1 flags31/checksum, JNI memory,
libffi3.8 callback/call-plan, Java-created SDL window and Java Vulkan instance/
AMD enumeration completed. Native drawing presented717 frames with717 real
VideoOut acknowledgments, zero present/registration errors and full cleanup.
DestroyJavaVM/worker join/shell exit all0. Whole run15.896861seconds. Two managed
signal observations, zero fatal/abort/exit observations. Frozen physical receipt:
artifacts/java25-lwjgl343-console-success-0.12.json. Sanitized Git evidence:
docs/evidence/port-check-0.12.json and docs/port-check-0.12.md.

The optional native canonicalizer resolver remains ENOENT/code2 with no native
canonicalizer calls; checked fallback and real file operations pass. Full
canonicalizer resolution, a Java draw loop and actual Minecraft remain unproved.

Physical0.11 PASSED its selected native test. User saw changing backgrounds and
emerald rectangles. Run2414445158/build alilauncher-sdl3-232904b6c2b54b71 recorded
718 submitted frames and718 actual VideoOut acknowledgments,1280x720/pitch1280,
four registered buffers, zero present/allocation-registration errors, worker
join, full graphics cleanup and shell exit request. Elapsed12.660292 seconds.
The user did not separately confirm Home; logs prove the normal exit request.
Frozen evidence: `artifacts/sdl3-console-success-0.11.json`; raw collection:
`G:/OrbisCraft-Builds/minecraft263-console/run-20261101T215413928225Z`.
This is native SDL3/direct RADV presentation, not Minecraft or a gameplay FPS
benchmark. Interactive input, SDL audio and live resize are not physically
verified. The enumerated PS4 controller identity is supplied by our compatibility
adapter, not proof of a measured USB vendor/product query.

0.12 combines the preserved actual Java25 C1 bootstrap with authentic LWJGL3.4.3.
`build_java25_lwjgl.py` repeats the real C1/GC/thread/NIO checksum checks, then
runs genuine JNI memory, SDL callback/libffi3.8 call-plan checks; Java creates
an SDL3 window and a Vulkan instance and enumerates the real AMD Liverpool.
The final12-second draw/VideoOut loop is the verified NATIVE helper on that
Java-created window. Do not claim a Java Vulkan draw loop or Minecraft startup.
Java owns the window; failed in-flight GPU work defers destruction to process
exit instead of freeing live resources. Probe callbacks are explicitly bound
before LWJGL's later app-classloader library load. One C1 JVM per process.

`fetch_lwjgl343.py`, `build_lwjgl343_native.py`, `fetch_libffi38.py`,
`build_libffi38.py`, `build_lwjgl343_java.py` and `link_lwjgl343_sdl.py` pin and
build separate dependencies.1,959 real JNI exports,1,265 real SDL symbol entries,
and libffi3.8's genuine version/call-plan functions are linked, not stubbed.
The private libffi configuration and two closure allocation queries use the
actual `getpagesize()` API instead of a desktop `sysconf` selector. The target
closure object is audited to import getpagesize and not sysconf; its unmodified
upstream archive is preserved. No fake allocation/permission success is used.
Private Java derivatives retain upstream notices and MR Java25 Unsafe code;
only JNI/Upcalls select their genuine JNI/libffi implementation. No global
multi-release disable, fake Java version or claimed FFM downcall port.
Required JVM exports/configuration are recorded in `lwjgl343-java-port-v1`.

PC `test_lwjgl343_java.py` executes the exact core derivative on host Java25
with official Windows JNI: real memory round-trips, callback and FFI call plan
pass. Windows native binaries are reference-only and excluded from the PKG.
`test_lwjgl343_builtin.py` tests the actual hook against typed injected VM/init
outcomes; its7 cases are PC failure-propagation evidence, not PS4 initialization.
`verify_java25_lwjgl_console.py --selftest` rejects incomplete/stale/failed or
cross-run evidence. All such PC results remain distinct from console success.
The exact combined Orbis native archive now has the selected physical0.12 pass.

Build/package/delivery receipts: `artifacts/java25-lwjgl343-{build,package,delivery}-v1.json`.
Only an existing delivery receipt establishes upload and full SHA256 readback.
Instructions: `PORT-CHECK-0.12.txt`. Installation only updates separateALIP26301.
0.06 Java25,0.11 native presentation and working AliLauncher2.31 remain available.
Completed gate: manual0.12, `collect_portcheck.py` and
`verify_java25_lwjgl_console.py`. Require exact parent/child run and build IDs,
C1 flags31, phase307, real JNI output, real VideoOut ACKs, no fatal/timeout and
normal JVM destruction/worker join/shell exit. No world/input exercise required.

## Historical SDL native mutex-attribute ABI candidate 0.11

All four physical 0.10 runs returned home deliberately with code5/EIO at the
first environment sync. Both native getters returned the expected resolution
(pre-sync mask3), while the SDL cached getter was absent. The exact saved error
was `Parameter 'table' is invalid`. No native fatal signal, SDL_Init/window or
frame was recorded. Original runs `2279354125`, `2279394362`, `2411627295` and
`3087914934` are frozen in `artifacts/sdl3-console-result-0.10.json`; raw logs:
`G:/OrbisCraft-Builds/minecraft263-console/run-20261101T211104679899Z`.

The compiled 0.10 `SDL_CreateMutex` allocates SDK `pthread_mutexattr_t` at RBP-20.
That type is four bytes, but native Orbis writes an eight-byte opaque handle.
The write overlaps saved RBX at RBP-16 by four bytes. This is a concrete stack
corruption defect; the saved register was not directly sampled during 0.10.
Earlier physical synchronization probes and the stable Mesa adapter already
establish/use this native ABI (`artifacts/openjdk-native-sync-probe.json`,
`native/mesa/runtime_adapter.c`). Do not claim the snapshot-only repair solved it.

`prepare_sdl_mutex.py` replaces only upstream SDL_CreateMutex construction.
`sdl/SDL_orbismutexattr.h` supplies native pointer-sized attribute storage between
two canaries, validates native calls, and cleans up failed initialization. The
remaining genuine upstream mutex, condition and generic RWLock operations are
unchanged. No global pthread interposer or modifications to stable Java/Mesa/GLFW.
The native probe now checks recursive mutex construction before environment use.

PC `test_sdl_environment.py --native-mutex-abi` passes 2021 environment checks
plus16 native-attribute fixture checks, including deliberately injected init,
settype, mutex-init, destroy failures and canary corruption. Actual host pthreads
provide normal locks; the fixture is explicitly not a PS4 kernel pass.
`test_sdl_rwlock.py --native-mutex-abi` passes the same30000-operation concurrent
test through the repaired constructor. Final ELF checks bind the compiled overlay,
header and actual constructor disassembly. The original four-byte local is gone.

Current build `alilauncher-sdl3-232904b6c2b54b71`, app0.11/titleALIP26301.
Delivered `/data/pkg/AliLauncher-26.3-Port-Check-0.11.pkg`,31719424 bytes,
full FTP readback SHA256 `e08fd07cd3b102bd6d104a51b98b4800f429fd388b4db73304939461b418ae7c`.
Receipts: `sdl3-orbis-library-v5`, `sdl3-orbis-present-{build,package,delivery}-v5`,
`sdl3-environment-reference-v2`, `sdl3-rwlock-reference-v2`, `sdl3-rwlock-link-v3`,
`sdl3-console-validator-reference-v5`, `minecraft263-milestone-v10`.
Delivery receipt is authoritative for the exact PKG/upload state.

Historical0.11 manual gate is now passed by the evidence above. Working
AliLauncher/worlds and Java25/C1 physical0.06 remain unchanged. No
Minecraft26.3 title/gameplay or performance claim.

## Historical SDL environment candidate 0.10

The user reports normal home return from 0.09. Two physical runs are archived:
`2363862751` and `3009055170`, build `alilauncher-sdl3-4510ec676b5040a6`.
Both deliberately returned code92/EPROTO at `after-SDL-environment-read`, after
85.046/90.152ms. Both fault/stack files are empty, workers joined, and the shell
exit request was recorded. SDL_Init, window creation and presentation did not
run. This is progress beyond the old native fault, **not a presentation pass**.
Archive: `artifacts/sdl3-console-result-0.09.json`; raw collection:
`G:/OrbisCraft-Builds/minecraft263-console/run-20261101T173135502959Z`.

0.09 assumed that a plain C `setenv` would update SDL's environment snapshot.
[SDL documents that it does not](https://wiki.libsdl.org/SDL3/SDL_GetEnvironment).
The old logs do not distinguish missing/different cached values, the snapshot
creation time, or the native getter result. Do not invent those details.

0.10 adds `sdl/SDL_orbisenvironment.{c,h}`. It copies actual native values with
`SDL_SetEnvironmentVariable`, then verifies the genuine cached and unsafe/native
readbacks. The main thread checks each libc setter/readback before starting its
worker. Preflight records a numeric native/unsafe/cached comparison and five
sync results. No environment dump or authentication storage is read. Window
creation synchronizes the WSI extent through the same adapter. Keep environment
writes serialized before additional workers start. No interposer/global getenv
replacement, fake results, disabled locking, or renderer/JVM changes.

`test_sdl_environment.py` executes real upstream portable environment/hash-table,
persistent-string/TLS, atomic and lock code with actual host pthreads. 2020 checks
pass: stale snapshot reproduction, synchronization,1000 repeated updates,
validation errors and isolation. It selects exact upstream dependency functions
and documents the Windows CRT seam; it is not a PS4 environment pass.
Final ELF checks verify the generic RWLock and the new environment adapter are
actually linked. Build, SELF/OELF/lifecycle/import checks, package extraction and
full-file FTP readback pass. Stable launcher/Java17/bridge hashes remain unchanged.

Delivered `/data/pkg/AliLauncher-26.3-Port-Check-0.10.pkg` (31391744 bytes),
SHA256 `25f09c3d19e6fc7b1b689e86fe0a279982216453022862137943e92886857f0e`.
Build `alilauncher-sdl3-a0fc1cbb520b4c5e`, title `ALIP26301` only.
Receipts: `sdl3-orbis-library-v4`, `sdl3-orbis-present-{build,package,delivery}-v4`,
`sdl3-environment-reference-v1`, `sdl3-rwlock-link-v2`,
`sdl3-console-validator-reference-v4`, `minecraft263-milestone-v9`.

Manual test: launch once; report changing colors/emerald blocks then home,
home without colors, a PS4 error, or black beyond90seconds. No input/world test.
Physical SDL initialization/presentation and Minecraft26.3 remain unverified.
The separate Java25/C1 selected physical0.06 milestone is preserved.

## Historical SDL3 lock repair candidate 0.09

Physical0.08 **failed**, but its bounded frame capture identifies the caller.
Run2447496785/build `alilauncher-sdl3-6fb30c06a0b04603`: SIGSEGV in the native
operation called by `SDL_LockRWLockForReading`. Own ELF disassembly and frames
resolve `SDL_FindInHashTable` (`SDL_hashtable.c:348`) → native reader lock;
callers are SDL_GetEnvironmentVariable → SDL_getenv → SDL_GetHint →
SDL_AddHintCallback → SDL_InitLog → SDL_Log. It failed in the dedicated-log
preflight at107.783ms, before any window/Vulkan work. The logging callback itself
was not reached. The native ABI/handle failure underneath is not yet distinguished.
Archive `artifacts/sdl3-console-failure-0.08.json` binds original build/package,
raw logs, own ELF main address/base and actual addr2line output. Raw collection:
G:/OrbisCraft-Builds/minecraft263-console/run-20261101T172010135678Z.

0.09 selects genuine upstream `thread/generic/SDL_sysrwlock.c` instead of
`thread/pthread/SDL_sysrwlock.c` for SDL only. It preserves reader sharing and
writer exclusion through real recursive mutexes and conditions. No lock is
disabled or converted to a fake successful stub. Mesa/Java/GLFW are unchanged.
`test_sdl_rwlock.py` executes actual generic-RWLock, pthread mutex/condition and
atomic sources on PC with4 readers/2 writers/30000 operations/10000 writes,
checking active reader/writer exclusion, null locks and shared/recursive cases.
This verifies PC locking, not physical PS4 operation.

Native preflight now checks SDL calloc zeroing and real SDL environment lookup,
plus generic shared/exclusive lock behavior. All prior real SDL/Vulkan/VideoOut
tests and bounded stage/caller evidence remain. Physical0.09 repair/presentation
is pending; no Minecraft26.3 or unmeasured performance claim.
Receipts: `sdl3-orbis-library-v3`, `sdl3-orbis-present-{build,package,delivery}-v3`,
`sdl3-rwlock-reference-v1`, `sdl3-console-validator-reference-v3`.

## Historical SDL3 diagnostic candidate0.08

Physical0.07 **failed**, run2304573974/build `alilauncher-sdl3-940898fea8ae40e6`.
GNM entry validation, worker creation and stack query passed; last trace was
`before-SDL-Init` at75.168ms. Native SIGSEGV recorded PC0x80000af7c,
SP0x7eede70d0, FP0x7eede7150 and fault address0x100000189a7. The PC is outside
the application's mapped main address; its native caller was not captured.
No SDL window, Vulkan surface/swapchain or frame existed yet. Exact cause is
unconfirmed. This is not evidence of a GPU allocation/shader or Java failure.
Original0.07 logs/receipts are frozen by `artifacts/sdl3-console-failure-0.07.json`;
raw collection G:/OrbisCraft-Builds/minecraft263-console/run-20261101T170845718146Z.

0.08 uses SDL's real logging callback with a dedicated bounded file, replacing
inherited stderr output. It adds before/after observations around the unchanged
TLS/environment/ticks/filesystem/app-metadata/event initialization calls. All
selected SDL sources retain frame pointers. The original fatal handler now
also records at most16 caller addresses whose aligned, increasing frames lie
strictly within the registered current worker stack. It never changes context,
suppresses faults or recovers. `test_sdl_stack.py` executes the real walker on
supplied PC frames and rejects invalid bounds/cycles; no PS4 fault is simulated
as a pass. `prepare_sdl_trace.py` retains every original operation.

The direct SDL/Vulkan/presentation test remains unchanged. **0.08 is not claimed
to fix the crash before hardware evidence.** No repeated input exercise is
required: launch once, report colors/home/error/black>90s, keep FTP enabled.
Current receipts: `sdl3-orbis-library-v2`, `sdl3-orbis-present-{build,package,delivery}-v2`,
`sdl3-stack-reference-v1`, `sdl3-console-validator-reference-v2`.
Post-test collect_portcheck.py → verify_sdl_console.py now retain fault and
bounded caller-frame details even when a completion summary is absent.

## Java25 physical milestone and historical SDL3 candidate0.07

**Physical0.06 passed its selected Java25 interpreter and C1 tests** on the real
base PS4/FW11.00. Build `alilauncher-java25-6a435f0d906e42c6`; interpreter
run2687387462, C1 run1999114215. Both VM create/destroy returned0, reached phase105
and checksum620003808096. The interpreter had no compiled arithmetic nmethod
(flags1); the C1 process had an active installed level1 C1 nmethod (flags31).
ScopedValue, SequencedCollection, platform thread, ArithmeticException,16MiB
live-data GC and selected NIO image metadata/read permission/directory checks
passed. Native worker join/fresh-process handoff and normal user-confirmed home
return completed. No critical native fault or timeout was recorded.

Elapsed diagnostic lifetimes: interpreter1.876871s; C1 process1.747903s. These
include setup/hash/logging and different execution modes; they are neither a
controlled JIT speedup benchmark nor Minecraft startup/FPS measurements.
FullJava25 class-library, virtual-thread, TLS and complete native canonicalizer
compatibility remain unverified. Evidence `artifacts/java25-console-success-0.06.json`
freezes both original runs/receipts. Raw logs:
G:/OrbisCraft-Builds/minecraft263-console/run-20261101T163338632839Z.

Current0.07 links170 selected SDL3.4.14 units, including genuine events, gamepads,
pthread mutex/condition/thread support, generic mutex-based SDL semaphores and
the new Orbis input/video/timer adapters. All selected archive objects strict-link;
no unresolved methods are faked. Unused peripherals use genuine upstream
unsupported paths. SDL audio devices, SDL_GPU API backend, external process/URL
launch, dialogs and filesystem convenience routines are not ported. Minecraft's
future direct Vulkan path is separate from SDL_GPU. No JVM/EGL/Zink is linked.

The native probe tests SDL threads/recursive mutex/semaphore, event queue, actual
SDL Vulkan window/surface, AMD Liverpool selection, swapchain, GPU render-pass
clears and real VideoOut registered dimensions/submitted/acknowledged flips.
Expected visible output is12s of changing colors/emerald blocks and an8x8 mouse
marker. Input counters are optional evidence, not a blanket physical-input pass.
Touchpad button20, text-vs-key events, PS4 descriptor and8ms pad polling are
adapted without modifying the established GLFW path. Gyro, touchpad coordinates,
full software cursor and live swapchain resize are not implemented/verified.

0.07 is a PHYSICAL-TEST CANDIDATE, not proved SDL presentation orMinecraft26.3.
Receipts: `sdl3-orbis-library-v1`, `sdl3-orbis-present-{build,package,delivery}-v1`.
Build: build_sdl_library.py → build_sdl_probe.py → package_sdl_probe.py →
deliver_sdl_probe.py. Post-test: collect_portcheck.py → verify_sdl_console.py.
The SDL parser rejects stale builds, missing cleanup, native errors and missing/
stale present acknowledgments; synthetic fixtures are never console evidence.
Original Java25 deliverables remain available; this only updates ALIP26301.
Existing AliLauncher2.31/rescue, worlds/accounts and Java17 stay unchanged.

## Port Check0.06 — historical bundled Java25 filesystem JNI

Physical0.05 made a verified partial advance: run2067527315/build
`alilauncher-java25-db93906ba9bb4766` created the actual25 VM (JNI returned0
at1.664717s), loaded/invoked major69 Native25Smoke, caught a Java exception,
destroyed the VM (return0), joined the native worker and requested shell exit.
The user confirms normal home return. No unhandled native fault or timeout was
recorded. This verifies JNI startup/teardown, not the complete interpreter/C1
probe. First exception: `java.lang.UnsatisfiedLinkError: 'int
sun.nio.fs.UnixNativeDispatcher.access0(long, int)'`. C1 did not start.
The complete log/receipt snapshot is `artifacts/java25-console-result-0.05.json`;
raw collection G:/OrbisCraft-Builds/minecraft263-console/run-20261101T162241886112Z.

0.06 reuses the existing checked Orbis filesystem/backend/kernel seams,
recompiled with actual25 JNI declarations. prepare_fs25.py handles the changed
access0 int-errno contract, renamed read0/write0/readdir0 and unchanged
open0/close0/opendir0/closedir. Obsolete17 stat1/exists0 are removed. Permissions,
native errors, directory record validation, generation-tagged token ownership,
interruption bounds and cleanup remain genuine. No fake file success/content.
The major69 probe adds Files.isReadable and directory enumeration of the runtime
lib folder before the original API/checksum/thread/GC/real-C1 checks.

PC-only evidence `java25-fs-reference-v1.json` executes production JNI in a
desktop25 VM with source-built25 UnixException and injected kernel seams. It
tests denied access, malformed directory records, stale handles, capacity/error
cleanup,800 concurrent directory lifecycles and actual host-file byte reads.
No PC test is a PS4 filesystem or C1 pass. The physical0.05 partial success must
not be promoted to a complete Java25 runtime pass.

Current0.06 receipts: `java25-bootstrap-support-v4.json`,
`java25-bootstrap-link-v5.json`, `java25-console-smoke-{build,package,delivery}-v5.json`,
`java25-probe-interface-v3.json`, `java25-console-validator-reference-v5.json`.
Build support → bootstrap → smoke → package → delivery. Collect/verify actual
results with collect_portcheck.py → verify_java25_console.py. Two fresh native
processes remain; C1 is requested only after a complete interpreter pass.
Working AliLauncher2.31/Java17/rescue and all worlds/account data are unchanged.
NIO remains partial; SDL and actualMinecraft26.3 are still separate future gates.

## Port Check0.05 — historical Java25 NIO bootstrap repair

Physical0.04 **failed** in interpreter mode, run2546679933, build
`alilauncher-java25-52b2eddf4f4f4033`. At1.344291s the last breadcrumb was
`call_initPhase2` begin (stage60). The native observer recorded `_exit(1)`;
caller offset0x16fbb9 maps to `permit_forbidden_function::_exit(int)`. C1 did
not start. The class log ends with UnixNativeDispatcher, native-library loading,
UnsatisfiedLinkError and initialization/error-reporting classes. The exact Java
exception message was not captured, so it is not invented here. The earlier
handled CPU-feature-probe SIGSEGV is not an unhandled native fault.

The0.04 static registry omitted `JNI_OnLoad_nio` and UnixNativeDispatcher's
native methods; this omission is confirmed in its build.0.05 compiles genuine25
`nio_util.c` and a Java25-specific metadata JNI adapter over the existing checked
Orbis stat backend. Java25 `stat0` returns int errno; Java17 returned void/threw.
The new adapter uses genuine javac25-generated declarations and preserves errors,
metadata canaries and field descriptors. It advertises no unsupported capability.
Because SDK getcwd is ENOSYS, the genuine upstream `sun.nio.fs.chdirAllowed=true`
branch resolves relative paths against absolute user.dir. No cwd is fabricated.

0.05 also captures Java PrintStream bytes from the genuine libjava handleWrite
helper into a bounded1MiB `j25-<run>-java.log`, preserving original IO/results/
errno. Non-console Java writes are excluded. Actual25 NIO image-attribute and
missing-file checks supplement the original API/checksum/thread/GC/C1 test.
The two modes remain separate native processes; interpreter completion never
counts as proof of C1. This is not yet a working Java25 PS4 runtime.

PC evidence: `artifacts/java25-nio-reference-v1.json` executes the production
adapter with source-built25 Unix attribute classes in a real desktop25 VM;
kernel stat is injected, not PS4 execution. `java25-console-output-reference-v1`
executes real capture code with injected original IO, verifying bounds/results/
errno. The strict native links and extracted-PKG checks also remain PC-only.

0.04 original logs/receipts are frozen by `java25-console-failure-0.04.json`;
collection G:/OrbisCraft-Builds/minecraft263-console/run-20261101T160542217280Z.
Current0.05 receipts: `java25-bootstrap-support-v3.json`,
`java25-bootstrap-link-v4.json`, `java25-console-smoke-{build,package,delivery}-v4.json`,
`java25-probe-interface-v2.json`, `java25-console-validator-reference-v4.json`.
Run build_java25_support → build_java25_bootstrap → build_java25_smoke →
package_java25_smoke → deliver_java25_smoke. Collect with collect_portcheck.py,
then verify_java25_console.py. Old receipts below are historical.

## Port Check0.04 — historical differential startup diagnosis

Physical0.03 run1701321 completed class-loader setup, code cache/stubs, heap,
interpreter, `init_globals2`, core Java-class initialization and
`set_init_completed()` (last breadcrumb at1.220103s). JNI_CreateJavaVM did not
return. Only trace/vm.log exist: no summary, timeout or HotSpot fatal log. The
user saw a crash. The exact native cause and address are not yet known. See
`artifacts/java25-console-failure-0.03.json`; original0.03 receipts/logs remain intact.

The0.03 trace also shows native resolver stages626/627 only. The private-libc
export was not reached; genuine upstream JDK fallback produced the canonical
name. This is not proof of complete native realpath support. Existing runtime
and probe files were independently hash-verified; no fake file contents or
missing-image success was introduced. Canonicalizer metrics retain that distinction.

0.04 first starts the genuine Java25 interpreter with-Xint. Only after its Java
API/checksum/thread/GC tests and DestroyJavaVM succeed does native LoadExec request
a separate C1 SELF process. The C1 process performs the real nmethod inspection.
No JVM is destroyed/reinitialized in one process. An interpreter pass is never
reported as C1 success. Both modes disable the unsupported debugger-attach path;
this is not asserted to be the cause of0.03's crash.

Both executables contain bounded fault observation inside the existing HotSpot
signal dispatcher plus abort/exit wrappers. Observers do not replace signal
handlers, mutate context, suppress errors or recover. Expected handled signals
are separate from unrecognized fatal signals. The32-entry budget cannot consume
the separate32 critical-record budget. Native frame PCs and image-relative
offsets are recorded even if normal HotSpot reporting fails. PC tests execute
the real observer/context decoder with supplied firmware bytes, checking bounds,
unchanged context and preserved errno; no physical fault is simulated as a pass.

Additional markers cover the complete final VM startup path. Thread/class-init
logs rotate at1MiB. Tests are bounded to3min per fresh process,6min total. This is
a diagnostic candidate, not a claimed fix or working Java25 PS4 runtime. The
working launcher, runtimes, worlds and accounts remain untouched.

Current0.04 receipts: `java25-console-smoke-{build,package,delivery}-v3.json`,
`java25-fault-reference-v1.json`, `java25-probe-interface-v1.json`,
`java25-console-validator-reference-v3.json`.0.02/0.03 receipts below are historical.

## Port Check0.03 repair history

Physical0.02 failed. Run1694411 records a HotSpot internal fatal error at
`classLoader.cpp:395`: `jimage file name is null`. The actual
`JDK_Canonicalize` call returned negative, so bootstrap got no canonical image
name. The image/probe hashes and bounded memory/signal/jump gates passed first.
No Java bytecode, compiled method or GC test ran. The VM fatal record reports
0.181711 seconds of VM uptime; this was not the three-minute watchdog or a
reported OOM. Original logs and build/package receipts are preserved by
`artifacts/java25-console-failure-0.02.json` and its unique evidence archive.

Disassembly of the exact0.02 binary shows its SDK `realpath` uses Linux
proc-fd/readlink logic. The precise failing native errno was not captured in0.02.
Candidate0.03 redirects the real upstream25 canonicalizer to the established
checked Orbis native resolver, recompiling that project adapter against25.
It validates the actual `libSceLibcInternal` export's module/segments/executable
mapping and output bounds. Native errno ABI remains explicitly unavailable;
unknown failures are not fabricated as a specific filesystem error.

Before JNI_CreateJavaVM,0.03 now canonicalizes both the verified runtime image
and probe JAR. If the resolver is unavailable, it saves a failure summary and
returns normally without claiming VM success. Additional real startup markers
cover class loading, code cache, CPU stubs, heap, continuations, interpreter,
compiler and Java classes. No initialization calls are skipped.

85 PC injected-boundary tests pass, including the actual upstream Java25
canonicalizer's success, native-failure and short-buffer paths. These tests do
not execute native PS4 syscalls or the Java25 VM. The strict-linked0.03 binary
calls the checked resolver; its physical result remains pending.

Current receipts use `java25-bootstrap-support-v2.json`,
`java25-bootstrap-link-v3.json`, `java25-console-smoke-{build,package,delivery}-v2.json`,
`java25-realpath-reference-v1.json` and `java25-console-validator-reference-v2.json`.
Earlier receipts listed below remain historical evidence for0.02.

## Physical evidence as of November 1, 2026

* User confirmed 2.31 launches the existing Minecraft instance past error92.
* Separate ALIP26301 Port Check0.01: actual AMD Liverpool Vulkan draw, SPIR-V
  pipeline, submission/fence completion, pixel readback and cleanup passed.
  Run1441589, build `alilauncher-263-vulkan-66404b9ddde44fc0`. Five original
  logs are archived under
  `G:/OrbisCraft-Builds/minecraft263-console/run-20261101T123234266414Z`.
* Driver reports Vulkan1.3.359. Feature/extension advertisement is not individual
  execution coverage. Heap sizes are not free application memory. No HDMI
  presentation, SDL3, Java25, Minecraft26.3 or FPS is established by that test.
* Port Check0.02 failed during canonicalization before executing Java.0.03 is
  a historical repair candidate that failed later. Returning home does
  not establish a pass; use the verifier below.

## Source and build evidence

`source.lock.json` binds FreeBSD OpenJDK25.0.5 commit
`2ec605459248a1a1414271800a5af2431cd2dabe`, SDL3.4.14 and host build tools.
Host Temurin25 is used only to compile/generate the BSD image; no host VM or
host class-library image is copied into the PS4 package. OpenJDK/SDL/upstream
licenses and authorship remain intact; AliHashemYT attribution does not replace them.

The source-built BSD/unix/share java.base image has7417 class files, classmajor69,
and22 required bootstrap/BSD classes verified. Windows runtime classes are
excluded. Image SHA256:
`83986a57a5152550cf0c6954e0f80e53fdfdd259bd3aa94e8ee4204c75ff3d1a`.
It is not a complete Minecraft Java25 module/native-library distribution.

614 selected real Java25 VM units, C1, SerialGC, x86-64 copy/safe-fetch assembly,
OS adapter and65 libjava units compile. The separate bootstrap and test executable
strict-link without undefined symbols or duplicate definitions. No Java17 VM
objects are mixed in. Legacy low-level project adapters are recompiled against
the new headers: threads, clocks, signal context/FPE codes, jump pairs, memory,
module identity, semaphores and filesystem metadata.

Java25 jimage/ZIP use genuine new upstream implementations plus the existing
zlib1.3.2. SDK stat layouts are translated at the boundary; native unnamed
semaphores use the working Orbis adapter. JNI symbols resolve through a sorted
immutable table of actual linked exports. Missing native operations fail explicitly.

Key receipts in `H:/JAVA PS4/artifacts`:

| Receipt | Meaning |
|---|---|
| `alilauncher-physical-2.31.json` | User-confirmed existing Minecraft launch |
| `minecraft263-console-v1.json` | Physical native Vulkan0.01 draw/readback |
| `java25-source-image-v12.json` | New source-built BSD java.base image, PC build only |
| `java25-bootstrap-link-v2.json` | Strict native bootstrap link, not execution |
| `java25-bootstrap-support-v1.json` | Java25 jimage/ZIP/JNI registry build |
| `java25-reference-v1.json` | Host Java25 interpreter/C1; Java17 rejects major69 |
| `java25-console-smoke-build-v1.json` | Exact0.02 native binary, class/JAR/image hashes |
| `java25-console-smoke-package-v1.json` | SELF/TLS/PKG validation and extracted payload hashes |
| `java25-console-smoke-delivery-v1.json` | FTP full-file readback, if upload succeeded |
| `java25-console-validator-reference-v1.json` | Synthetic parser rejection tests only |
| `java25-console-results-latest.json` | Physical0.02 results, after collection |

## Reproduction in this existing development workspace

Use Python3.12, LLVM-Mingw20250709, public OpenOrbis0.5.4 and the pinned source
archives. Scripts write unique build directories on G:, never delete stable outputs.
Run from `H:/JAVA PS4`; each command must succeed before continuing:

```powershell
python native/minecraft-263/fetch_sources.py
python native/minecraft-263/build_java25_slice.py
python native/minecraft-263/build_java25_slice.py --extended
python native/minecraft-263/build_java25_platform.py
python native/minecraft-263/build_java25_core.py
python native/minecraft-263/repair_java25_core.py
python native/minecraft-263/relink_java25_core.py
python native/minecraft-263/build_java25_assembly.py
python native/minecraft-263/build_java25_image.py
python native/minecraft-263/build_java25_libjava.py
python native/minecraft-263/build_java25_support.py
python native/minecraft-263/build_java25_bootstrap.py
python native/minecraft-263/test_realpath25.py
python native/minecraft-263/verify_java25.py
python native/minecraft-263/build_java25_smoke.py
python native/minecraft-263/test_fault25.py
python native/minecraft-263/verify_probe25_interface.py
python native/minecraft-263/verify_java25_console.py --selftest
python native/minecraft-263/package_java25_smoke.py
python native/minecraft-263/audit_state.py
```

This reuses hash-bound source/SDK/CRT/adapter/zlib artifacts from the established
project. It is not yet a clean-machine public CI recipe. Historical failed
inventories are retained; core/repair scripts intentionally document which
disabled sources are excluded and which real compilation/link failures were fixed.
Host jlink needs the local, build-tool-only BSD-target recognition patch generated
by `prepare_jlink_host.py`; it preserves WINDOWS host I/O. `build_java25_image.py`
calls that setup. The patch is not included in the BSD runtime image.

## Port Check0.04

Updates only the separate ALIP26301 app. No game or account data is read. It
checks the entire image and probe JAR SHA256, identifies its actual loaded module,
configures a64MiB max heap, explicit memory policy, C1, SerialGC and two processors.
The8MiB native worker calls real JNI_CreateJavaVM, executes major69 bytecode,
checks Java25 ScopedValue/SequencedCollection, verifies arithmetic checksum,
inspects the arithmetic method's installed active C1 nmethod, starts a Java thread,
tests an exception and live data across GC, then calls DestroyJavaVM.

The three-minute bound applies only to this standalone test. It is not a gameplay
timer. VM creation, Java execution, C1 installation and destruction are separate
results. Low-frequency per-run JSON stages and a bounded1MiB VM log expose the
first failing stage. Native fatal logs use a per-run HotSpot ErrorFile. Main-thread
timeout reporting does not read concurrently changing VM internals.

```powershell
python native/minecraft-263/deliver_java25_smoke.py
# User manually installs/launches0.02; do not remote-control the console.
python native/minecraft-263/collect_portcheck.py
python native/minecraft-263/verify_java25_console.py
```

FTP is anonymous192.168.1.15:2121, one connection at a time. Collector accepts only
bounded port-check run logs, not accounts, vaults, tokens, SaveData or worlds.
Do not treat an absent summary, timeout, crash or successful shell exit as a pass.

## Remaining gates

1. Execute and repair Java25 JNI/C1/thread/GC on the physical PS4. Virtual threads,
   continuations, safepoints and generated-code paths need their own expansion.
2. Finish Java25 native net/NIO/crypto and required extra modules. Current image
   resource warnings (break iterator, blocked certificates/public suffix/policy
   resources) need closure before claiming full TLS or Minecraft compatibility.
   No certificate validation bypass is allowed.
3. Full SDL3 core/thread backend and LWJGL3.4.3 JNI, beyond the compiling adapter
   components. Verify window/VideoOut presentation, mouse/keyboard/gamepad events,
   cursor, resolution transitions and audio. SDL controller enumeration does not
   prove vanilla Minecraft controller gameplay support.
4. ShaderC/SPIRV-Cross/VMA native integrations and actual direct-Vulkan SDL/WSI
   presentation tests. Keep OpenGL/Zink rescue separate; no renderer speedup claim.
5. Entitlement-verified official26.3 client/libraries/assets install into the
   isolated `i-263-vanilla` directory. Current target descriptor remains disabled
   until runtime gates pass. No proprietary client/assets bundled in these PKGs.
6. Actual Minecraft title, fresh separate world, input/audio/network/save/reload,
   normal exit and measurements on base PS4. Never migrate previous worlds automatically.
