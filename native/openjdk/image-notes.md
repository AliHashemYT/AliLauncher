# Source-built Java 17 bytecode candidate

This is a **java.base bootstrap bytecode candidate**, not a working PS4 Java runtime.
No candidate Java classes have been executed on PS4 or on the build PC. Host Java
is used only to compile sources and inspect the resulting image. Native libraries
are supplied by separate work and are not included in this image.

`build-runtime-image.py` verifies the pinned BSD OpenJDK checkout at commit
`4393b4c31a406bdf46aea1c092c1828846a5b962`, runs its actual Java generator tools and
make recipes, selects shared/Unix/BSD source files with BSD overrides, then
compiles all 3,071 selected sources using `--system none`. It builds a
`freebsd-amd64` java.base JMOD and a little-endian image with the host JDK's
`system-modules` and `generate-jli-classes` plugins disabled. No Windows
`lib/modules` or host runtime class files are copied.

The image contains 6,423 Java 17 class files. `image-verify.java` reads all image
class resources and compares them byte for byte against those compiled sources.
The module descriptor is compared against its source-derived JMOD version,
because JMOD adds the declared version and BSD target attributes. The check
includes Object, Class, String, System, Thread, SystemProps, Unsafe, the module
bootstrap, generated buffers and BSD filesystem/selector classes. Windows
filesystem/selector classes must be absent.

Generated data includes pinned Unicode names, currency rules, timezone data,
certificate store and BSD java.security configuration. Generated break iterator
data, blocked certificate list, public suffix list and crypto policy jars still
need assembly. Those omissions are recorded separately from native runtime
availability. No claim is made that BSD networking, filesystem dispatch,
signals or JNI callbacks are compatible with Orbis merely because compilation
succeeded.

The verified image is 22,044,261 bytes with SHA-256
`e6a2755b5804eb218e88f1d2bf211f0f208bdf723e57a45752074e862e12bcf5`.
Two independent full builds produced identical image bytes and identical class
sets/bytes. The current build report is `artifacts/openjdk-runtime-image.json`;
the 17 provenance, tamper rejection and reproduction checks are recorded in
`artifacts/openjdk-runtime-image-reference.json`. Build receipts include source,
generator, compiler, actual target preprocessing dependencies and output hashes.

## Build commands

```powershell
python native/openjdk/build-runtime-image.py --jobs 4 `
  --output 'D:/PS4-Java-Builds/runtime-image-candidate' `
  --report 'D:/PS4-Java-Builds/runtime-image-candidate/report.json'
python native/openjdk/image-build-probe.py
python native/openjdk/image-test-reference.py
```

The image builder requires the existing pinned OpenJDK source, bundled host JDK
17, LLVM/MinGW GNU make, OpenOrbis target headers and Git Bash at
`D:/Git/bin/bash.exe`. Output can reside on another Windows volume. In that case
the builder creates verified input junctions **inside the new build directory**
so the unmodified make recipes can use relative paths. Original source files
remain untouched. Supply a separate `--report` for an independent build, then
select a successfully verified report before compiling the probe.

## Separate Java/JNI probe contract

`image-bootstrap.java` compiles against the source-built exploded java.base
class set with `--system none`. `image-build-probe.py` produces a separate
3,713-byte JAR and its evidence receipt at
`artifacts/openjdk-runtime-image-bootstrap-probe.json`. Its hash is
`f6e61190a0e90d0eb3f5c9325b2deaa2873c087bf8d2a18968d706ce947cd16e`.

The class is `Ps4JavaBootstrapProbe` and stages are called individually through
JNI so a failing stage can be identified:

| Method | JNI descriptor | Expected result |
| --- | --- | --- |
| `runArithmetic` | `()I` | `229509137` |
| `runThreadAndGc` | `()I` | `524288` allocated bytes verified and worker joined within 2 seconds |
| `runFileRoundTrip` | `(Ljava/lang/String;)I` | `8` bytes written/read and probe file removed in the caller's selected directory |
| `runNativeRoundTrip` | `()J` | `81985529216487020` with payload unchanged |

`runThreadAndGc` requests `System.gc()`; its return value is not proof that a
collection occurred. Register the callback before `runNativeRoundTrip` using
`JNI RegisterNatives` with name `nativeRoundTrip` and descriptor `(IJ[B)J`.
The callback must return `(jlong value XOR jint seed) + sum(unsigned payload bytes)`
and preserve the array. Probe compilation and descriptor checks are recorded;
no stage execution or JNI callback success has yet been recorded.
