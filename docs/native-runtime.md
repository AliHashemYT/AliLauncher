# Native PS4 runtime and diagnostic package

The native program is a diagnostic application for a jailbroken base PS4 with firmware 11.00. It is an OpenOrbis executable and homebrew PKG built on Windows, with package hashes, debug signatures and extracted payloads checked. **Diagnostics 1.31 passes actual Java 17 Zero bootstrap, bounded GC and worker/JNI checks, Java compression, Java NIO file metadata, Java archive reads and system-classloader execution from a compressed JAR on hardware, with normal exit confirmed by the user.** Complete Java/LWJGL, GLFW/audio integration and native Minecraft remain unverified. See [the JVM evidence](openjdk-port.md), [NIO hardware results](nio-metadata.md) and [JAR hardware results](jar-classpath.md).

Diagnostics 1.33 also passes eight actual Java-to-LWJGL 3.3.1 core groups on hardware (result 255), including memory, allocator function-pointer calls and JNI global references. Its hash-bound receipt records clean VM destruction and user-confirmed Circle exit. Java OpenGL/function-table setup, GLFW and audio remain separate milestones. See [Java LWJGL hardware results](lwjgl-java-core.md).

Diagnostics 1.34 subsequently passed all nine actual Java OpenGL/Mesa groups on
the PS4 (result 511), including the LWJGL JNI capability table, GLSL shaders,
textures, depth and framebuffer blit/readback. VM destruction returned zero and
Circle exited normally. See [Java graphics hardware results](java-opengl.md).
GLFW/input, audio and Minecraft world/session tests remain pending.

The earlier Diagnostics 1.09 passed all ten LWJGL core wrapper/ABI cases on hardware, together with actual OpenGL 3.3 context/shader/texture/depth/FBO/readback, eight synchronization cases, nine libffi cases, zlib/OpenJDK math and all eight foundation probes. USB image/report bytes matched the internal files. Matching historical evidence is in `artifacts/console-launch-1.09.json` and `artifacts/lwjgl-native-console.json`. Desktop and emulator results do not enable console Play.

The 1.06 evidence is `artifacts/console-launch-1.06.json`, backed by retrieved files under `artifacts/console-ftp-20261006-082653-560726/`. Version and run ID match between the startup log and capability report, and USB read-back matches the local report. Circle's exit request was logged; a clean return to the shell was not independently confirmed for that run. Earlier startup, export and exit failures remain recorded below and in `artifacts/`.

The historical **1.10** hardware run retained all those native
component passes and passed four new image-reader cases, including extraction
and comparison of all 1,493 compressed class bytes. Hardware system-memory
queries returned ENOENT with intact canaries. Logs and capabilities match run
`1791328002538-75-1403293`; no Java bytecode was executed.

Version 1.00 omitted the OpenOrbis `sce_module/libc.prx` and `sce_module/libSceFios2.prx` loader shims. The [upstream requirement](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/issues/62) and canonical samples include both, even with static libc. Version 1.01 restores them in Windows and WSL packaging and adds early USB startup logs. This is a concrete packaging correction; the subsequent user photos established that version 1.01 reaches both applications. They do not establish Minecraft compatibility. Preserved original package and photo/report are under `artifacts/failed-build-1.00/` and `artifacts/console-launch-1.00.*`.

## Build the diagnostic package

Diagnostics **1.10** adds JVM system-memory queries and the actual OpenJDK
module reader with native file metadata checks and ZIP decompression. It reads
an explicitly data-only desktop java.base fixture and compares class bytes;
it does not start Java. Build with `python native/jimage/build.py`,
`python native/jimage/build-console-probe.py`, then
`./scripts/build-ps4.ps1 -JvmFoundationProbe`. The new package is under
`build/ps4-jvm-foundation/` and is staged at
`/data/pkg/PS4-Java-Diagnostics-1.10.pkg`. Its package validation, extraction,
four image checks, retained component checks, USB export and shell closure
passed on PC/shadPS4. Memory-query output is explicitly unavailable in shadPS4
because that import is stubbed. All four reader checks subsequently passed on
the PS4, with matching version/run/hash evidence in
`artifacts/console-launch-1.10.json`. Both physical-memory query names returned
ENOENT on hardware; no RAM figure is assumed. No Play gate is enabled.

Diagnostics **1.11** adds native direct/flexible memory-pool queries and a
controlled SIGUSR1 self-delivery test. Build with
`python native/openjdk/build-os-probes.py`, then
`./scripts/build-ps4.ps1 -JvmOsProbe`. The distinct package is under
`build/ps4-jvm-os/`, staged with verified FTP read-back at
`/data/pkg/PS4-Java-Diagnostics-1.11.pkg`. Its full component smoke test, native
pool queries, USB export and shell exit pass in shadPS4. Its signal-action stub
is detected before sending any signal. On hardware, the pool queries passed
and the signal arrived once with successful restoration. The original context
check failed; this remains in `artifacts/console-launch-1.11.json`.
Triangle cycles through summary, two USB pages, graphics and JVM
details. Pool sizes are not physical RAM or a JVM heap allowance. See
[probe details and scope](openjdk-port.md#native-memory-pools-and-controlled-signal-probe).

Diagnostics **1.12** preserves 1.11 and tests the alternate context prefix with
native stack, selector and executable-mapping checks. Build with
`python native/openjdk/build-context-probe.py`,
`python native/openjdk/test-context-reference.py`, then
`./scripts/build-ps4.ps1 -JvmContextProbe`. The checked package is under
`build/ps4-jvm-context/` and staged at `/data/pkg/PS4-Java-Diagnostics-1.12.pkg`.
Its 22 PC boundary tests and full-component emulator smoke pass. The actual
1.12 run confirms prefix 64, selectors, native stack membership and context
length 1152; VirtualQuery returns EACCES 13, with intact canaries. Combined
context validation fails. The hash-bound receipt is
`artifacts/openjdk-context-probes-console.json`.

Diagnostics **1.13** adds independent saved-PC and known-control-function
membership checks against native executable module segments. It keeps the
VirtualQuery error visible. Run `build-module-context-probe.py`,
`test-module-context-reference.py`, then the build/emulator scripts with
`-JvmModuleProbe`. Output is `build/ps4-jvm-module-context/`. The 1.13 hardware
run enumerates 13 modules, but executable segment membership still fails.
No fault recovery or Java execution is claimed.
Java/Play remain unavailable.

Diagnostics **1.14** adds seven actual OpenJDK descriptor-helper file cases,
separate pending-byte ioctl results, and raw bounded module/range audit output.
It retains the original signal checks. Build the component and probe with
`native/libjava/build.py` and `native/libjava/build-probe.py`, then use
`-LibjavaIoProbe` on the PS4 build/emulator scripts. Output:
`build/ps4-libjava-io/`. The emulator passes all seven file cases and cleanly
exits; pending-byte ioctl returns ENOTTY separately. PC tests cover 23 I/O
boundaries and 18 audit boundaries. Actual console results are pending.

From PowerShell in the repository:

```powershell
./scripts/bootstrap-ps4.ps1
./scripts/build-ps4.ps1
./scripts/build-ps4.ps1 -Probe boot
```

The bootstrap downloads OpenOrbis **0.5.4**, verifies SHA256 against the official release asset, and extracts it into `.deps/openorbis-0.5.4`. It changes no machine-wide environment settings. Build requires LLVM `clang++` and `ld.lld` (the project's bundled llvm-mingw path is detected), Python 3 for the original package icon, and an installed .NET runtime for the pinned LibOrbisPkg CLI. The script temporarily requests major-version .NET roll-forward because that upstream CLI targets .NET Core 3.0; this session successfully used an installed newer runtime.

Optional arguments:

```powershell
./scripts/build-ps4.ps1 -Toolchain C:/openorbis -LLVMDirectory C:/llvm/bin
./scripts/build-ps4.ps1 -Backend WSL
./scripts/build-ps4.ps1 -NoPackage
```

The WSL path requires an existing Linux distribution with `clang++`, `ld.lld`, Python 3 and .NET. No WSL distribution was configured on this machine, so only the Windows cross-build was verified. Sources and command arguments support the repository's path containing spaces. Dependencies are pinned in `native/ps4/dependencies.lock.json`.

Outputs are in `build/ps4/`:

- `diagnostic.elf`: x86-64 intermediate ELF.
- `diagnostic.oelf`: Orbis ELF converted by `create-fself`.
- `package/eboot.bin`: native SELF executable.
- `IV0000-PSJV00001_00-PS4JAVAPROBE0000.pkg`: homebrew diagnostic package, title ID `PSJV00001`.
- `build-evidence.json`: package SHA256, validation result and console scope. New builds start with `consoleTested: false`; a recorded hardware run is referenced separately.

The package contains the project's own executable/icon/metadata and the OpenOrbis sample's `right.sprx`, `sce_module/libc.prx` and `sce_module/libSceFios2.prx` dependencies. Keep the bundled OpenOrbis/component licenses with dependency redistributions. Minecraft content, user accounts and proprietary Sony SDK components are not bundled.

## Run the diagnostic on the console

Install the generated PKG through the console's existing homebrew package installer, then open **PS4 Java Runtime Diagnostics**. The application does not install or invoke a jailbreak. It expects the user's existing homebrew environment.

**Diagnostics 1.06 is the verified foundation build; 1.07 is the next dependency test.** The optional **PS4 Java Boot Control** package is a separate minimal display test, with no heap/thread/socket/executable-memory probes. It displays **BOOT OK**, color bars and a moving activity marker before initializing Pad. Circle requests shell exit; if display/input fails, close it through the PS4 UI. `boot-probe.log` is written through libkernel directly to `/data/ps4java/` and the marked USB drive when accessible. Both packages explicitly load VideoOut, User Service and Pad before calling their APIs.

The dashboard opens PS4 VideoOut at 1280×720, double-buffers direct memory and displays each check's numeric error code. It polls DualShock state and shows live sticks/buttons. It performs a 32 MiB heap roundtrip, pthread join, monotonic/wall clocks, storage write/read, local loopback socket transfer, and a reserve→write→read/execute mapping permission check. The mapping check does not execute generated code, so passing it is not proof that a JIT works. Socket tests remain on loopback and open no LAN management port. Audio, TLS, DNS and Internet downloads are outside this first package's checks.

- **Cross:** repeat heap, thread, clock and loopback tests.
- **Square:** export `diagnostic.log` and `capabilities.json` to the detected USB0–USB7 `ps4java/` folder. Keep `PS4-Java-Readme.txt` at the USB root; the marker prevents writing into an unmounted placeholder or an unrelated drive. The dashboard shows per-mount native error codes if discovery fails.
- **Triangle:** cycle dashboard, sandbox `/usb0`–`/usb7` page, global `/mnt/usb0`–`/mnt/usb7` page. Each page shows native mount-stat and marker-open codes, libc marker errno, final write phase/code and sandbox state.
- **Circle:** flush results and request closure through `sceSystemServiceLoadExec("exit", nullptr)`. If it returns, an error is shown and the application remains available for PS-menu close. Neither diagnostic returns through the libc exit path.

The console writes results under `/data/ps4java/`. Version 1.02 writes `diagnostic-startup.log` to a writable USB0/USB1 automatically, with main-entry and startup stages, even if it cannot reach the dashboard/export action. A missing/disconnected controller displays a failed input check; firmware/HEN restrictions may produce negative Orbis errors or positive POSIX errors. Storage permissions and display/pad initialization must be established on real hardware. These reports are console diagnostic evidence, not proof of Minecraft compatibility.

## Java and JNI gates

`probes/java/RuntimeProbe.java` compiles with `javac --release 17`. It checks Java 17 language/records, four synchronized threads, heap allocation/GC, monotonic timing, filesystem roundtrip, bounded loopback sockets, native ZIP routines, exceptions and JNI direct buffers. With no JNI library it reports that specific gate as unavailable; it never reports a skipped test as passed.

`probes/java/native_probe.cpp` exports `Java_RuntimeProbe_nativeRoundTrip` and `Java_RuntimeProbe_nativeClock`. `probes/jvm/embed_probe.cpp` uses a genuine `JNI_CreateJavaVM`, loads the probe class, executes its main method and destroys the VM. A real target JNI header and libjvm are required; no VM API is mocked. `probes/CMakeLists.txt` can build these separately against a desktop JDK. The desktop tooling runs these against the pinned Java 17 dependency and saves host-only evidence in `artifacts/`.

```powershell
javac --release 17 -d build/probes/classes probes/java/RuntimeProbe.java
java -Xmx256m -cp build/probes/classes RuntimeProbe --jni C:/absolute/path/ps4jni_probe.dll
```

The Orbis host primitives in `native/ps4/runtime_host.{h,cpp}` are compiled into the diagnostic: page-size discovery; anonymous memory reserve/protect/release; monotonic/wall clocks; Orbis PRX load, symbol lookup and unload. The clock/mapping probes call these functions. Threads, filesystem and sockets use the OpenOrbis POSIX implementation. These are a port boundary, **not an OpenJDK implementation**.

`python ./scripts/build-jni-ps4.py` compiles four real OpenJDK ZIP JNI wrappers
(`Deflater`, `Inflater`, `CRC32`, `Adler32`) and the target JNI probe object.
Headers are generated from the pinned Java sources; target assertions check the
JNI ABI. The archive exports 28 JNI functions but still references VM/class-library
helpers. `artifacts/jni-native-build.json` records these components; there is no
linked `libzip` PRX or executed JNI/Java gate yet.

`native/jni/jvm_runner.c` and `jvm_prx.cpp` provide the invocation boundary:
create a real Java 17 VM, convert strict UTF-8 arguments to UTF-16, invoke main,
clear private exceptions and destroy the VM. Orbis requires a nonreturning exit
hook so Java `System.exit` requests shell closure; a library used for any VM
creation attempt stays loaded until application exit. Six genuine Windows JVM
scenarios passed, covering runtime/JNI checks, Unicode arguments, missing main,
Java exceptions, invalid UTF-8 and `System.exit` hook delivery. These are recorded
in `artifacts/jvm-runner-host-reference.json`; the Orbis objects compile but no
PS4 JVM has executed this boundary.

## Diagnostics 1.07 dependency probes

The optional build links real PS4-target static libraries and preserves the default 1.06 package directory:

```powershell
./scripts/build-libffi-ps4.ps1
python ./scripts/build-zlib-ps4.py
python ./native/openjdk/compile-native.py
./scripts/build-ps4.ps1 -RuntimeDependencies
./scripts/test-ps4-emulator.ps1 -RuntimeDependencies
```

The output is `build/ps4-runtime/IV0000-PSJV00001_00-PS4JAVAPROBE0000.pkg`, Diagnostics 1.07. Its production package has passed extraction and structural/hash checks and is staged at `/data/pkg/PS4-Java-Diagnostics-1.07.pkg` on the test console. The package includes component notices and licenses.

- **libffi 3.4.8:** nine actual `ffi_prep_cif`/`ffi_call` cases exercise integer/floating argument passing, register spills, pointers, structs, variadic calls and long double. Upstream closures compile but closure execution remains unavailable.
- **zlib 1.3.2:** compression/decompression, corruption rejection, a known CRC32 vector and raw DEFLATE roundtrip. Gzip file wrappers and Java ZIP JNI adapters are outside this probe.
- **OpenJDK fdlibm:** native math checks, including finite reference values, NaN and signed zero. These call compiled OpenJDK C sources; they do not start Java.

All three probes passed in shadPS4, including all nine libffi cases, and later passed on hardware in the combined 1.08 package. The dedicated 1.07 package has no recorded console run. Its dashboard marks OpenGL unavailable because it does not bundle Mesa; Java 17, full LWJGL and native Play remain unavailable across the packages. Build details are in `artifacts/libffi-native-build.json`, `artifacts/zlib-native-build.json` and `artifacts/openjdk-native-compile.json`; emulator evidence is under `artifacts/emulator-evidence-1.07/` and hardware results under `artifacts/console-launch-1.08.json`.

## Diagnostics 1.08 graphics package

The combined graphics build includes the 1.07 dependency probes and a real
Mesa 25.0.7 OSMesa/softpipe probe:

```powershell
python ./scripts/build-mesa-ps4.py
python ./scripts/write-mesa-notices.py
python ./native/openjdk/build-sync-probe.py
./scripts/build-ps4.ps1 -MesaProbe
./scripts/test-ps4-emulator.ps1 -MesaProbe -Usb marked -MountLayout sandbox -Seconds 30
python ./scripts/test-ps4-tls-layout.py
```

Its output directory is `build/ps4-mesa/`. The probe requests a core OpenGL 3.2
context and checks GLSL 150, sampled texture pixels, depth rejection, framebuffer
completeness and blit/readback. On success it writes an actual 640×360 image to
`/data/ps4java/mesa-probe.ppm`. Triangle cycles through the USB pages and image
page; Square also exports that image. Java 17 and native Play remain unavailable.

Every packaged build now extracts its own PKG and compares all staged payloads,
including component notices. The structural verifier checks that conversion to
Orbis ELF preserves enough TLS storage for the compiler's offsets. A captured
16 KiB-versus-64-byte TLS underallocation is covered by the regression command.
The upload script requires matching successful target graphics execution in the
emulator before staging this package. Emulator passes are separate from console
passes. The matched 1.08 console run subsequently passed all graphics checks and
all eight synchronization cases, including native attribute storage canaries.
The exported PPM and capabilities matched the internal files on USB read-back,
and the user confirmed normal Circle exit. See `artifacts/console-launch-1.08.json`.
Performance and Minecraft sessions still require testing; the probe's duration
includes startup and shader compilation and is not a game frame-rate measurement.

## Remaining native Java port

The research baseline is [`battleblow/jdk17u` BSD branch](https://github.com/battleblow/jdk17u/tree/bsd-port), pinned at commit `4393b4c31a406bdf46aea1c092c1828846a5b962`. Its BSD platform code offers a starting point for OpenJDK's OS abstraction. Actual Zero interpreter and shared-runtime source units compile against OpenOrbis, and all 57 fdlibm C sources form a target archive. The component report records successful and failed units, commands, source hashes and unresolved symbols. This is a partial component build: BSD OS integration remains unfinished, including missing stock-FreeBSD interfaces such as `sys/sysctl.h`. An Orbis userland is not a stock FreeBSD system, and setting `--target=x86_64-pc-freebsd12-elf` alone does not port a VM.

Required work remains:

1. Finish the Orbis cross-build configuration and link the **Zero** interpreter. Integrate the compiled libffi dependency, JNI wrappers and remaining Java core natives. Bootstrap/build tools execute on the host; target libraries use the OpenOrbis sysroot/linker/SELF conversion.
2. Adapt HotSpot's BSD memory, thread/TLS, stack inspection, signals, clocks and dynamic loading to the console ABI. Verify the real page size and signal/context structures. Validate VM reserve/commit/uncommit and GC page handling against console probe evidence.
3. Port Java filesystem, NIO sockets, ZIP/zlib, entropy, charset and native-library loading. Minecraft uses LWJGL for graphics; headless-only Java does not remove these other Java native dependencies.
4. Package Orbis native libraries as PRXs with correct exports/import NIDs, verify symbol lookup and then run this same probe class from an embedded VM on PS4. The Windows/Linux `.dll`/`.so` files cannot be used as PS4 natives.
5. Validate Zero interpreter boot, class loading, GC and JNI repeatedly before vanilla Minecraft startup. Investigate HotSpot/JIT only after console executable-memory and signal behavior is established.

No `libjvm.prx`, target Java runtime image or fake successful Java capability is delivered. The [pinned upstream build documentation](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/doc/building.md) documents the libffi and cross-build requirements.

## Mesa and LWJGL gates

Mesa **25.0.7** source is pinned by its [official release checksum](https://docs.mesa3d.org/relnotes/25.0.7.html). OSMesa was removed in [Mesa 25.1](https://docs.mesa3d.org/relnotes/25.1.0.html), so this reference backend must stay on the older branch. Start with softpipe and no LLVM JIT, no window-system GPU backend and no Vulkan. This is a software correctness baseline; base-PS4 frame rates remain unknown.

`probes/graphics/osmesa_probe.cpp` is a cross-platform reference contract: request a real OpenGL 3.2 core context, compile GLSL 150, sample a texture, render a depth-tested foreground/background into an FBO, verify exact center/corner pixels, blit to the offscreen surface and time 60 frames at 640×360. The independently built Windows `probes/gl_probe.cpp` adds a PPM capture and runtime DLL loading. Both require a real OSMesa implementation. The delivered desktop Mesa results are **host-only**.

The target Mesa build uses pinned sources, Meson generators and an OpenOrbis cross file. It produces a real static OSMesa/softpipe library and linked probe; `artifacts/mesa-native-build.json` records commands, source patches and output hashes. Orbis clock and condition-wait adapters are implemented but still need target execution checks alongside pthread/TLS, shader compilation, readback and VideoOut presentation. See [Mesa port details](mesa-port.md). Then port **LWJGL 3.3.1** native modules actually selected by Minecraft 1.20.1: JNI core/memory/platform queries; GLFW events/window/context bridge; GL function resolution; stb image handling; and an OpenAL-compatible audio output backend. Controller polling must feed both launcher navigation and the game's GLFW/compatibility-mod mappings. Passing the CPU framebuffer diagnostic establishes none of these GL/audio capabilities by itself.

Native Play must stay disabled until console evidence establishes Java 17/JNI, GL context/shaders/FBO, the required LWJGL modules, audio, storage and a vanilla save/reload session. Fabric and controller mods follow vanilla success. Account registration and Minecraft service permissions are separate external requirements, independent of this runtime work.

## Version 1.02 fixes and limits

The original linker script left lifecycle array boundaries as undefined weak symbols. In the emitted PIE, the exit code mixed a PC-relative address for `__fini_array_end` with a zero GOT reference for `__fini_array_start`, potentially calling memory before the image. `crt-arrays.ld` defines real hidden init/fini ranges. The structural verifier now rejects the preserved 1.01 ELF and accepts both 1.02 builds; the 1.02 console retest still crashed after Circle, so this correction alone did not resolve termination.

The bundled `time.h` uses Linux clock IDs while `clock_gettime` is imported from the Orbis/BSD library. Version 1.02 uses the native process-time counter/frequency and gettimeofday APIs, validates ranges, logs sample values and displays threads and clocks separately. The old combined FAIL 5 photo alone cannot distinguish a thread result from a clock comparison failure. Executable mapping PASS tested permissions, not execution of generated instructions or JIT readiness.

USB discovery checks USB0 and USB1 against the prepared drive marker and a write/fsync probe. Boot logs are flushed at complete startup lines. Both versions remain diagnostics; target Java, Mesa/OpenGL, LWJGL and Minecraft have not been ported.


## Version 1.02 hardware evidence and 1.03 changes

The supplied 1.02 photo shows VideoOut, input, storage, 32 MiB heap, thread join, monotonic/wall clocks, loopback and executable mapping permissions passing with code zero. Boot Control still produced CE-34878-0 after Circle, as explicitly confirmed by the user. USB0 and USB1 returned `0x80020002` (ENOENT) when opening the marker. The returned exFAT USB on the PC contains the exact marker filename and no exported logs. Those checks do not distinguish an invisible mount from an invisible/missing marker within the application’s filesystem view.

Version 1.03 loads the System Service module and asks the shell to close the title. This follows the [PS4 Cheats Manager exit path](https://github.com/bucanero/PS4CheatsManager/blob/main/source/main.c); a [separate Orbis port reports SIGSYS in `_exit`](https://github.com/orbis-ports/orbis-compat). Our 1.02 compiled `_Exit` calls the imported `_exit`; we have no crash dump proving the signal on this user’s console. A compiled-main check verifies that both 1.03 binaries call the shell service and have no return instruction. Display memory and service resources remain valid during the request and are reclaimed by process termination. If closure fails, the displayed error allows PS-menu close without entering the previous teardown path.

Version 1.03 USB discovery checked slots 0 through 7, separated read-only mount/marker visibility from write/fsync results, and compared native and libc marker access. Writes required the project's marker. It did not alter credentials, unjail the process or create missing mount points. The user subsequently confirmed Circle worked, while USB export still failed. No Java/OpenGL/gameplay capability was enabled by these foundation passes.

## Version 1.03 console results and 1.04 USB fix

The user reports Circle works in 1.03. The supplied USB page shows sandbox state
1 and ENOENT for all global mount paths, with matching native marker errors and
libc errno 2. Version 1.04 probes both sandbox and global namespaces, based on
the [open-source reference review](ps4-open-source-reference.md). Six emulator
cases passed, including sandbox/global export, slot 7 and rejection of absent
or unmarked drives. Both production packages passed payload extraction and
structural/hash checks. The 1.04 hardware test still returned ENOENT for every
USB path. The shell exit path remained the one confirmed in 1.03.

## Version 1.05 startup failure and 1.06 hardware recovery

The corrected homebrew AUTHINFO in 1.05 made the marked `/usb0` drive writable,
but the application crashed during display startup. A stale 1.04 capability file
was not accepted as evidence for that run. Version 1.06 explicitly loads VideoOut,
User Service and Pad before their APIs and checks every module result. The
matching 1.06 console run reached the dashboard, passed all eight foundation
checks and exported logs successfully; FTP read-back verified the USB copy.
These results establish foundation behavior only. Java, OpenGL, audio and
Minecraft still require their own console evidence.
