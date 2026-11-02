# Java archive and application classpath probe

Diagnostics 1.31 extends the working 1.30 same-VM bootstrap. It keeps the
251-entry static registry, NIO adapter, runtime image and prior Java/GC/JNI/ZIP
probes intact. It verifies a new 5,140-byte read-only fixture JAR before VM
creation and again at the JNI boundary. Each generated source, class, object,
command and packaged payload has a SHA-256 binding. Original 1.30 inputs and
hardware evidence remain preserved.

The independent Java 17 probe is compiled against the pinned source-built
`java.base` API. `runArchiveRead` uses real Java `ZipFile` and reads 4,096 stored
bytes and 4,096 DEFLATE-compressed bytes, verifies every byte, CRC, entry method,
length and EOF, and returns **8192**. `runClasspathLoad` calls the system class
loader, verifies that the loaded dependency's loader and code-source URI are
the expected fixture JAR, reflects its method, executes its bytecode and requires
the result **900**.

Only `Ps4JavaArchiveProbe` uses JNI `DefineClass`. `Ps4ArchiveDependency.class`
exists only as a compressed fixture entry; it is neither separately packaged
nor passed to JNI. The VM option is
`-Djava.class.path=/app0/runtime/ps4-java-archive-probe.jar`. No bootclasspath
append or permissive native ZIP symbol routing is added.

The production runner uses exact JNI descriptors and bounded inputs/local
references. Read failure prevents class loading. Java failures record the
exception class name without messages or stack contents, clear only the probe's
own exception, release its local frame, and return to the caller for VM
destruction. Existing caller exceptions are retained. The result formatter
requires both exact values, completed stages, valid inputs, clean local frames
and successful VM destruction before reporting `javaJarClasspathVerified`.
Native Play remains locked.

```powershell
python native/libjar/build-runner.py
python native/libjar/test-runner.py
python native/libjar/build-console-candidate.py
python native/libjar/test-console-candidate.py
python native/libjar/stage-console-candidate.py --validate-only
```

The runner strict-links against the existing Orbis candidate with no unresolved
symbols. **12 real desktop JNI cases and 185 assertions** passed, including
the unchanged production Java probe (no injected successful return), mismatched
class/JAR hashes and lengths, wrong bytecode version, relative paths, retained
caller exceptions, missing dependency, off-classpath and wrong-origin JARs,
malformed archives and changed payloads. All cases create and destroy a real
desktop JVM. Formatter canaries, partial-result rejection and duplicate class
definition cleanup also pass. Earlier independent Java archive tests retain
13 cases, including 12 expected failures.

The package passes PKG hash/signature validation, extraction and structural
checks, including the additional JAR payload. **82 emulator checks** passed.
shadPS4's incompatible signal context prevents VM creation; its results are
guard checks and native diagnostics, not Java archive execution evidence.

Package SHA-256:
`66f22f6b1788eee9496ca0203b42568eb881dfae3d5efbcaa1208cef06ce91ad`.
Reports are `artifacts/libjar-runner-build.json`,
`artifacts/libjar-runner-reference.json`, `artifacts/diagnostic-1.31-candidate.json`
and `artifacts/diagnostic-1.31-emulator-reference.json`.
**The console run passed.** Exact retained run
`1791564605197-120-1862188` returned read result 8192 and classpath result 900,
with both calls attempted and returned, clean local frames, no Java exception
and zero VM destruction result. The previous NIO mask 63, arithmetic, GC,
worker/JNI and ZIP probes also passed in that same VM. The user confirmed
normal Circle exit.

`artifacts/console-launch-1.31-success.json` binds the exact retained FTP logs
and capabilities to this package and **1,032 preserved inputs**. The strict
recorder rejects 27 malformed capability/log fixtures, including partial
results, wrong class/JAR bindings, integer/boolean substitutions, NIO regression,
failed VM destruction and missing/duplicate/out-of-order loader return markers.

```powershell
python native/libjar/test-console-receipt.py
```

The aggregate capability report records this under `jar_java_console`,
separately from the older 246-binding baseline and `nio_java_console`. Historical
build/delivery reports retain their original false prelaunch flags.
Minecraft startup and performance remain unverified.

The next source audit is `artifacts/lwjgl-java-integration-audit.json`:
the pinned core archive already contains 1,565 JNI exports, but upstream Java
platform detection rejects the VM's truthful `os.name=Orbis`, and the private
registry has no `JNI_OnLoad_lwjgl` route. `MemoryAccessJNI` triggers the real
`Library` initializer before its allocator methods can run. The next integration
must supply the explicit Orbis platform/library path and actual core native
initialization, then verify Java memory/direct-buffer/TLS calls before binding
Java OpenGL calls to OSMesa/VideoOut. The audit makes no claim that this port is
already implemented.
