# Java OpenGL integration — Diagnostics 1.34

Diagnostics 1.33 established actual Java-to-LWJGL core execution on the PS4.
Diagnostics 1.34 connects the real LWJGL 3.3.1 OpenGL Java classes and JNI bindings
to the existing Mesa 25.0.7 OSMesa/softpipe port. **All nine Java graphics groups
passed on the physical PS4, result 511. JVM destruction returned zero and the
user confirmed normal Circle exit. Native Play stays locked.**

Retained hardware run `1791835523817-67-1542608` is bound to the delivered package,
all 1,781 frozen inputs and exact FTP files by
`artifacts/console-launch-1.34-success.json`. No Java exception remained; the
same run also passed the Java LWJGL core, JAR, NIO, GC, worker/JNI and ZIP checks.
The receipt validator rejected 31 malformed variants of this genuine saved run.

The portable native build compiles 182 unchanged generated upstream C files and
exports 2,226 OpenGL JNI methods. The Windows WGL unit is excluded; window-system
integration remains a separate GLFW milestone. A small project adapter requests
a genuine OpenGL 3.2 core context at 640×360, resolves GL functions through
OSMesaGetProcAddress and validates framebuffer/context ownership. It does not
implement OpenGL commands itself.

The official OpenGL Java JAR is unchanged. The private core JAR changes only its
Library loading rule to permit the statically linked `lwjgl_opengl` module in
addition to `lwjgl`; all other unavailable modules still fail explicitly.
The recorded target remains Orbis, with no desktop-platform impersonation.

The production Java probe requires nine completed groups, result **511**:

1. Real context version and OpenGL 3.2 capability.
2. Actual LWJGL thread-local JNI table injection and working JNI afterward.
3. Clear and blue pixel readback.
4. GLSL 150 compilation and program linking.
5. Complete framebuffer with a color texture and depth renderbuffer.
6. Textured triangle drawing and red pixel readback.
7. Depth rejection of a triangle behind the first one.
8. Texture replacement, green readback and framebuffer blit/readback.
9. GL resources, capability pointers and context cleanup.

Rendering runs in a Java worker that is joined before native VM destruction.
After GL.destroy frees the missing-function table, the worker also clears its
copied JNI capability pointer. It never calls a missing-function abort stub.
The native runner hashes the core, OpenGL and helper JARs, preserves caller-owned
exceptions and releases its JNI local frame on failure. Reporting requires
the complete 511 result and successful VM destruction.

**PC verification:** five real Java/Mesa cases passed, including two successful
worker contexts and rejection of a missing function, bad shader, limited GL
version and wrong class origin. The production JNI runner passed seven cases and
138 checks, including each JAR hash failure, length/path failures, caller exception
ownership, partial results, malformed output, short buffers and formatter canaries.
These are Windows Java 17/softpipe results, not PS4 performance measurements.
The hardware receipt validator also rejects 31 malformed or reordered PC
fixtures. Those fixtures are explicitly synthetic and never create a console
success receipt.

**Target compilation:** the private runtime registers 4,050 JNI bindings and
preserves 1,818 previous bindings. Only its registry member changes relative to
the 1.33 VM archive; 503 VM members stay byte-identical. Its full Mesa/TLS ELF link
has no unresolved symbols. Diagnostics 1.34 is structurally validated, contains
60,620,800 bytes and has SHA-256
`b08fe43fa99cc5712637dea5fff37f9bc363a9980142d325a80d522dfce704f0`.
Emulator guards establish pending Java graphics rather than claiming execution.
All 91 guards passed. The package was uploaded to the PS4 at
`192.168.1.18:2121` and read back with matching bytes/hash. Delivery evidence is
`artifacts/diagnostic-1.34-delivery.json`; 1,781 source, header, object, library
and report inputs are frozen in
`D:/PS4-Java-Builds/diagnostics-1.34/preserved-inputs/index.json`.

Build order:

```powershell
python native/lwjgl/opengl/build-native.py
python native/lwjgl/opengl/build-java.py
python native/lwjgl/opengl/test-desktop.py
python native/lwjgl/opengl/build-runtime.py
python native/lwjgl/opengl/build-runner-1.34.py
python native/lwjgl/opengl/test-runner-1.34.py
python native/lwjgl/opengl/build-console-1.34.py
python native/lwjgl/opengl/test-console-1.34.py
python native/lwjgl/opengl/stage-console-1.34.py --validate-only
```

Package builders refuse existing output directories; preserve prior builds before
rebuilding. Historical 1.33 receipts and frozen inputs retain their own scope.
The new package records `actualOpenGLRuntimeBuild`, `actualCoreJar` and
`glRunnerBuild`; the earlier runtime fields describe the preserved foundation.

The manual installation, launch, Circle exit and exact-run FTP retrieval for
`/data/pkg/PS4-Java-Diagnostics-1.34.pkg` are complete. This test does not establish GLFW/input, audio,
Minecraft world loading, Fabric compatibility or useful gameplay performance.
After export, retrieve the exact retained run and use
`native/lwjgl/opengl/record-console-1.34.py` to verify its package, frozen inputs,
FTP file hashes, prior Java results, GL result and destruction/exit ordering.
