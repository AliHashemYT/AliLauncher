# LWJGL 3.3.1 native core

The research port uses the official LWJGL 3.3.1 tag object
`65b1730a0cfff48110fb2d5ec3d9850442986174`, commit
`ad602750ad87939276d1889b28a757061e90715b`. This is the version used by
Minecraft 1.20.1. Source files and JNI headers are checked against pinned Git
blobs before compilation. See `native/lwjgl/source.lock.json`.

```powershell
./scripts/bootstrap-lwjgl.ps1
python ./scripts/build-lwjgl-ps4.py
python ./scripts/test-lwjgl-ps4.py
python ./scripts/build-lwjgl-ps4.py --host-reference
./scripts/build-ps4.ps1 -LwjglCoreProbe
./scripts/test-ps4-emulator.ps1 -LwjglCoreProbe -Usb marked -MountLayout sandbox -Seconds 30
```

The first build compiles 15 actual upstream C units plus original Orbis module
adapters using real OpenJDK JNI headers and the PS4 libffi 3.4.8 archive.
`build/lwjgl-ps4/liblwjgl_orbis_core.a` exposes 1,567 JNI symbols. A strict ELF
shared-library link resolves all imports against OpenOrbis; it is a link check,
not a packaged PRX or a complete LWJGL runtime. The build records commands,
source hashes, archive/probe hashes and ABI assertions in
`artifacts/lwjgl-native-build.json`.

The ten-case target probe executes actual native wrappers for pointer width,
allocation/calloc/reallocation, seven scalar and pointer types, aligned memory,
copy/set/overlap behavior, generated allocator and mixed-pointer downcalls,
libffi CIF layout and invocation, and invalid Orbis path/handle rejection. These
wrappers do not dereference `JNIEnv`; calling them from C establishes wrapper
and calling-convention behavior, not JVM/JNI integration. The report keeps
`jniVmTested` and `callbacksTested` false. All ten cases passed in isolated
shadPS4 execution and in the combined Diagnostics 1.09 emulator run. All ten
also passed on the physical firmware 11.00 PS4 in run
`1791324728170-67-1679147`. Matching logs and capabilities were retrieved over
FTP and bound to the uploaded package, unchanged core archive and probe object.
See `artifacts/lwjgl-native-console.json` and `artifacts/console-launch-1.09.json`.
USB capability and rendered-image bytes matched their internal counterparts.
The log records a shell exit request; this run has no separate user confirmation
of a normal home-screen return.

The desktop reference loads newly compiled C wrappers into a real Java 17 VM
and uses the actual LWJGL 3.3.1 Java JAR. Eight cases passed: native buffers and
reallocation, scalar access, primitive-array JNI copies, generated downcalls,
alignment, global references, and four concurrent native thread environments.
The environments stay alive together while their isolation is checked.
`ThreadLocalUtil.setupEnvData` creates state; the test does not assume repeated
setup is idempotent. Windows header inline declarations are parsed before the
MSVC-compatible LWJGL configuration. This header adaptation is used only in
the desktop reference, never the Orbis build.

`native/lwjgl/orbis_modules.c` calls actual Orbis load/start, symbol lookup and
stop/unload APIs. It keeps native integer module handles distinct from Unix
`dlopen` pointers, accepts explicit absolute PRX paths, serializes registry
changes and retains active symbol lookup operations. Callers must unregister
callbacks and stop using every function pointer before unloading; libraries
used by a JVM should remain loaded until application exit. Real successful
module loading and lookup have not been exercised by this core probe.

Diagnostics 1.09 keeps the verified Mesa/synchronization and dependency checks,
adds `lwjglCore` to its capability report, and leaves the complete `lwjgl`
capability and native Play unavailable. Its checked package is under
`build/ps4-lwjgl/` and is staged at
`/data/pkg/PS4-Java-Diagnostics-1.09.pkg` on the test console. Component licenses
are included in the PKG. The console test is complete: core wrappers,
Mesa rendering, synchronization and foundation probes passed, and USB export
succeeded. Further console testing should exercise new runtime functionality.

Required work remains: Java platform detection/loading for Orbis, PRX exports
and loading from a working target JVM, thread attach/detach and callback/closure
execution, GLFW window/context/controller integration with Mesa/VideoOut/ScePad,
OpenAL audio, STB/image natives and remaining modules selected by Minecraft.
No Linux platform identity or desktop native library is substituted on PS4.

Sources: [official pinned release](https://github.com/LWJGL/lwjgl3/tree/ad602750ad87939276d1889b28a757061e90715b),
[native core](https://github.com/LWJGL/lwjgl3/tree/ad602750ad87939276d1889b28a757061e90715b/modules/lwjgl/core/src/main/c),
[license](https://github.com/LWJGL/lwjgl3/blob/ad602750ad87939276d1889b28a757061e90715b/LICENSE.md).
