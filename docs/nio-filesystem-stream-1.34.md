# GPU1.34 NIO filesystem and cryptography bring-up

GPU1.33/run2074838 remains the accepted hardware baseline until the separate1.34
console receipt passes. The target remains native base PS4/FW11.00, Java17Zero,
Minecraft1.20.1 and Fabric. The user installs/launches manually; do not remotely
control the console or repeat the physical keyboard/mouse exercise.

## Implemented components

`native/nio-fs-v1/` implements ten pinned UnixNativeDispatcher JNI entries:
stat1, exists0, access0, open0, close0, read, write, opendir0, readdir, closedir.
Existing metadata/stat0/strerror/init code stays unchanged. No *at, xattr or
birthtime capability is advertised. Directory operations call public kernel
interfaces directly, with64 generation-tagged handles, guarded8KiB buffers,
whole-batch record validation, raw filename bytes, EOF/error separation, stale-
handle rejection and bounded interruption/deleted-record retries. Close is
attempted once and its token is invalidated even on error; this does not claim
that a failed native close released the resource.

The adapter uses the actual SDK int32 getdents/32-bit open mode/size_t read-write
declarations and checks flags/layout. A locally removed inconsistent d_fileno
macro permits assertions against the SDK's actual directory fields. POSIX
access uses libkernel and the same library's __error TLS, restoring prior errno.
Its firmware execution remains a console gate. No SDK/dependency files changed.

`native/nio-stream-v1/` compiles ten selected actual OpenJDK FileDispatcherImpl
bodies and four NativeThread bodies, preserving EOF/EAGAIN/EINTR mapping and
real socketpair/preclose/thread-signaling operations. fdval forwards to the
existing initialized IOUtil descriptor field; size0 uses the existing guarded
native-stat translator. The corrected BSD signal header supplies SIGIO23;
action structs are zero initialized and pthread_kill errors use returned errno.
NativeThread installs SIGIO for the process lifetime; the upstream initializer
retains one socketpair descriptor until process exit. No restoration/per-VM
resource-release proof is claimed. Mapping, locking, truncation, scatter/gather
and selectors remain outside this selected closure. OpenJDK license headers
and GPLv2+Classpath notices are retained in extracted source and package notices.

`native/nio-probe-v1/` adds an automatic Java fixture, actual JNI session and
typed delivery/receipt checks. The35 checks comprise7 directory,20 stream/
channel and8 fixed-vector crypto/default-policy checks. Temporary file creation
uses CREATE_NEW and a build/run-specific project path, then reuses the previously
validated java.io deletion path; no new unlink0 support is claimed. Source JCE
unlimited policies/default.policy and the new JAR receive exact hash preflights.
AES/CFB8 uses public fixed test keys/IVs, not production keys or entropy fallbacks.
No secure entropy, TLS/certificate verification, login or gameplay is established.

## Reproduction and evidence

Run from `H:/JAVA PS4` using Python3.12 and the pinned public tools under `.deps`:

1. `python native/nio-fs-v1/build.py`
2. `python native/nio-fs-v1/test.py`
3. `python native/nio-stream-v1/build.py`
4. `python native/nio-stream-v1/test.py`
5. `python native/nio-stream-v1/build-runtime.py`
6. `python native/nio-probe-v1/build-reference.py`
7. `python native/nio-probe-v1/test-session.py`
8. `python native/nio-probe-v1/build-session.py`

Successful reports are immutable. Existing-output guards intentionally refuse
another canonical run; use a new revision for changes, never delete receipts to
bypass a guard. Output is in timestamped `D:/PS4-Java-Builds` directories.

The production filesystem host reference passes334 checks, including800
concurrent directory lifecycles, real desktop JNI/UnixException and exact reads
of both source policy files through injected Windows kernel functions. The
stream/thread reference passes77 checks executing actual target-generated C
bodies through real desktop JNI/FileDescriptor/IOException. Its syscalls,
translated fstat and exception-message helper are injected. These tests do not
execute the default Unix provider, actual SIGIO/socketpair or Orbis kernel.

The automatic Java reference uses the existing four-module32MiB host setup:
complete policies yield mask7/counts7,20,8; missing JCE policies yield mask0;
missing default.policy yields mask3. Eight actual JNI session cases cover the
real fixture, wrong masks/counts, null/malformed failures, missing classes,
exceptions, duplicate invocation and local-frame cleanup. There are109 new
negative-only receipt/type/order cases; no full hardware success is fabricated.

The new VM links4,371 native bindings, retaining all4,347 old entries and the
unchanged510-member HotSpot archive/four-module image. Final-ELF inspection
passes72,262 checks, verifies4,371 actual JNI name/function mappings and8,742
relative relocations, and checks compiled session order through the new test
before DestroyJavaVM. TLS remains4,608/4,608 bytes with32-byte alignment. New
audio/input/dispatch/VideoOut/semaphore/TLS inspections also pass.

Canonical artifacts: `nio-fs-build-v1.json`, `nio-fs-reference-v1.json`,
`nio-stream-build-v1.json`, `nio-stream-reference-v1.json`,
`hotspot-nio-fs-stream-v1.json`, `nio-java-probe-reference-v1.json`,
`nio-java-session-reference-v1.json`, `nio-receipt-reference-v1.json`,
`gpu-java-window-build-1.34.json`, and
`gpu-stb-session-link-reference-1.34-v3.json`, all under `artifacts/`.
The older v2 inspection is retained: its packaging-recipe binding predates the
final recipe text. Delivery requires v3, checked against the final recipe and
same compiled ELF. No old receipt was relabeled. Use the final checked-in
delivery tools directly: prepare-delivery.py is an initial scaffold generator,
not a replay of subsequent validation fixes.

## Delivery and console gate

`native/gpu/window-delivery-v134/` is an isolated packaging/receiver revision.
It preserves previous library/graphics/input/audio checks and adds an exact
51-file runtime inventory, four new payloads, NIO counts, source-diff checks and
error/cleanup references. Entire inherited source closure revalidation, frozen
inputs, extraction/SFO checks and full FTP readback remain mandatory. Linked
ELFs and host results alone are not package or console success. Package,
transfer and console states come only from their separate1.34 receipts.

The package remains private due to earlier unresolved dependency licensing;
no Bandit/JavaUWP code was imported. No repository was published.

For console testing, keep keyboard/mouse connected and let the automatic run
finish; no typing/clicking is needed. Use FTP192.168.1.18:2121, one connection at
a time. Accept mask7/counts7,20,8 only alongside all previous genuine results,
empty failure types, correct stage order, joined worker and VM destruction0.
The user separately reports normal return home. Preserve raw crash/rejected
evidence before any rerun. Native Play stays locked.

After hardware success, important remaining work includes secure entropy, Java
DNS/sockets/selectors/TLS and additional APIs reached by the real Minecraft
client, then actual Minecraft/world/Fabric startup. This work makes no JIT,
playable frame-rate or shader-pack compatibility claim.
