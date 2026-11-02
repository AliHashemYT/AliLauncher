# OpenJDK 17 Zero for Orbis: current component build

**Latest hardware result: Diagnostics 1.31 passes Java archive reading and
system class loading from a compressed JAR** in the same VM as the prior
arithmetic, GC, worker/JNI, ZIP and NIO metadata probes. VM destruction returned
zero and the user confirmed normal exit. See [the exact-run JAR evidence](jar-classpath.md)
and [NIO evidence](nio-metadata.md). The baseline narrative below preserves
each earlier milestone.

**Java bootstrap, observed GC and four-worker JNI stress passed on the physical PS4 in Diagnostics 1.27.** The
source-built Zero VM returned `JNI_OK`, executed verified Java arithmetic,
a JNI callback, a worker thread/allocation check and Java file I/O, then
returned `JNI_OK` from `DestroyJavaVM`. The user confirmed normal Circle exit.
The new run also observed weak-reference collection and completed 256
monitor-coordinated JNI callbacks across four Java workers with no errors.
These prove bounded runtime stages: full runtime compatibility,
LWJGL integration and Minecraft gameplay remain unverified. Native `realpath`
lookup still returns ENOENT with zero path calls, and native Play stays locked.
Earlier crash runs and their frozen inputs remain separate historical evidence.

## Reproduce the work on this Windows host

```powershell
pwsh -NoProfile -File scripts/bootstrap-openjdk-source.ps1
pwsh -NoProfile -File scripts/build-libffi-ps4.ps1
pwsh -NoProfile -File scripts/build-openjdk-ps4.ps1 -Scope zero-core -Jobs 4
python native/openjdk/audit-abi.py
```

Use the libffi builder's actual filename if its interface changes. The OpenJDK
compiler expects `build/libffi-ps4/include/ffi.h` and `ffitarget.h`. It uses the
already pinned LLVM 20 Windows binaries, OpenOrbis 0.5.4 and the desktop JDK 17
only to execute upstream header generators. It does not run target ELF code on
the PC and does not require a WSL distribution for component compilation.

The upstream BSD source is pinned to commit
`4393b4c31a406bdf46aea1c092c1828846a5b962`, Git tree
`ccbdd42b8a7fe46cb4d2719ef21d94c02c01b467`. Its source version configuration is
17.0.20, and its Java class-file format is 61.0. `native/openjdk/source.lock.json`
also records SHA-256 for the license files, interpreter sources, platform glue,
version configuration and header generator inputs. The bootstrap checks the
tree and hashes, uses command-local Git ownership configuration, and preserves
checkouts with local changes instead of resetting them.

`native/openjdk/compile-native.py` derives class-file constants from the pinned
version file and executes upstream `jvmtiGen.java` and `GenerateJfrFiles.java`.
These are real generated headers, including the classes used by disabled-JFR
call sites. The scope chooses Zero, shared runtime, class loading, JNI, SerialGC
and supporting units; it excludes C1/C2, JVMTI implementations, JFR, CDS and
other GCs according to the selected feature flags. All compiled source files,
commands, errors and generated-header hashes are recorded in
`build/openjdk-ps4/compile-report.json` and `artifacts/openjdk-native-compile.json`.

## Artifacts and evidence boundaries

- `libfdlibm.a`: all 57 pinned OpenJDK floating-point implementation units,
  compiled with strict aliasing disabled, floating-point contraction disabled
  and explicit little-endian word selection. The separate diagnostic math
  probe exercises actual archive functions; its result does not execute Java.
- `libhotspot-orbis-components.a`: the successfully compiled HotSpot units in
  the chosen scope. This archive is deliberately named as components; missing
  OS functions and unresolved symbols are preserved in the build report.
- `liborbis-vm-platform.a`: current stack-bound discovery through
  `pthread_attr_get_np`/`pthread_attr_getstack`, and a nonfaulting heap mapping
  probe through the project's existing Orbis `runtime_host` adapter. Neither
  helper has yet been verified on the console.
- `abi/report.json` and `artifacts/openjdk-native-abi.json`: compile-time
  declaration inventories. They are not kernel ABI or signal-handler evidence.

The existing console foundation passes establish basic VideoOut, input,
storage, memory, thread creation/join, clocks, loopback and mapping behavior.
They do not establish HotSpot safepoints, signal delivery, thread suspension,
stack overflow recovery, JVM initialization or garbage collection.

## Concrete OS bridge work remaining

The complete BSD main OS unit still reaches a missing `sys/sysctl.h`, and
optional performance-monitoring glue includes unavailable BSD scheduler
headers. The Orbis port now supplies actual clocks, page allocation/mapping,
filesystem helpers, native module lookup/unloading and reporting methods in
`orbis_hotspot_primitives.cpp`. The current component archive contains 496 of
498 selected units: the original 492 successfully compiled upstream units,
three project adapters and a recorded extraction of six pinned BSD pthread
lifecycle functions. Its relocatable and strict shared-library ELF links pass.
The real memory adapter implements `os::physical_memory()` and
`os::available_memory()` through read-only `sysctlbyname` queries. Missing,
malformed, zero or inconsistent physical/page counters produce explicit errors;
no RAM values are estimated. System counters are not application heap limits.
The original four
unwind boundary references now resolve through `orbis-unwind.ld`, which uses
the real section definitions from the OpenOrbis SDK. A separate strict SDK
C++ personality/unwinder link passes, and an ELF audit verifies that both
boundary pairs exactly cover nonempty allocated `.eh_frame` and `.eh_frame_hdr`
sections. This is recorded in `artifacts/openjdk-native-link.json`; it does not
execute unwinding on the console or produce a loadable JVM PRX. Diagnostics
1.10 executed the memory queries on hardware: both physical-memory names returned
ENOENT, with intact canaries and an observed 16 KiB page size. No physical or
available RAM value was obtained. Source extraction does not establish native
HotSpot thread execution. `test-memory-reference.py` passed ten injected
desktop cases, including malformed widths, canary corruption, legacy counter
fallback and absent nodes. These are reference fixtures.

The generated thread overlay now provides upstream BSD's disabled OS priority
policy (`ThreadPriorityPolicy=0`, or `UseThreadPriorities=false`). Its table is
a logical priority mapping only; the values are never sent to native scheduling
APIs. Requests for active OS priority changes return `OS_ERR`, and `init_2`
rejects such a policy before the existing signal/runtime-image failure gate.
This resolves the table/set/get link references without asserting an Orbis
priority scale. The compiled target object has not executed in a target JVM.
`python native/openjdk/test-priority-policy.py` exercises the exact generated
methods on PC with minimal Thread declarations: disabled-policy behavior,
rejection of active policies, and null output handling passed. Its separately
labelled evidence is `artifacts/openjdk-priority-policy-reference.json`.

`prepare-source.py` writes generated overlays into the build directory without
modifying the pinned OpenJDK checkout. The POSIX time calls use actual Orbis
process-counter and wall-clock APIs. Native condition variables retain their
default realtime clock until the clock-selection ABI is tested. JNI library
lookup uses project-owned module tokens backed by
`sceKernelLoadStartModule`, `sceKernelDlsym`, and
`sceKernelStopUnloadModule`, rather than treating a native module ID as a
desktop `dlopen` pointer. The future embedding launcher must provide actual
Java-home, libjvm and temporary paths through `ps4jvm_set_runtime_paths`, and
the actual loaded JVM module ID through `ps4jvm_set_bootstrap_module`.
`os::init_2` currently returns `JNI_ERR` explicitly while signal delivery and
runtime-image integration are unverified. These adapters have not executed
Java or been installed as a console JVM.

The SDK mixes BSD-style `siginfo_t`/`sigaction` structures with MUSL-style signal
numbers and a Linux-shaped context declaration. The declared values include
`SIGBUS=7`, `SIGSYS=31`, `SA_SIGINFO=4`; the referenced BSD source uses 10, 12 and
64. This is a comparison, not an assertion that stock FreeBSD is the exact
Orbis signal ABI. The audit also demonstrates that `mc_rip` and `mc_rsp` do not
exist in this sysroot's `mcontext_t`. Clang's FreeBSD target macro does not
convert a header's data layout.

`orbis_declared_compat.h` repairs only two SDK accessor macro typos:
`sa_sigaction` points to the declared `__sa_sigaction` member, and `si_band`
points to the declared poll field. It changes no layouts, flags or signal
numbers. Successful compilation of `signals_posix.cpp` after these repairs
must not be treated as working signal handling.

The pinned SDK `libkernel.so` exports `dlopen`, `dlsym`, `_sigaction`,
`_sigprocmask`, `_sigsuspend`, `pthread_attr_get_np` and `getpagesize`. The libc
archive's `dladdr` and `dl_iterate_phdr` implementations are weak stubs. The
JVM's self-location and native-library paths therefore need explicit module
metadata and the application's Orbis module-loader adapter. A successful
desktop JNI lifecycle test would validate the invocation code only.

The synchronization inventory now also records the SDK's **four-byte**
`pthread_mutexattr_t` and `pthread_condattr_t`. The tagged native implementation
models both as **eight-byte pointer handles**, and Mesa testing reproduced
adjacent-memory corruption when the SDK's four-byte local attr was passed to
the native import. The recorded POSIX overlay allocates aligned eight-byte
backing storage for both attr objects. SDK thread attrs, mutexes and conditions
are oversized declaration views (56/40/48 bytes), not kernel layouts. Their
storage capacity alone does not establish semantics. No global signal/context
or pthread typedef is replaced.

`orbis_sync_probe.cpp` is a real target-import test with canaries immediately
around each eight-byte native handle. Its eight cases cover current stack
bounds, recursive and normal mutex types, the default condition clock, an
absolute timed condition wait with a worker signal and join, TLS, native object
cleanup and all canaries. Build it with:

```powershell
python native/openjdk/build-sync-probe.py
```

The output `build/openjdk-ps4/orbis_sync_probe.o` requires the project's existing
`runtime_host` object. The builder records compilation. Diagnostics 1.08 also
executed the exact probe object in shadPS4 0.19.0: all eight cases passed, all
canaries remained intact, and worker/wait/join return codes were zero. The
report binds that emulator evidence to the run ID and file hashes in
`artifacts/emulator-evidence-1.08`.

The same Diagnostics 1.08 probe passed **all eight cases on the real firmware
11.00 PS4**, with intact canaries, native handle storage of eight bytes, and
zero worker lock/signal/unlock, timed-wait and join codes. The observed main
thread stack was 2,097,152 bytes and the actual default condition clock was
zero. Retrieved capabilities and logs matched app version 1.08 and run ID
`1791307022034-70-1482359`; their hashes, unchanged source/object hashes and
package binding are recorded in `artifacts/openjdk-native-sync-probe.json`.
The read-only FTP evidence is retained in
`artifacts/console-ftp-20261006-191817-555935`. This verifies the standalone
native synchronization imports and backing storage. It does not execute
HotSpot, Java, signal handlers, safepoints, stack-overflow recovery or GC.
The probe installs no signal handlers and raises no deliberate faults.

To rebuild just the changed adapters and recorded overlays while preserving
the previously verified fdlibm object and archive:

```powershell
python native/openjdk/build-port-primitives.py
python native/openjdk/link-components.py
python native/openjdk/audit-abi.py
```

## Module reader and blocked bootstrap

`native/jimage/build.py` compiles the pinned OpenJDK image reader, native image
buffer and an exact recorded extraction of `ZIP_InflateFully`, with real zlib.
Generated overlays bind that inflater and HotSpot's image functions statically;
they do not attempt to load desktop `libzip.so` or `libjimage.so`. Source,
overlay, archive and license hashes are retained. This is not a full libzip.

The pinned SDK's `mode_t` declaration makes its `struct stat` differ from the
120-byte Orbis native view implemented by shadPS4 0.19.0. The reader uses a
local explicit view with offset assertions and adjacent canaries, rather than
changing global SDK types. The genuine target reader extracted `Object.class`
from a desktop JDK image in shadPS4 and matched the independent desktop
extraction byte for byte. The separate compressed java.base fixture produced
by jlink is 9,499,679 bytes; its stripped Object.class is 1,493 bytes. Diagnostics
1.10 passed all four reader checks on the console: native file metadata, missing
file rejection, image open, and class-byte comparison. It extracted all 1,493
bytes correctly. Its matching run is `1791328002538-75-1403293`, retained in
`artifacts/console-ftp-20261007-010830-734123`; archive/object/fixture/package
bindings are in `artifacts/jimage-native-console.json`. Neither desktop image is
represented as an Orbis runtime or executed as Java.

`scripts/test-openjdk-emulator.py --bootstrap` actually calls the linked
`JNI_CreateJavaVM`. It returns `JNI_ERR`, with null VM/environment pointers,
through the retained production initialization gates; shell exit completes.
shadPS4 returns stubbed memory-query outputs, which the adapter rejects.
This verifies invocation of the native entry point, not VM creation, bytecode
execution, JNI methods, GC, signals or console compatibility.

```powershell
python native/jimage/build.py
python native/jimage/build-console-probe.py
python native/openjdk/link-components.py
python scripts/test-openjdk-emulator.py --bootstrap
./scripts/build-ps4.ps1 -JvmFoundationProbe
./scripts/test-ps4-emulator.ps1 -JvmFoundationProbe
```

Diagnostics 1.10 is a 30,867,456-byte validated/extracted PKG, staged at
`/data/pkg/PS4-Java-Diagnostics-1.10.pkg` with FTP read-back hash verification.
Its four image checks passed on hardware; memory counters were unavailable.
The original 1.08/1.09 verified component artifacts are preserved.

## Native memory pools and controlled signal probe

Diagnostics 1.11 is a separate build under `build/ps4-jvm-os/`, uploaded and
read back at `/data/pkg/PS4-Java-Diagnostics-1.11.pkg`. Hardware run
`1791329476984-82-1840551` passed pool queries with intact canaries: direct
capacity 4,831,838,208 bytes, largest free direct span 4,823,449,600 bytes, and
flexible availability 445,644,800 bytes at the probe time. These are distinct
pool measurements, not physical RAM or a JVM heap allowance. SIGUSR1 arrived
once with siginfo signal 30; restore returned zero and no handler was retained.
The stock-BSD context check failed, reading candidate length 2. Evidence remains
in `artifacts/openjdk-os-probes-console.json`. The UI has a separate JVM detail page to avoid
overlapping status rows.

`orbis_pool_probe.cpp` queries `sceKernelGetDirectMemorySize`,
`sceKernelAvailableDirectMemorySize` and `sceKernelAvailableFlexibleMemorySize`.
Local declarations use pointer outputs with adjacent canaries and sentinel
checks; the pinned SDK declares two outputs as scalar values. This is read-only:
it neither allocates memory nor interprets direct-pool capacity as physical RAM.
Direct and flexible pools remain distinct. The pinned emulator routes anonymous
private mappings through its flexible pool; a future JVM allocation policy must
measure the allocator it actually uses and retain explicit heap limits.

`orbis_signal_probe.cpp` uses an explicit, local BSD comparison view for the
action and mask. It first queries the existing action/mask, detects unwritten
stub outputs, preserves any already-owned handler, and confirms an installed
SA_SIGINFO callback before sending SIGUSR1 to its own current thread. The handler
only reads context fields and records primitive values. The probe checks the
candidate context length and stack pointer against the native current-thread
stack. It raises no deliberate memory fault and writes no context fields.
Successful delivery restores the prior action/mask; a timeout retains the
callback so a delayed signal cannot reach a restored default handler.

Eleven injected PC boundary cases passed, including stub rejection, owned-action
preservation, read-back mismatch, delayed delivery and installation failures. They
are not native signal-delivery evidence. In shadPS4, native pool queries pass;
its stubbed action output is detected and the self-signal is skipped. No global
SDK signal/context types or HotSpot initialization gates have been changed.

```powershell
python native/openjdk/test-signal-reference.py
python native/openjdk/build-os-probes.py
./scripts/build-ps4.ps1 -JvmOsProbe
./scripts/test-ps4-emulator.ps1 -JvmOsProbe
```

The next runnable JVM configuration should keep Zero, SerialGC, one active
processor initially, `ThreadPriorityPolicy=0`, explicit small heap/stack limits, and the console's
16 KiB page size. The standalone probe establishes main-thread stack bounds
and basic native synchronization. Establish real native signal delivery/stack
masks and HotSpot thread lifecycle next. The current memory, module, filesystem
and clock interfaces still require execution in a real VM. Link all required
class-library natives and an Orbis Java runtime image, successfully create the VM, then
execute threading, GC, JNI and exception probes before trying Minecraft.

## Context experiment and class-library components

Diagnostics 1.12 preserves the original 1.11 source/build and generates a
recorded overlay under `build/openjdk-context-probes/`. Its comparison offset
is 64 bytes, based on [this PS4 port's context observation](https://github.com/orbis-ports/orbis-compat/blob/master/src/orbis_boot.cpp).
The probe requires matching saved code/stack selectors, a plausible aligned
context length, saved SP within the actual native thread stack, and saved PC
inside a committed readable/executable mapping from `sceKernelVirtualQuery`.
The callback reads a bounded register prefix; it performs no allocation,
logging, mapping query or context writes. Mapping validation occurs after
delivery and restoration. This does not test fault recovery, FP state,
alternate stacks or safepoints.

Twenty-two injected PC boundary cases passed, including mapping stubs, missing
execute permission, uncommitted/out-of-range mappings, canary corruption and
invalid context anchors. Full-component shadPS4 smoke passed while detecting
the signal stub and skipping delivery. The checked 1.12 PKG is staged at
`/data/pkg/PS4-Java-Diagnostics-1.12.pkg` with matching FTP read-back hash;
the retrieved run `1791330279420-86-1837657` confirms prefix 64, code/stack
selectors, current-thread stack membership, context length 1152, one delivery
and successful restoration. The subsequent executable-address query returned
`-2147352563` / `0x8002000d` / EACCES (13), with intact canaries. Thus the
combined probe remains failed. The prefix observation alone does not establish
the complete signal ABI, FP state or fault recovery. Evidence is bound to the
package/objects in `artifacts/openjdk-context-probes-console.json`.

Diagnostics 1.13 preserves those artifacts and adds original module enumeration
code based on the SDK's 352-byte module-info view and the element-count
API usage in [flatz's homebrew](https://github.com/flatz/ps4_remote_pkg_installer/blob/master/module.c).
It queries after signal restoration, checks output canaries and segment counts,
rejects empty/overflowing ranges, and requires both a known function in this app
and the saved PC to belong to readable executable module segments. It retains
the independent VirtualQuery failure; module metadata does not validate dynamic
executable allocations or JIT support. It performs no privilege changes or
saved-context writes. Thirty-six desktop injected cases passed. Build/run with
`build-module-context-probe.py`, `test-module-context-reference.py`, then the
PS4 build and emulator scripts' `-JvmModuleProbe` switch. Hardware results for
this independent validation remain pending.

```powershell
python native/openjdk/build-context-probe.py
python native/openjdk/test-context-reference.py
./scripts/build-ps4.ps1 -JvmContextProbe
./scripts/test-ps4-emulator.ps1 -JvmContextProbe
```

`python native/libjava/build.py` verifies each input against its pinned Git blob,
generates JNI headers from the corresponding Java declarations, and compiles
shared/Unix/BSD native sources. The earlier research archive compiled 57/58
units and retained four unresolved BSD process methods. The current build
compiles **58/58 selected units**, including one explicit Orbis process
replacement and recorded Unix overlays, plus the original filesystem adapter.
It defines **215 JNI exports** and strictly links with **zero undefined
symbols**. This remains a component ELF, not an installed or usable libjava PRX.

The recorded `io_util_md.c` overlay routes descriptor metadata through the
hardware-observed 120-byte native stat layout rather than the incompatible
SDK `struct stat`. The original adapter validates canaries, types and sizes
and translates native error codes to POSIX errno. Pending-byte queries use
the [FreeBSD FIONREAD encoding](https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/sys/filio.h),
with guarded output and rejection of successful unwritten stubs. Fifty-five
desktop cases now pass, including large-file lengths, exact upstream availability
logic, EINTR retries, guarded path metadata and the actual generated
`java.io.File` method bodies. These are injected tests, not JNI execution.

Diagnostics **1.14** links only the actual descriptor helper functions needed
by seven file-operation checks; unused JNI functions are removed by section
garbage collection, with no fake JNI implementations. It writes only a uniquely
named exclusive probe file under `/data/ps4java`, verifies read-back and length,
then closes and removes it. Pending-byte ioctl results are reported separately.
Its emulator run passes all seven file cases; ioctl on a regular file returns
ENOTTY there, retained explicitly. Subsequent hardware runs, including 1.17,
pass all seven descriptor cases and retain ENOTTY independently.

The 1.13 hardware run (`1791331580176-90-1438864`) enumerated 13 modules
with zero list/info return codes and intact canaries, but no executable segment
membership was established. The probe's early structural checks and sparse
output cannot determine which field caused rejection. 1.14 therefore also
records every bounded module output and queries memory protection for the
saved PC and a known function independently. Eighteen injected audit boundary
tests passed. This audit changes no protections and is not a JVM/fault test.

This is not a usable libjava PRX. NIO metadata, timezone, disk-space, locale,
module loading and complete process routines still require Orbis semantics and ABI
integration; the incorrect SDK stat declaration remains relevant outside the
overlaid file helpers. Desktop-generated classes
are header-generation artifacts, not an Orbis runtime image. Inputs, commands,
errors and hashes are in `artifacts/libjava-native-build.json`; original source
notices are in `build/libjava-ps4/source-notices.txt`. No class-library JNI has
executed in a console JVM.

```powershell
python native/libjava/build.py --output build/libjava-process-ps4
python native/libjava/test-process-reference.py
python native/libjava/test-io-reference.py
python native/libjava/build-probe.py
python native/openjdk/test-address-audit-reference.py
./scripts/build-ps4.ps1 -LibjavaIoProbe
./scripts/test-ps4-emulator.ps1 -LibjavaIoProbe
```

The process replacement uses native `getpid/getppid` for this process only.
It does not guess the missing `kinfo_proc` layout. Process enumeration and
foreign-process inspection throw `UnsupportedOperationException`; they do not
return invented empty lists or mark unknown PIDs dead. CPU/start time, command,
arguments and user metadata remain unavailable. Recorded Unix overlays reject
nonpositive/truncated Java PIDs before native inspection or signaling and stop
destroy requests after a failed inspection. Unknown timing fields stay absent.
The original pinned BSD source is preserved and identified in the build report.

Twenty-four PC cases execute the complete production adapter and exact generated
Info/isAlive/parent/destroy bodies with injected OS calls and a fixture JNI table.
They verify unavailable metadata, explicit exceptions, PID truncation rejection,
and absence of signaling after unsupported inspection. These are not JVM tests,
console process checks, or process creation support. The existing 55 file-I/O
boundary checks also pass with the updated class-library build. The new outputs
are under `build/libjava-process-ps4`; earlier package inputs remain preserved
under `build/libjava-ps4`. Build and test receipts are
`artifacts/libjava-native-build.json` and `artifacts/libjava-process-reference.json`.

## Production module lookup and file metadata: console 1.16–1.17

The production module adapter initializes the 352-byte module-info input size
and validates the returned segments and canaries. It does not require the
kernel to echo the input size, consistent with the native callers in the
primary references. The separate earlier strict diagnostic remains recorded:
its validation reason is `info_size`, expected 352, returned 0, code 92.
That old rejection is not used as the production module lookup result.
The production adapter has 41 injected boundary checks. Hardware 1.16 and
1.17 each pass three lookups: application code, application data and saved PC.

Diagnostics 1.17 also links an original file-metadata probe to the same
production adapter used by the `UnixFileSystem_md.c` overlay. All **six
native hardware cases passed** in run `1791375875853-87-1654300`:

- Path and descriptor metadata agree for a 31-byte regular file.
- Native timestamp changes read back exactly, including 765432000 ns access
  and 123456000 ns modification fractions.
- Modification-time comparisons give -1 and 1 in opposite directions.
- Directory metadata has the directory type.
- A missing path returns ENOENT with cleared output.
- Equal or unavailable modification times preserve the HotSpot comparison contract.

Only exclusive, uniquely named diagnostic files under `/data/ps4java` are
created; cleanup returned 0. USB export and clean Circle exit were both visibly
verified through the live Edge capture-card feed using bounded Chiaki input.
The controller released all buttons and disconnected. No saved screenshots or
additional physical-controller action were needed for this cycle. The home
tile cached its 1.16 badge; the running dashboard and retrieved logs both
identify 1.17.

The package SHA-256 is
`5ed5bb5d82796cee52cf84d31a50a8b7be03df889f4845e20eff436632de6264`.
The receipt in `artifacts/libjava-file-metadata-console.json` binds the
adapter, probe inputs, package, capability-file hash and run ID. Matching raw
files are preserved under `artifacts/console-ftp-20261007-142925-510472`.
`artifacts/capability-report.json` verifies those bindings before reporting
current adapter hardware coverage.

shadPS4 0.19.0 currently resolves `sceKernelUtimes` to a success-returning
stub. The production probe rejects that result when the timestamp readback
does not change. Emulator regression checks preserve this expected failure;
they do not claim the remaining metadata cases executed. Actual hardware
passed the complete six-case probe.

```powershell
python native/libjava/build.py
python native/libjava/test-io-reference.py
python native/libjava/build-probe.py
./scripts/build-ps4.ps1 -FileMetadataProbe
./scripts/test-ps4-emulator.ps1 -FileMetadataProbe
python scripts/test-capability-bindings.py
python scripts/write-capability-report.py
```

The selected HotSpot component ELF links with zero undefined symbols after
including the production file adapter. That is not a usable Orbis JVM.
`os::init_2` still rejects missing BSD physical/available-memory queries,
then remains gated on full signal ABI and runtime-image integration. Native
direct/flexible pool measurements are not reported as physical RAM or heap
allowance. The class-library archive still compiles 57/58 upstream units;
the BSD process backend requires unavailable headers and leaves four process
methods unresolved. No substitute success stubs were added. Java bytecode,
JNI callbacks, garbage collection, Minecraft and Fabric have not executed on
the console; native Play remains locked.

## Diagnostics 1.18: real JNI invocation on hardware

The real `JNI_CreateJavaVM` entry point ran on the base PS4, returned `JNI_ERR`
(-1), and left both VM and environment pointers null. Diagnostics continued to
its 1.18 dashboard, exported logs to `/usb0/ps4java`, and returned normally to
the home screen through Circle. This is a blocked startup result, **not a Java
VM creation, JNI callback, or bytecode execution result**.

Hardware recorded startup phase 2, memory code ENOENT (2), and runtime-image
code ENOENT (2). The configured runtime path deliberately has no image. The
embedding adapter records the unavailable boot path and returns through the
closed initialization gate rather than terminating the diagnostic process.
It does not supply the desktop module fixture as a runtime image. Memory
query failures, missing images and unverified signals remain startup blockers.

The package is 35,061,760 bytes with SHA-256
`728fbf9a4c1ae8b6d14e08baa32bd41a6cbec552d29f25ab42ca628ddaeeb02f`.
Run `1791380709234-91-1867107` is preserved under
`artifacts/console-ftp-20261007-154643-004377`; receipts are
`artifacts/console-launch-1.18.json` and
`artifacts/openjdk-jni-bootstrap-console.json`. All six metadata cases,
seven descriptor cases and three production module lookups also passed.
No in-process JVM retry was attempted; a failed HotSpot startup is not safely
retryable in the same process. The controller released and disconnected.

A second launch, run `1791381443401-95-1448492`, is retained under
`artifacts/console-ftp-20261007-155930-987611` and in
`artifacts/console-launch-1.18-retest.json`. It verifies Cross heap/thread/clock/
loopback retest, Square export and visible Circle home return after the blocked
JNI call. Its log contains exactly one JVM invocation; Cross does not retry it.
The helper acknowledged release and disconnect and exited with code 0. The
original installation receipt remains separate. All 28 hardware evidence
binding checks pass with both runs retained.

This build corrects the SDK's Linux signal constants specifically for HotSpot
while retaining its native mask/action storage. Twenty-three target-compiler
checks verify the constants and layouts against the actual SDK. A production
readonly context decoder replaces Zero's unavailable `ucontext_get_pc`, with
24 PC boundary checks for truncated, malformed, overlapping and guarded output.
The 64-byte prefix, 1152-byte context and selectors follow the existing native
self-signal observations and the
[FreeBSD mcontext layout](https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/amd64/include/ucontext.h).
Signal constants use the
[FreeBSD declarations](https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/sys/signal.h).
These checks do not establish full floating-point state, alternate-stack ABI,
fault recovery, or saved-PC mutation. The new production context decoder has
not yet executed through an active JVM signal handler on hardware.

The selected HotSpot build now records 500 units, with 498 compiled. Two
upstream BSD OS files remain header-blocked; the separately compiled production
Orbis adapters supply the needed selected APIs. The strict component ELF still
links with zero undefined symbols. A usable JVM, PRX and full Orbis runtime
image remain unavailable. The 1.18 package includes the OpenJDK license,
assembly exception and additional license information.

```powershell
python native/openjdk/test-signal-abi.py
python native/openjdk/test-signal-context-reference.py
python native/openjdk/compile-native.py --scope zero-core --jobs 4 --skip-math
python native/openjdk/build-port-primitives.py
python native/openjdk/link-components.py
python scripts/test-openjdk-emulator.py --bootstrap
./scripts/build-ps4.ps1 -JvmBootstrapProbe
./scripts/test-ps4-emulator.ps1 -JvmBootstrapProbe -MountLayout sandbox
python scripts/test-capability-bindings.py
python scripts/write-capability-report.py
```

The independent emulator bootstrap uses a labelled desktop image fixture only.
The combined 1.18 emulator regression has no runtime image and verifies the
expected JNI error, memory code ERANGE (34), export and natural exit. Its
timestamp and module-data stub limitations remain explicitly rejected.

## Diagnostics 1.19: embedded primitive results

Hardware run `1791395509973-107-1482864` passed the actual 32 MiB BSD mapping
contract, seven signal queries with controlled delivery/restoration, the owned
paired jump routines and four static JNI symbol lookups. The reviewed cycle
also verified Cross retest, USB export and normal Circle exit. The package SHA
is `c10d9d4dfb00e87080a174f0223f30559881df814c75f9bf561a7c5ae0bc4d3a`.
The immutable receipts are `artifacts/console-launch-1.19.json` and
`artifacts/openjdk-embedded-preflight-console.json`. Numeric physical-memory
queries still return unsupported results; this test did not create a VM or
execute JNI functions or Java bytecode.

## Diagnostics 1.20: source-built Zero bootstrap candidate

The separate candidate used explicit 8/32 MiB heap settings and a 128 MiB RAM
policy, SerialGC, the verified BSD anonymous-mapping flag and the owned signal
and jump adapters. It checked the complete packaged image, JAR and raw probe
class with SHA-256 before invoking the real `JNI_CreateJavaVM`. Java's static
native-library discovery uses an immutable table containing the actual libjava
functions and pinned libjimage JNI implementation. The original 1.18 and 1.19
archives and evidence remain preserved.

Physical console run `1791429179820-67-1550805` reached durable runtime gate 10
and then crashed before `JNI_CreateJavaVM` returned. Its mapping, signal, jump,
POSIX-signal, minimum-stack and complete image map/unmap results were all zero.
The package SHA-256 was
`2263800e98187ec84e38cfc126c6ad4fa765602e9abfffbc0b5e0b6afdacb92f`;
the retrieved logs are retained in
`artifacts/console-ftp-20261008-051348-527860/`. No `hs_err` file was retrieved.
The historical report's `createReturnCode: 78` was the internal pending
`ENOSYS` value, not an observed JNI return. It recorded no VM or JNI environment
and no Java execution. Gate 10 narrows the crash to later startup but does not
identify the failing function.

After successful VM creation, the probe is intended to use `JNI_DefineClass`
on the checked bytes, then test arithmetic/core classes, `RegisterNatives`
with a Java-to-native array callback, a bounded Java thread/allocation check,
a file round trip and `DestroyJavaVM`. None of those Java stages was reached
in this run. The GC stage requests collection without claiming that a
collection occurred. Native Play remains locked; the full Minecraft module
set, additional JNI libraries, GLFW/audio and world loading also need
implementation and verification.

The image's system-modules plugin generates the actual module metadata from
the source-built `java.base.jmod`. The audit retains 6,422 source class byte
comparisons, preserves the module descriptor and checks the two generated
metadata classes separately. Two independent jlink runs produce identical
image hashes. This enables the upstream module fast path during bootstrap;
the NIO/network libraries required by later channel operations remain pending.
The original unoptimized image is retained in its separate receipt.

## Diagnostics 1.21: startup tracing

This candidate added 149 trace markers around the actual pinned startup
calls: safepoint initialization, VM globals, initial JavaThread attachment,
stack guards, global initialization and later VM startup. Generated overlays
retain the original call order, branches and returns. Markers identify code
locations; they are not progress percentages, and conditional paths need not
visit every marker. The native log durably records `Zero VM phase <id>` so a
crash can leave evidence beyond runtime gate 10.

Runtime report schema 3 keeps `runtimeStage` for the preflight gates and adds
`vmPhase` for startup. It also records `vmPageBytes`,
`pollingAllocationBytes`, `pollingReservedAddress`, `pollingBadProtectCode`
and `pollingGoodProtectCode` around the actual polling-page reservation,
commit and protection calls. An unexecuted protection check retains internal
`ENOSYS`; a recorded successful check has code zero.

The bootstrap JSON adds `createReturned`, `destroyAttempted` and
`destroyReturned`. `createReturnCode` and `destroyCode` are `null` until the
corresponding JNI call actually returns. VM success additionally requires a
successful create return and both VM/environment pointers; Java execution is
reported separately. A durable gate or startup marker alone is not success.

Hardware run `1791431006807-85-1687875` reached phase 406,
`classLoader_init1_begin`, with no phase 407 return marker. Event-log
initialization phases 200–215 and the safepoint polling-page protection checks
passed. The receipts are `artifacts/console-launch-1.21-crash.json` and
`artifacts/openjdk-zero-bootstrap-console-1.21.json`; raw logs remain under
`artifacts/console-ftp-20261008-054352-645166/`. They record no JNI return,
VM/environment pointers or Java execution. The last marker narrows the
failure to ClassLoader initialization but does not establish a faulting PC or
the crash cause.

## Diagnostics 1.22: ClassLoader binding and saved runs

The PC harness reproduces the original fatal lookup of `JDK_Canonicalize`:
the immutable JNI registry cannot resolve that separate C export. The current
candidate binds `CanonicalizeEntry = &JDK_Canonicalize` using the pinned
`jdk_util.h` declaration and actual libjava object, retaining all 218 JNI
bindings and the existing VM exit guard. This addresses the reproduced lookup
path. The 1.22 hardware trace confirms ClassLoader returned; neither hardware
crash has a proven faulting PC or root cause.

The pinned canonicalizer body now uses an adapter that finds the existing
`libSceLibcInternal` module and resolves its `realpath` export. Module
enumeration, module info, symbol output, executable ranges, actual memory
protections and bounded path output are checked with canaries. OpenOrbis's
static `realpath` depends on an unavailable `readlink` stub, so the adapter
requires the native runtime export. Native errno remains unavailable (ENOSYS,
78), and no guessed `_Errno` or `_Geterrno` accessor is called. A native null
result reports that unsupported dependency instead of guessing its cause.

Runtime report schema 4 records the canonicalizer binding/backend results and
180 startup markers. `createReturnCode` and `destroyCode` remain `null` until
the respective JNI calls return. The delivered build binds PC receipts for
82 resolver cases, 11 ClassLoader cases and 17 saved-run cases. Its preserved
input index retains those receipts and the 1.22 source/object hashes separately
from later current-source changes. The fixtures do not execute native kernel
calls or the console libc backend.

The validated 1.22 package is 57,540,608 bytes with SHA-256
`c426bf291aef7b04e929911f7dc1bd7745f615732eaedc6473a8a74f9de54f24`.
FTP upload and read-back verified that hash. All 69 emulator checks passed,
with its incompatible signal context rejected at gate 5 before ClassLoader.
The delivery is retained in `artifacts/diagnostic-1.22-delivery.json`.

Hardware run `1791450115512-72-1835745` recorded the typed binding and returned
from ClassLoader at phase 407. Startup then completed phases 408–415 and entered
`universe_init_begin` (460), with no phase 461. Its native canonicalizer resolve
and adapter codes were ENOENT (2), module ID -1, backend address zero and native
calls zero. Native errno remained unavailable (ENOSYS, 78); this is a failed
native dependency lookup, not a native path-resolution success.

The immutable receipts are `artifacts/console-launch-1.22-crash.json` and
`artifacts/openjdk-zero-bootstrap-console-1.22.json`. They bind the delivered
package to its 703 copied input files and preservation index SHA-256
`d9b93db65d8db8a537f76380f67f79c66d55d790ac9a2f36d7098c4858820fcb`.
The latest retrieval in `artifacts/console-ftp-20261008-110220-322509/` and exact
saved-run retrieval in `artifacts/console-ftp-20261008-110304-802804/` match both
log and capability bytes. No `hs_err` file was retrieved. JNI create/destroy
return codes are null, VM/environment pointers are absent and no Java stage
ran. Phase 460 identifies the last entered function; it does not establish
which Universe or heap-initialization operation caused the crash.

Before JNI startup, diagnostics opens a unique
`/data/ps4java/runs/<version>-<run-id>/` folder and saves its log and atomic
capability snapshots there. A later launch can update the shared latest files
without replacing that saved run. History failures are reported explicitly
while latest-file reporting continues. The read-only reader accepts `--run`
with the exact saved folder name and verifies its version/run identity.

## Diagnostics 1.23: Universe and heap startup tracing

This candidate extends the trace to 279 markers across five pinned startup
sources, including `universe.cpp` and `genCollectedHeap.cpp`. It preserves the
original calls, branches and return expressions. Scope-exit marker 775 records
the return from the actual `_collectedHeap->initialize()` call in
`Universe::initialize_heap()`; the marker adds observation without changing
the heap algorithm. The console receipts bind the source overlays and
recorder checks copied into this build's preserved input index.

The validated 1.23 package is 57,540,608 bytes with SHA-256
`311fa740c68d38a96f9d42b42d3cf91c51b69161aad9bcb6e7f8ce7e75bf4eea`.
FTP upload and read-back verified that hash. All 69 emulator checks passed,
with the expected signal-context rejection at gate 5 before VM startup. The
pre-launch delivery receipt remains `artifacts/diagnostic-1.23-delivery.json`;
hardware execution is recorded separately in the console receipts.

Hardware run `1791451267132-77-1575581` returned from ClassLoader at phase 407.
The pinned-source sequence reached `GenCollectedHeap::initialize()`'s
`return JNI_OK` marker 838, then heap return markers 775 and 717. Subsequent
TLAB entry 718 is beyond the heap-status rejection branch, establishing a
successful heap-initialization return in this startup. TLAB calls recorded
780–783 and the outer return 719. The final marker is
`universe_metaspace_initialize_begin` (720), before
`Metaspace::global_initialize()`, with no return marker 721. This narrows the
observed crash boundary to Metaspace initialization; it does not establish a
faulting PC or root cause. Heap/TLAB startup returns do not prove a GC
collection, a working VM or Java execution.

Native canonicalizer resolve and adapter codes remained ENOENT (2), module
ID -1, backend address zero and native calls zero. Native errno remained
unavailable (ENOSYS, 78), with no native path-resolution success. JNI
create/destroy return codes are null, VM/environment pointers are absent and
no Java stage ran. No `hs_err` file was retrieved. The user reported a crash;
no console error code was supplied.

The immutable receipts are `artifacts/console-launch-1.23-crash.json` and
`artifacts/openjdk-zero-bootstrap-console-1.23.json`. They bind the package to
707 copied input files and preservation index SHA-256
`cace32fad17f2af98a0490311bee0c7aa7484db3df300d355e98917977f6e125`.
Latest logs in `artifacts/console-ftp-20261008-112133-329560/` and exact saved-run
logs in `artifacts/console-ftp-20261008-112256-754761/` match both log and
capability bytes. The earlier 1.19–1.22 packages, source snapshots and receipts
remain historical evidence with their original hashes.

## Diagnostics 1.24: Metaspace policy and tracing candidate

This candidate sets explicit
`-XX:CompressedClassSpaceSize=16m` and `-XX:MaxMetaspaceSize=64m` alongside the
existing `-Xms8m`, `-Xmx32m`, `-XX:MaxRAM=128m` and SerialGC options. Additional
markers cover Metaspace initialization, contexts and chunk management; policy
checks verify the parsed flag values and that the required settings came from
the command line. The memory values are probe policy, not measurements of the
console's available RAM. This configuration/tracing change is not a known
crash fix. The strict-linked runtime and package built successfully. PC checks
passed 44 runtime-policy cases, 15 image-mapping boundaries, six recorder cases
and preservation of 365 markers across eight pinned source units. All 69
emulator checks passed; the emulator stops at gate 5 before Metaspace startup.
The package is 57,540,608 bytes with SHA-256
`bf89f61552e5a3b2e463aa0346b65e316dcb58d01ac65633c9f855760959341c`.
FTP delivery and read-back size/hash verification succeeded at
`/data/pkg/PS4-Java-Diagnostics-1.24.pkg`. The console run
`1.24-1791483478840-68-1473320` returned from Metaspace initialization and
`init_globals`, then failed on the VM thread. The captured fatal report names
`semaphore_posix.cpp:45`: `sem_init` returned `ENOSPC`. The final log marker is
138; the immediately preceding capability snapshot records 137. Neither
`JNI_CreateJavaVM` return nor Java probe execution is recorded. The latest and
retained-run log/capability hashes match. The fatal report was retrieved from
the shared ErrorFile path; it is not present in the retained-run directory.
This establishes progress beyond the earlier Metaspace boundary without
isolating which 1.24 change enabled it.

## Diagnostics 1.25: native kernel semaphore adapter

The 1.24 fatal report identifies the unnamed POSIX semaphore boundary. This
candidate redirects only six calls in the generated, pinned
`semaphore_posix.cpp` to a private adapter using typed PS4 kernel semaphore
APIs. The remaining upstream control flow, including its `EINTR` retries,
is preserved. The adapter guards native outputs, translates native errors to
compiler-header errno values, and implements absolute realtime deadlines with
bounded relative waits. It leaves the global SDK `sem_*` imports unchanged.

Fourteen injected PC groups, a real SDK target compile and the strict-linked
production integration checks passed. Thirteen injected preflight cases check
failure handling and cleanup. Before JNI startup, the application exercises
eight native semaphore cases and records each result in its retained log;
failure stops JNI startup. Native handles, scheduling and Java execution still
require console evidence. The package built and passed structural validation;
all 71 emulator checks passed. FTP upload/read-back verification succeeded at
`/data/pkg/PS4-Java-Diagnostics-1.25.pkg`. Its SHA-256 is
`fdbdae2265fcea0d58a83c824f3382cdf57ed5bc916209363bfa0cd16b3b613e`,
57,606,144 bytes. Its 736 build inputs are frozen in the separate preservation
index; 256 receipt and input-binding checks passed before the next console
run. That run, `1.25-1791485288191-73-1827376`, passed all eight native
semaphore preflight cases and reached phase 140, Java class initialization.
The fresh fatal report names `javaClasses.cpp:427`,
`JNU_NewStringPlatform missing`, on the main Java thread. Bootstrap-internal
SystemProps and System initialization frames are present; the user Java
arithmetic/JNI/thread/file probes have not run and JNI creation did not return.

## Diagnostics 1.26: static libjava platform-string helper lookup

This candidate exposes exactly the two typed platform-string helpers requested
by pinned HotSpot: `JNU_NewStringPlatform` and `GetStringPlatformChars`. Lookup
still requires a published, valid immutable library handle. It uses the real
upstream libjava implementations and preserves the 218-entry JNI table; no
encoding shortcut or arbitrary helper registration is introduced. The
strict-linked runtime built; helper tests passed 256 lookup-boundary checks,
reproduced both missing exports from the frozen 1.25 registry and verified
the actual target relocations and full pinned `jni_util.c` archive object.
The existing registry, process-handle, ClassLoader and semaphore tests passed.
Package validation and all 71 emulator checks passed. The package is
57,606,144 bytes with SHA-256
`56fe7e53f105cef32180e2f1ade5d6203d77319a217533fd725fd22cefcba25a`.
FTP upload/read-back verification succeeded at
`/data/pkg/PS4-Java-Diagnostics-1.26.pkg`.

Hardware run `1791486454534-78-1464415` passed the bootstrap. Its exact retained
log and capability snapshot in
`artifacts/console-ftp-20261008-211358-961240/` match the latest retrieved bytes.
`JNI_CreateJavaVM` returned zero with VM/environment pointers; arithmetic
returned `229509137`, the single JNI callback returned `81985529216487020`,
the Java thread/allocation check verified `524288` bytes and Java file I/O
verified eight bytes. `DestroyJavaVM` returned zero; the user independently
confirmed normal return to the PS4 home screen. `gcCollectionProven` is false:
the existing allocation stage requested `System.gc()` but observed no
collection evidence. Full Java compatibility and Minecraft remain unverified.
All 750 build inputs are preserved under
`D:/PS4-Java-Builds/diagnostics-1.26/preserved-inputs/`. The shared fatal file
has the same hash as 1.25's `JNU_NewStringPlatform missing` report and is stale;
the selected 1.26 history directory contains no fatal report.

The immutable success receipts are
`artifacts/console-launch-1.26-success.json` and
`artifacts/openjdk-zero-bootstrap-console-1.26.json`. Their strict recorder
passed 58 tests, including wrong-result, missing-return, trace-order, hash,
canary, identity and stale-fatal rejection. All earlier crash receipts remain
byte-identical.

## Diagnostics 1.27: observed GC and Java synchronization/JNI stress

The next probe preserves all four successful baseline results and adds
`runGcProof()I` and `runSynchronizationStress()J`. GC passes only after the
same weak reference is dequeued, its referent is cleared and a strongly held
sentinel retains its identity and contents. The target is allocated in a
separate helper; the test never calls `Reference.clear()` or `enqueue()`.
These queue observations follow Java's documented collector behavior
([WeakReference](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/lang/ref/WeakReference.html)).
Twelve attempts, bounded allocation pressure and a six-second deadline prevent
a missing observation from being reported as success.

Four daemon Java workers perform 64 monitor-coordinated rounds each. Their
separately registered JNI method validates each worker, round and four-byte
payload. Success requires checksum `1108823318528`, exactly 256 callbacks,
worker mask 15 and zero callback errors. Native counters are atomic; each
callback uses its own `JNIEnv`. The work deadline is eight seconds, followed
by bounded stop/interrupt/join cleanup. GC and stress have separate attempted,
returned, code and observation fields; either failure still attempts VM
shutdown. Native Play remains locked.

The exact source-built probe bytecode and production callback/post-create
stage bodies passed ten actual desktop JNI cases. Nine failures cover GC
non-observation/wrong results, wrong JNI registration, partial callback
coverage, file failure, worker timeout and the native-stall cancellation
regression. All workers were joined before VM destruction in those cases;
the desktop VM returned zero from `DestroyJavaVM`. These are desktop results,
with `consoleTested`, `orbisRuntimeCompatible` and `targetJniExecuted` false in
`artifacts/openjdk-zero-java-stress-reference.json`. The original four Java
method results and descriptors remain unchanged.

Diagnostics 1.27 built with package validation and 72 passing emulator checks,
including refusal to claim GC/stress after the emulator's signal gate rejects
VM startup. Its 57,606,144-byte package was uploaded and read back over FTP
with SHA-256
`8b2ae8fa1337ca634f5ce22101b5ec15b43921842f235ef828b1df7da628ad8d`.
`artifacts/diagnostic-1.27-delivery.json` binds that transfer to the package,
build evidence and emulator report.

Hardware run `1791488558385-82-1480282` passed both additions. GC attempted and
returned with code zero/result 7; all three observations and
`gcCollectionProven` are true. Stress attempted and returned with code zero,
checksum `1108823318528`, 256 callbacks, worker mask 15, no callback errors and
`stressSynchronizationProven` true. The four baseline results still match
1.26, and `DestroyJavaVM` returned zero. The user confirmed the dashboard and
normal Circle exit. Latest and exact retained evidence under
`artifacts/console-ftp-20261008-214439-642495/` match; 754 build inputs are
preserved with index SHA-256
`39c702b95f08358e04d2ac984a87da028f53767bf8410c99bd042e484bdec786`.
The shared fatal remains the stale 1.25 report and is excluded. These checks
show requested, observed collector activity and monitor-coordinated worker
callbacks; they do not establish simultaneous native callbacks, larger heaps,
full Java/LWJGL compatibility or Minecraft gameplay.

Current build commands use separate 1.28 directories and retain every
previous package and frozen input. The current runtime adds pinned libzip;
source and bytecode hashes must pass before packaging:

```powershell
python native/openjdk/build-system-module-image.py
python native/libzip/build.py
python native/libzip/test-jni.py
python native/libzip/audit-integration.py
python native/openjdk/build-zero-runtime.py --runtime-image-report artifacts/openjdk-runtime-system-modules.json
python native/openjdk/test-zero-runtime.py
python native/openjdk/test-zero-builtin.py
python native/openjdk/test-zero-probe-files.py
python native/openjdk/test-zero-probe-report.py
python native/openjdk/test-zero-startup-trace.py
python native/openjdk/test-zero-class-loader.py
python native/openjdk/test-zero-realpath.py
python native/openjdk/test-orbis-semaphore.py --runtime-report artifacts/openjdk-zero-runtime-build.json
python native/openjdk/test-zero-helper-exports.py --runtime-report artifacts/openjdk-zero-runtime-build.json
python native/openjdk/image-build-probe.py
python native/openjdk/test-zero-java-stress.py
python native/openjdk/test-zero-semaphore-preflight.py
python scripts/test-ps4-run-history.py
./scripts/build-ps4.ps1 -JvmZeroBootstrap -OutputDirectory D:/PS4-Java-Builds/diagnostics-1.28
./scripts/test-ps4-emulator.ps1 -JvmZeroBootstrap -BuildDirectory D:/PS4-Java-Builds/diagnostics-1.28 -RunDirectory D:/PS4-Java-Builds/emulator-1.28 -MountLayout sandbox -Seconds 20
```

The pinned emulator rejects its incompatible signal context at runtime gate 5;
the smoke test expects that rejection and checks package loading, complete
input hashes, durable failure reporting, export and clean process exit. It
stops before post-gate VM startup, with `vmPhase` still zero, so a passing
smoke test cannot establish that the physical console's crash is fixed.
Console installation, launch, retest and exit are performed manually; no
Chiaki or remote UI control is used. After package validation and emulator
checks, FTP uploads verified project packages, reads them back for hash checks
and retrieves diagnostic logs:

```powershell
python scripts/stage-ps4-diagnostic.py --host 192.168.1.15 --zero-bootstrap --build-directory D:/PS4-Java-Builds/diagnostics-1.27 --emulator-report D:/PS4-Java-Builds/emulator-1.27/run-report.json
python scripts/read-ps4-diagnostics.py --host 192.168.1.15 --jvm-errors
# Retrieve the retained successful 1.26 hardware run by its exact folder name.
python scripts/read-ps4-diagnostics.py --host 192.168.1.15 --run 1.26-1791486454534-78-1464415 --jvm-errors
```

## Primary references

- [Pinned BSD source](https://github.com/battleblow/jdk17u/tree/4393b4c31a406bdf46aea1c092c1828846a5b962)
- [Upstream build requirements](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/doc/building.md)
- [BSD build defines](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/make/autoconf/flags-cflags.m4)
- [BSD Zero stack and signal glue](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/src/hotspot/os_cpu/bsd_zero/os_bsd_zero.cpp)
- [FreeBSD 9 signal declarations for comparison](https://github.com/freebsd/freebsd-src/blob/release/9.0.0/sys/sys/signal.h)
- [Native pthread handle types and constants, shadPS4 0.19.0](https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/core/libraries/kernel/threads/pthread.h)
- [Native memory APIs and separate pools, shadPS4 0.19.0](https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/core/libraries/kernel/memory.cpp)
- [Native module-list capacity usage, Remote Package Installer](https://github.com/flatz/ps4_remote_pkg_installer/blob/master/module.c)

OpenJDK's included GPLv2 license, Classpath exceptions where designated, and
assembly exception apply to its sources. Keep the pinned source and original
copyright notices available with distributions of the corresponding work.


## Diagnostics 1.28: pinned libzip and Java compression

The target libzip archive compiles five unchanged C units from pinned OpenJDK
17 and uses the separately hash-bound zlib 1.3.2. Generated JNI headers come
from the pinned Java sources against the source-built java.base API. Its real
27 JNI exports and static `JNI_OnLoad_zip` hook expand the current immutable
table from 218 to 246 bindings. The earlier jimage-only inflate shim is omitted
from a private six-object derivative archive; the actual pinned libzip
`ZIP_InflateFully` supplies that export. Original archives remain preserved.

The separate desktop JNI fixture executes all 27 native wrapper bodies,
checks array/direct-buffer combinations, wrapped/raw compression, dictionaries,
reset, malformed and truncated streams, and rejects a wrong JNI signature.
All 27 initialized streams are ended and `DestroyJavaVM` returns zero. Seven
native ZIP fixture cases also pass. These are desktop results, not console
claims. See `artifacts/libzip-native-build.json`,
`artifacts/libzip-native-reference.json` and
`artifacts/libzip-native-integration.json`.

The console probe invokes `runZipRoundTrip()I` after the successful baseline,
GC and four-worker checks. It expects exact mask 127 after array/byte checksum
checks, zlib-wrapper and raw-DEFLATE roundtrips, a preset dictionary, repeat
reset, and malformed-data rejection. Each stream has at most 16 iterations;
cleanup always attempts both stream ends. Its array payload is 4096 bytes.
Direct-buffer support is not asserted by this console probe. Stage attempt,
return, code and result are saved separately from `zipCompressionProven`.
Twelve desktop post-create fixtures (eleven rejection paths) pass against the
exact delivered probe bytecode/native control flow; 34 formatter cases reject
pending, partial, exceptional or stale ZIP proof.

A separate desktop-only compressed JAR fixture reads stored and deflated
entries, checks their CRCs and loads a dependency exclusively from that JAR
with the real system class loader. Thirteen cases pass, including twelve
rejections for malformed data, missing dependencies and incorrect class
origins. It is bound by `artifacts/openjdk-runtime-archive-reference.json`.
Java `ZipFile` still unconditionally needs NIO filesystem attributes on the
PS4; native HotSpot JAR loading and directory classpath paths also require
canonicalization and native ZIP export routing. The static ZIP hook can load
without canonicalizing a filesystem library path. The current console test
does not claim JAR classpath loading, NIO compatibility, full Java 17,
LWJGL integration or Minecraft. Native Play remains locked.

The immutable `artifacts/capability-report-1.27.json` preserves actual console
GC/worker results while the mutable current runtime/probe advances. Diagnostics
1.28 console run `1791538360072-67-1472584` passed Java/GC/four-worker/JNI
and all seven ZIP checks, returned exact ZIP result 127 and destroyed the VM
with code zero. The user confirmed dashboard and normal Circle exit.
Immutable receipts are `artifacts/console-launch-1.28-success.json` and
`artifacts/openjdk-zero-bootstrap-console-1.28.json`; the matching 876-file
input closure is preserved on D:. `artifacts/capability-report-1.28.json`
retains that verified state independently of later development.

1.29 preserves this JVM and bytecode, and adds four native-only file metadata
checks after VM destruction. Console run `1791558662664-72-1832430` passed
all four checks and retained the Java/GC/JNI/ZIP results. Its 937-file input
closure and independent exact-run FTP retrieval bind those results to package
SHA-256 `60be11d0c09e0caa4770b15c10bae90380b29480b8acabf55d7d8b32eea84409`.
See [the NIO adapter](nio-metadata.md). Installation, launch and exit remain
manual; FTP transfers packages and retrieves evidence.
