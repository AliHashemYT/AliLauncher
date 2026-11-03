# AliLauncher Dev 2.38: real native-library bootstrap and filesystem repair

AliLauncher — created and maintained by AliHashemYT.

## Physical 2.37 evidence

The creator reports code -2. FTP collection preserves native run
`j25-2808940171` and child `sdl-17840030598`, both matching the delivered build
`alilauncher-minecraft263-v237-127b629f0eb6400c`.

- Account capability, fresh-instance validation (phase 11), input hashes, JNI
  registration and `JNI_CreateJavaVM` returned 0. Actual Minecraft bootstrap
  began at 9.352406 seconds.
- The genuine inference verifier entered with classfile major 46 at 14.143179
  seconds and returned 1 (verified) at 14.153323 seconds. This selected repair
  is now physically verified. It does not establish all JVM functionality.
- The first startup failure is
  `UnsatisfiedLinkError: Unported Orbis JNI library: lwjgl_opengl`, at LWJGL
  `GL.<clinit>`, then Mojang's `NativeLibrariesBootstrap.loadOpenGL`,
  `loadLibraries`, and real `Main.main(Main.java:142)`.
- Crash-report saving then fails with missing
  `sun.nio.fs.UnixNativeDispatcher.mkdir0(long,int)`, through
  `Files.createDirectories`, `FileUtil`, and `CrashReport.saveToFile`.
- Exit interception records -2 at 18.197163 seconds; error-notice writing and
  transaction release return 0. Read-only inspection of the unchanged authentic
  client confirms Minecraft's crash handler calls `System.exit` with its report
  result; failed report saving has a -2 return path. This was not a -2 result
  from JVM creation, which succeeded earlier.
- Presentation remains zero submitted/acknowledged frames, dimensions 0x0.
  No Minecraft title, gameplay, input, sound or normal JVM shutdown pass exists.

Raw console/account data and private bytecode inspections remain outside Git.

## Bundled repair

The authentic bootstrap eagerly loads OpenGL alongside STB, FreeType, OpenAL,
SDL, ShaderC, SPIRV-Cross and VMA, even with Vulkan requested. Disabling OpenGL
availability checks or returning invented function pointers would hide the
missing implementation. This revision instead provides:

- 193 genuine LWJGL 3.4.3 OpenGL C translation units, checked against the pinned
  upstream archive and compiled against actual Java25 JNI. Windows WGL is
  excluded and is not advertised as an Orbis window/context API.
- A bounded, immutable auxiliary lookup table for 2,271 actual OpenGL JNI
  exports. The existing core registry's 4,096-entry bound is retained.
- A checked static OpenGL library lifecycle hook. OpenGL generated methods use
  the existing genuine initialized core JNI/TLS helpers.
- An Orbis branch in upstream GL library initialization and exact library-name
  allowlisting. Its function provider resolves through the preserved real Mesa
  `eglGetProcAddress`. Unsupported libraries/symbols remain failures. A provider
  address is not proof of an available GL context or rendered frame.
- The existing EGL/Gallium/glapi/Expat archives from the preserved private
  launcher pipeline, checked against its retained dependency hashes. The
  selected Minecraft renderer remains Vulkan. Native Java25 OpenGL rendering
  and an SDL/OpenGL fallback are not claimed as physically verified.
- All six filesystem mutation/metadata bindings: mkdir, rmdir, unlink, rename,
  chmod and lstat. The established guarded kernel adapter, error decoding and
  JNI bodies are recompiled against the actual Java25 descriptors and its
  14-field metadata layout. Old Java17 VM/JNI objects are not substituted.
- New Java25 input hashes and classpath bindings for the actual changed core
  and OpenGL derivative JARs. The original Mojang client remains unchanged.

The working inference verifier, no-follow transaction gate, frontend recovery,
Java25 VM/image/heap policy, and existing Vulkan/SDL/audio/input providers are
preserved. All 15 Java17 preflight inputs and the account bridge stay unchanged.
No legacy world or account data is migrated.

## Checks and their limits

The filesystem host reference passes 425 checks, including 259 native boundary
checks, all six actual JNI bodies with a real Java25 VM, 14 source-built BSD
attribute fields, error/guard handling, and real temporary Windows file creation,
rename and deletion. Only the syscall boundary is injected; this is not a PS4
filesystem pass for the newly recompiled bindings.

A separate host reference executes the patched Orbis Java loading branch with
genuine Windows LWJGL DLLs and actual system OpenGL function addresses. Its
explicit host-only resolver fixture adapts the generic lookup ABI; it is not
EGL and is never linked into PS4. Unknown symbols remain zero, unsupported
libraries fail, and creation of capabilities without a current context is
rejected. This proves host bootstrap behavior, not PS4 GL/Vulkan presentation.

Build with `game238/build.py`, repeat `checks.py`, then `package.py` and
`deliver.py`. Full package extraction must match both executable layouts,
all updated Java25 app0 hashes, all 15 unchanged Java17 hashes and the preserved
account-storage keystone. FTP uses one session, a unique filename and complete
SHA-256 readback. Private local dependency assumptions remain documented;
this is not a reproducible public alpha or redistribution authorization.

## Next physical test

After verified delivery, install only `/data/pkg/AliLauncher-Dev-2.38.pkg` as an
upgrade. Select the existing **Minecraft 26.3 Vanilla** profile and Play. Report
the furthest stage/error. If the real title appears, briefly check menu input
and sound, then Quit Game. No world loading/reset is needed. Leave failures or
an unchanged startup stage after three minutes open with FTP enabled. Preserve
all older worlds in their existing matching-version instances.
