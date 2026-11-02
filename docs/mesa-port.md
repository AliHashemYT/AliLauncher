The project cross-compiles **upstream Mesa 25.0.7 OSMesa and softpipe** for the
Orbis x86-64 ABI. The graphics probe passed on the **physical base PS4 with
firmware 11.00**, reporting **OpenGL 3.3 core with softpipe**, after passing in
shadPS4 0.19.0. Minecraft gameplay remains unavailable.

Run from the project root on Windows:

```powershell
pwsh -NoProfile -File scripts/bootstrap-mesa-source.ps1
python scripts/build-mesa-ps4.py
python native/mesa/test-host-probe.py
```

The source archive SHA-256 is
`592272df3cf01e85e7db300c449df5061092574d099da275d19e97ef0510f8a6`.
The source and the Windows Flex/Bison generator are checked against
`native/mesa/source.lock.json`. Python tools live in `build/mesa-ps4/tools`, with
pinned package versions. No WSL installation, proprietary graphics SDK, desktop
Mesa binary, or LLVM JIT is used to compile the Orbis library. The existing
Windows Mesa DLL is used only by the separate host reference test.

The native build is configured for OSMesa, softpipe, static linking, C11 and C++17.
EGL, GLX, DRM surfaces, Vulkan, hardware drivers, shader cache, LLVM, GLVND, and
X11/Wayland integrations are disabled. Upstream Mesa's documented Meson cross
build is the starting point. [Mesa Meson documentation](https://docs.mesa3d.org/meson.html)

`native/mesa/apply-orbis-patches.py` starts every patch from the verified source
archive and records original/patched hashes. The changes:

- Recognize Orbis as a POSIX target separately from desktop FreeBSD. The SDK
  does not provide FreeBSD `sysctl`, `umtx`, or its processor-affinity headers.
  Mesa's existing pthread synchronization fallback replaces its futex backend.
- Return unavailable for system-memory capacity queries instead of inventing
  a memory limit. Optional CPU-time statistics remain unsupported.
- Generate POSIX scanners on the Windows host. Windows-target `--wincompat`
  skeletons and a C99 macro injected into C++ scanners are unsuitable for Orbis.
- Resolve the SDK's `_isinf`/`_isnan` macro collisions with GLSL builder methods.
- Use Mesa's existing GNU `__thread` declaration path for Orbis's C-defined
  GL dispatch/context TLS pointers. C++ `thread_local` declarations otherwise
  produce an undefined weak dynamic-initializer wrapper that the SELF tool
  cannot resolve; no synthetic initializer is added.
- Select upstream portable C GL entrypoints for Orbis. The desktop handwritten
  dispatch assembly accesses TLS through `FS:(RAX)`, which faulted in the
  emulator after successful context creation. Compiler-generated C TLS accesses
  use `FS:0` plus an ordinary offset, already exercised during initialization.
  Mesa 25.0.7 has no `assembly=false` option, so the static GL API target excludes
  its assembly source and uses its existing `glapi_dispatch.c` implementation.
  This is a correctness baseline, now exercised by the hardware probe; dispatch
  and sustained rendering performance still require measurement.
- Disable the optional HUD signal handlers; no signal-based HUD control is used
  by this renderer.
- Embed OSMesa as a static library. There is no desktop `.so`/DLL loader or
  dynamic Orbis PRX conversion claim.
- Use the launcher's native counter and wall-clock adapters for Mesa's timespec
  implementation. Linux clock ID constants from the bundled headers do not
  cross into Orbis. Condition waits convert monotonic deadlines to the default
  realtime condition-variable clock; changing wall time during a wait can affect
  that wait. CPU-time clocks are unavailable.
- Initialize recursive mutexes through explicit native pointer-handle attribute
  declarations. The pinned SDK declares a four-byte mutex attribute, while the
  native API modeled by shadPS4 writes an eight-byte handle. The old declaration
  let attribute destruction overwrite a saved register during context creation.
  The adapter retains actual recursive type `2`, checks native errors and uses
  real kernel imports. Default condition attributes are passed as `NULL`, which
  also avoids undersized SDK condition-attribute storage. See the tagged
  [native type definitions](https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/core/libraries/kernel/threads/pthread.h)
  and [attribute implementation](https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/core/libraries/kernel/threads/mutex.cpp).

`build/mesa-ps4/build-evidence.json` and `artifacts/mesa-native-build.json` record
the current configuration, source/patch hashes and actual compiler/link results.
Build directories contain a digest of the cross file, because Meson reconfigure
can retain old compiler arguments. The scripts never execute a target binary
during a cross-compile.

`build/mesa-ps4/archive-link-group.json` is the integration manifest. Its
`libraries`, `objects`, `includes`, and SHA-256 map describe the actual output
files. Link the manifest's Mesa/probe/adapter outputs with
`native/ps4/runtime_host.cpp`, OpenOrbis libc, libkernel, libc++, and libm. The
standalone `probe-link.elf` confirms native symbol resolution. Static libraries
and a linked ELF prove compilation and linkage only.

The standalone linker check uses `scripts/prepare-mesa-link.py` to retain split
`.tdata.*` and `.tbss.*` sections at a page-aligned virtual address with native
TLS block alignment `32`. The unchanged SDK linker script only matched unsplit
TLS section names; giving the TLS block page alignment also disagreed with the
SELF loader's block rounding. The adapted script and its hash are recorded in
the build evidence. No ELF or SELF fields are patched after linking.

The probe interface is `native/mesa/probe.h`. It takes caller-owned RGBA storage
(initially 640×360), a report and a stage logger. It requests a real OpenGL 3.2
core context, checks the actual version, compiles GLSL 150, samples a texture,
checks foreground/background pixels, verifies depth occlusion, creates a color
and depth FBO, and verifies a blit to OSMesa's default framebuffer. Every API is
obtained through `OSMesaGetProcAddress`; missing symbols fail the probe. Stage
logging happens before potentially failing calls so the next console test can
locate a crash without repeated photos.

The Orbis probe also reports the real allocation address and size for shared
context state and the default ATI fragment shader, then reports the shader
pointer before its reference count is updated. These traces distinguish an
allocation failure from corruption during initialization. The logger callback
is installed only during a serial probe and its diagnostic formatting preserves
`errno`; it does not supply replacement objects or change the OpenGL checks.

An audit of the linked diagnostic found SDK libc imports beyond Mesa's adapted
clock path. `time()` still calls `clock_gettime(0)` and is referenced by optional
Gallium compute self-tests and libc syslog, rather than the normal probe clock
path. Mesa's CPU detection calls SDK `sysconf`, whose processor-count path calls
`cpuset_getaffinity`; the current emulator resolves that function as a stub.
Mesa's generic thread creation still calls `pthread_sigmask`, so its mask
constants and native worker-thread behavior need explicit Orbis verification.
The remaining `sigaction` call belongs to SDK `abort`, with Mesa's optional HUD
signal handlers disabled. Imported symbols alone do not prove a path executes.

The same probe passed against the existing desktop Mesa 25.0.7 softpipe DLL,
reporting an actual OpenGL 3.3 core context. See
`artifacts/mesa-native-probe-host-reference.json`. That reference result is
**desktop-only**.

The actual Orbis implementation then passed in the Diagnostics 1.08 emulator
smoke run `diagnostic-smoke-marked-sandbox-0-20261006-191426-797` on 2026-10-06.
Its native context reported `3.3 (Core Profile) Mesa 25.0.7`, renderer `softpipe`,
and `GL_NO_ERROR`. GLSL 150 compilation, texture sampling, pixel readback, depth
occlusion, color/depth framebuffer rendering and the framebuffer blit all passed.
The application also saved its 640×360 PPM image, exported identical image bytes
to the emulated USB, and exited through the system service with process code 0.
The recorded 302,323 microseconds is one complete diagnostic probe duration,
including setup and teardown; it is not a gameplay frame-rate measurement.

`artifacts/mesa-native-emulator-report.json` binds these results to the source
archive, every upstream patch, the cross configuration, TLS linker script, native
library and probe/adapter objects, the captured log/report/image, and both target
executables. The library SHA-256 is
`497afa4dec8378bc78dc63efbc367142a62996b5deee0aa94814f89eef5cbc59`.
The Diagnostics 1.08 production PKG is 21,037,056 bytes with SHA-256
`5d552fadfafc35dc55f2deb289af71c191b12747b3f714f15cd1b48b41f8d220`.
The Mesa source, objects and integration manifest remained unchanged when the
emulator evidence was recorded.

The smoke executable explicitly excludes the foundation loopback and executable
mapping checks because shadPS4 aborts those unsupported paths. Its Mesa, shader
and image assertions remain active. The report distinguishes the smoke target
hash from the production executable and PKG hashes; a passing smoke run is not
a complete production-package run. The captured emulator capability record is
explicitly labeled `evidence: emulator-only` and remains separate from hardware
evidence.

The physical PS4 then ran the production Diagnostics 1.08 package. Its matching
capability/log run ID is `1791307022034-70-1482359`, with source files collected
through read-only FTP in `artifacts/console-ftp-20261006-191817-555935`. All core
context, shader, texture, depth, framebuffer, blit and readback checks passed,
with `GL_NO_ERROR` and image write code 0. The actual 691,215-byte PPM has SHA-256
`39da41a0758135693069abd94a36aad3202615073972fa18d0a864c05130112e` and displays
the green/cyan textured triangle on a blue background. Its USB export has
identical image and capability bytes. The exported log is an earlier snapshot
of the internal log, which continued recording after export.

`artifacts/mesa-native-console-report.json` records these hardware checks with
the verified source/patch/library/object hashes and local production package
hash. It also records the parent's package upload/readback verification and the
FTP collection receipts. `build/mesa-ps4/build-evidence.json` and
`artifacts/mesa-native-build.json` now record `consoleTested: true` for this
graphics milestone. The frozen integration manifest retains its original
compile-time capability fields; use the separate validation reports for later
runtime results.

The hardware's 237,830-microsecond probe duration includes context setup, shader
compilation, drawing, readback and teardown. It does not measure gameplay frame
rate or sustained rendering throughput. The log records a shell exit request;
the collected files alone do not establish the subsequent process exit. Java 17
and LWJGL remain unavailable, and the hardware capability record retains
`nativePlay: false`. Future graphics work includes sustained workloads, worker
thread behavior, resource lifetime checks, audio/input integration and eventual
Minecraft compatibility; no additional probe success is inferred here.

This backend performs software rendering on the CPU. It contains no GNM/GNMX
translation or GPU acceleration, and no Minecraft performance result is known.
Mesa 25.0.7 is deliberately retained because OSMesa was removed in 25.1.
[Mesa 25.1 release notes](https://docs.mesa3d.org/relnotes/25.1.0.html)
