# Orbis NIO metadata work

Diagnostics 1.29 passed native metadata checks on the physical base PS4,
firmware 11.00. Its exact run is `1791558662664-72-1832430`. Both packaged
files have device 688127816: the 22,057,792-byte runtime image has inode 22;
the 11,498-byte probe JAR has inode 23. Repeated metadata remained stable.
Java/GC/four-worker JNI/ZIP checks passed and the user confirmed normal exit.
These results establish native stat identity, not Java NIO or JAR execution.

The adapter in `native/libnio` decodes the explicit 120-byte kernel stat ABI
with canaries, validates mode/size/timestamps, widens unsigned device/inode
values correctly and publishes 14 fields together. It retries interrupted
reads at most four times. Its separate JNI layer uses generated pinned
OpenJDK declarations and the actual UnixFileAttributes field descriptors.
Unsupported *at, extended attribute and birth-time capabilities remain zero.

The SDK's typed `getcwd` and `readlink` implementations are ENOSYS stubs.
The adapter rejects unavailable cwd output. Pinned UnixFileSystem already
supports `sun.nio.fs.chdirAllowed=true`, which resolves relative paths
against the explicit absolute `user.dir` rather than querying process cwd.
A future metadata JVM probe requires this option before filesystem provider
initialization. Diagnostics 1.29 retains the existing JVM options and does
not run the new JNI adapter or Java metadata probe.

The independent desktop fixture executes the production validation/JNI code
against source-built UnixFileAttributes, UnixFileKey and UnixException classes.
Only the kernel stat data is injected. Its 107 checks cover all 14 fields,
error paths, canaries, initialized-field requirements, stable/distinct Java
file keys, four native cases and rejection of partial/malformed reports.
The desktop NIO load hook is isolated as `JNI_OnLoad_nio_reference` so it
does not intercept Windows' real filesystem library; the target hook remains
`JNI_OnLoad_nio`. Actual desktop JVM create/destroy codes are zero.

An independent Java probe compiles against the source-built java.base API.
Its complete contract requires stable non-null file keys, exact lengths,
repeated timestamps, relative resolution and a missing-path exception.
The Windows provider supplies null file keys, so the full probe correctly
rejects it. A smaller real desktop file shape case and eight rejection
executions pass. This is not a successful target Unix provider run.

Reproduce the independent builds and checks:

```powershell
python native/libnio/build.py
python native/libnio/test-metadata.py
python native/libnio/build-metadata-probe.py
./scripts/build-ps4.ps1 -NioMetadataProbe -OutputDirectory D:/PS4-Java-Builds/diagnostics-1.29
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/test-ps4-emulator.ps1 -NioMetadataProbe -BuildDirectory D:/PS4-Java-Builds/diagnostics-1.29 -RunDirectory D:/PS4-Java-Builds/emulator-1.29 -MountLayout sandbox -Seconds 15
python scripts/test-nio-metadata-packaging.py
python scripts/test-nio-console-evidence.py
```

All 76 emulator checks, 25 packaging rejection gates and 26 hardware receipt
rejection checks pass. The emulator rejects its incompatible signal context
before actual VM creation; its guard results cannot establish Java execution.
Retained console receipts are `artifacts/console-launch-1.29-success.json`
and `artifacts/openjdk-zero-bootstrap-console-1.29.json`. Input preservation
index SHA-256 is `563e8ce07aa3e70b66ae364cd1cd1e859554cb58da5e6a095ccf523e53c6fe58`.

The next candidate compiled and strict-linked independently with
`python native/libnio/build-runtime-candidate.py`. It preserves all 246
baseline static bindings and unrelated VM object bytes, adds four metadata
JNI methods and the static NIO hook, and preserves 503 unrelated VM archive
members byte for byte. `python native/libnio/test-runtime-candidate.py`
passes 265 actual production registry checks on PC with injected function
addresses. Reports are `artifacts/openjdk-zero-nio-candidate.json` and
`artifacts/openjdk-zero-nio-registry-reference.json`.
It does not replace the tested runtime, generate a console package or claim
Java NIO success. Provider execution, archive class loading, native path
canonicalization and Minecraft integration still need implementation and
hardware evidence. Native Play remains locked.

The independent same-VM metadata runner is now compiled and strict-linked
against that NIO candidate. It embeds the hash-bound Java 17 probe bytecode,
adds the required directory-resolution options before VM creation, calls
`runMetadata(String,String,long,long)` before destruction, and still destroys
the VM when that call fails. The original console-tested bootstrap source is
unchanged. The generated variant uses the probe JAR as the first fixture and
the module image as the second, with `/app0/runtime` as `user.dir`, so its
relative first-file test resolves to the actual packaged JAR.

```powershell
python native/libnio/build-metadata-runner.py
python native/libnio/test-metadata-runner.py
```

The production runner passed **18 desktop scenarios and 198 assertions** using
real JNI with `-Xcheck:jni`, including invalid hashes/class versions, missing
methods, Java exceptions, duplicate class definition, pending caller exceptions,
partial results, local-reference cleanup and real VM destruction. The successful
Java return body is explicitly injected in that test; the actual metadata probe
fails under the Windows provider and its exception is handled. This verifies
the invocation boundary, not target NIO semantics. Reports are
`artifacts/libnio-metadata-runner-build.json` and
`artifacts/libnio-metadata-runner-reference.json`.

Diagnostics **1.30** now packages the generated same-VM runner, four NIO JNI
methods and the static NIO load hook. Its 251 bindings preserve the 246 baseline
bindings and 503 unrelated VM archive members. It reports `nioJavaMetadata`
separately from the earlier native metadata and baseline Java results, with
stage, exception stage, return mask and local-reference cleanup fields. Native
Play stays locked. The baseline `jvmZeroBootstrap.javaNioMetadataVerified` field
continues to describe the older baseline probe only; the new `nioJavaMetadata`
object is the sole result of this new provider test.

```powershell
python native/libnio/build-console-candidate.py
python native/libnio/test-console-candidate.py
python native/libnio/stage-console-candidate.py --validate-only
```

The package passed PKG hash/signature validation, extraction and structural
checks, and **79 emulator checks**, including three guards against premature
NIO/JAR claims. The emulator rejects its incompatible signal context before
VM creation and never invokes the new Java probe. Sources, objects, reports
and generated variants are recorded and frozen alongside the package.
The original 1.29 sources and hardware receipts remain intact.

Package SHA-256:
`faad4201dd31bbd2dd07f74139684c7df304814410c657dec9211316278f4d8c`.
It was uploaded and read back byte for byte at
`/data/pkg/PS4-Java-Diagnostics-1.30.pkg` on `192.168.1.15:2121`.
Delivery evidence is `artifacts/diagnostic-1.30-delivery.json` and the immutable
input index is `D:/PS4-Java-Builds/diagnostics-1.30/preserved-inputs/index.json`.
**1.30 passed on the physical base PS4, firmware 11.00.** The exact retained run
`1791563002327-116-1803632` returned mask 63 from the unchanged Java metadata
method, with both local-frame operations recorded, no Java exception and a
zero result from `DestroyJavaVM`. The user confirmed normal Circle exit.
The baseline arithmetic, GC collection proof, four-worker JNI callbacks and
ZIP roundtrip also passed in that same VM. The native metadata backend recorded
four successful cases with stable and distinct file identities.

`artifacts/console-launch-1.30-success.json` binds the exact-run FTP files to
the package hash, runner/class digests and **996 preserved inputs**. The strict
recorder also rejected 19 malformed capability/log fixtures, including partial
masks, incorrect digests, integer/boolean substitution, missing local cleanup,
failed VM destruction, false JAR claims and reordered/duplicate traces.

```powershell
python native/libnio/test-console-receipt.py
```

This is evidence for the bounded Java NIO metadata method. It does not establish
Java NIO sockets, native `realpath`, JAR class loading, or Minecraft startup.
The separate [Diagnostics 1.31 JAR probe](jar-classpath.md) is the next step.
