# Minecraft socket startup repair: GPU1.58

## Actual console result from1.57

`artifacts/minecraft-console-1.57-blocked.json` binds package SHA256
`de085e49a991e77e786b7e851979cd98d9e9372f82e877902fb46a5dbd4e8771`,
build `8d169f0c-d557-4473-b973-6c39d99cf7ea`, and runs1706557/1737983.
Both runs passed the1GB direct-memory audit and all previous411 selected plus19
management assertions. The original53-check/seven-scenario TLS loopback fixture
passed in both runs. Its scope remains SSLEngine with public test certificates;
it does not establish external HTTPS or authentication.

The complete48-file game preflight passed. Original signed Minecraft1.20.1 Main
ran, datafixer bootstrap completed, and the render thread entered game
initialization. Both runs then raised:

`java.lang.UnsatisfiedLinkError: int sun.nio.ch.Net.available(java.io.FileDescriptor)`

The call came from SSLSocket error cleanup during Authlib's initial user-property
request. Minecraft produced its own crash report and called System.exit(-1).
The PS4 returned home; no game window/title was observed. The JNI exit receipt
records the nonzero code explicitly. OSHI's unsupported-Orbis hardware inventory
warning occurred earlier and was nonfatal; it is not the identified fatal error.

The original reader preserved the small logs then stopped at its8MB file limit:
real class-load logs were10966319/10965908bytes. The immutable reader-v2 raises
only the class-log limit to64MB, retains two identical full reads and all identity
and result checks, and successfully preserves both runs. Neither an error nor
returning home is counted as a title success.

## Implementation

`native/minecraft-socket-v1/build-native.py` extracts the original Net.available
JNI body and NET_SocketAvailable helper from pinned public OpenJDK
`4393b4c31a406bdf46aea1c092c1828846a5b962`. The JNI body is unchanged. The helper's
ioctl call routes through the existing unchanged `ps4jvm_io_pending` adapter,
which uses BSD `_IOR('f',127,int)` request0x4004667f and checks an output sentinel
and canaries. The upstream EINTR retry and socket error translation remain.
This avoids the SDK's unrelated Linux ioctl constants. Upstream copyright and
GPLv2/Classpath notices are retained in generated source.

The static native registry grows4424→4425. Every old row is byte-identical; the
only new row is Java_sun_nio_ch_Net_available. No fake zero-available stub or
global socket/memory override is used. Strict final ELF checks verify the actual
call route to the existing guarded adapter and error handler.

The new Java fixture uses real Socket/SSLSocket loopback connections, standard
SunJSSE/PKIX/HTTPS hostname checking and the existing deliberately public test
identity. It adds35 assertions across five scenarios: empty/partial read/EOF/
closed availability, TLS1.3 exchange and closure, and cleanup after rejection
of wrong hostname, unrelated root and expired leaf. Target randomness requests
the existing SUN NativePRNGNonBlocking provider; the host reference explicitly
uses DRBG because Windows does not supply that target provider.

The new JNI adapter requires both mask31 and count35 before Minecraft can start.
It reports typed results and exception class names, closes its local frame and
rejects repeat invocation. Both joined and actual Minecraft process-exit records
include javaSocket. The console reader requires this result before accepting a
future native title result. No test result has been manufactured as hardware
evidence.

## Validation and preserved components

- `minecraft-socket-native-reference-v3.json`:73 checks executing exact JNI/
  helper statements and unchanged production guarded ioctl adapter with injected
  OS/JNI boundaries. Covers positive/zero/INT_MAX, repeated EINTR, EBADF/EIO,
  negative/unwritten output, nonzero return and both canary corruptions.
- `minecraft-socket-java-reference-v2.json`: real interpreted host sockets and
  five TLS/stream scenarios,35 assertions. No target/native claim.
- `minecraft-socket-session-reference-v1.json`: eight real desktop JNI wrapper
  cases with injected Java outcomes, local-frame and failure/duplicate checks.
- `minecraft-linked-session-1.58.json`: exact final target memory/exit routes,
  unchanged1GB policy, socket adapter calls and4424 preserved registry rows.
- `minecraft-console-reader-reference-1.58.json`:305 typed/negative checks;
  actual host title evidence still rejected as native. Seven filename cases.

All510 VM archive members, the eight-module image, old63 Java payloads, Mesa/
GPU window/input/audio/DNS/crypto components and game bridge/content remain
unchanged from1.57. One extra Java probe payload is added. The existing411+19
target workload runs first, then the35 new socket assertions, then real game
Main. Java remains Zero interpreter mode; JIT/performance/world/Fabric are
unverified. No production trust-store or TLS validation policy changes.

Failed host-test attempts are preserved separately. The first native fixture
omitted its declaration return type; the second incorrectly required at least80
checks despite73 executed assertions. The corrected test requires exactly73.
The first Java fixture incorrectly required the server to receive SSLException
after rejection; TLS1.3 cleanup may instead yield SocketException/TCP reset.
The revised fixture still requires the client SSLHandshakeException and zero
application exchange, and accepts the server's IOException closure outcome.
Production native code was unchanged by those fixture corrections.

## Delivery and next test

Build source: `native/minecraft-socket-v1/build-session.py`; packaging, receiver
and independent full-byte staging: `native/gpu/window-delivery-v158/`.
Completed earlier sources/reports/candidates remain immutable. Source
provenance remains partially qualified due to the documented historical builder
divergence; public binary redistribution and whole-source reproducibility are
not established. Original game/assets stay external, with legitimate demo
arguments and no token/ownership/authentication bypass.

Only after complete package/extraction/import/TLS/lifecycle/source checks,
preservation and full FTP readback should1.58 be offered for manual launch.
The test is automatic, up to15 minutes, with keyboard/mouse connected but no
input exercise. Record actual title visibility separately from home/crash.
Never remotely control the console; leave firmware/accounts/system DNS unchanged.
