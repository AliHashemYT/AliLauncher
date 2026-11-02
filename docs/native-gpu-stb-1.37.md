# Native Java/GPU1.37: address initialization and XML/Log4j regression

Target: base PS4, firmware11.00, native OpenOrbis execution. Minecraft target
remains1.20.1/Java17, eventual Fabric. Native Play remains locked. This is an
automatic private probe, not Minecraft gameplay or a public release binary.

## Evidence driving this change

GPU1.36 returned home normally. Two captured runs,1697925 and1770786, pass
the76 library and35 NIO/fixed-vector crypto assertions and retain working
GPU/input/audio/VM cleanup, but XML fails. Both build/run-specific VM logs
show `UnsatisfiedLinkError: void java.net.InetAddress.init()` first; a later
`XmlRuntimeProbe` invocation fails because InetAddress initialization has
already failed in that VM. The full1.36 receiver rejects the unchanged result
with `XML did not complete`.

See `artifacts/gpu-window-console-1.36-partial.json` and the formal rejection
at `D:/PS4-Java-Builds/gpu-window-console-1.36/run-20261019T023123355529Z/console-receipt.json`.
These records are preserved. A clean exit does not establish full success.

## Implementation

`native/inet-address-v1/build.py` compiles unchanged pinned OpenJDK17 BSD
address initializer units and factory, plus selected unchanged IPv4 resolver
bodies and their required helpers. Source commit:
`4393b4c31a406bdf46aea1c092c1828846a5b962`.

Seven added native entries:

- InetAddress.init, Inet4Address.init, Inet6Address.init
- InetAddressImplFactory.isIPv6Supported
- Inet4AddressImpl.getLocalHostName, lookupAllHostAddr, getHostByAddr

The existing4371 registry rows remain exact; the new table has4378 entries.
The510-member VM, source module image, every Java test JAR, XML fixture,
native GPU/input/audio implementations and NIO implementations remain unchanged.
Only the three native session identity sources are rebuilt, with new package/
build/log identities. `inet-source-patches.json` records those source changes.

The preexisting net initializer uses upstream's explicit DONT_ENABLE_IPV6
branch. IPv6 address objects can be constructed, but IPv6 transport/resolution
is not implemented. IPv4 name operations call the actual SDK musl resolver;
it needs `sceNetGetDnsInfo`, so the final firmware dependency set adds
`libSceNet.prx` to the previous ten modules. No dummy resolver is supplied.
DNS success on PS4 remains unverified. Socket/channel transport, interface
enumeration, reachability, secure entropy and TLS remain unfinished.

## PC verification

`artifacts/inet-address-reference-v1.json` executes all seven actual C native
bodies with real desktop JNI and exact target java.base address class bytes.
Only OS name APIs and small JNI platform-string/error helpers are injected.
It makes no host or target network requests.

Seven separate VM cases cover success, hostname fallback, forward/reverse
failure, native allocation failure, null-host rejection and the actual
initialization-poisoning regression. There are41 direct driver assertions;
the positive case additionally runs the unchanged76 library assertions and
16 XML assertions. The negative case intentionally fails InetAddress.init
and verifies the subsequent XML/Log4j NoClassDefFoundError. The positive case
does not change Log4j properties, remove XML checks or disable verification.
Host unrelated natives and its module graph are still present.

The strict current-session link succeeds with no undefined strong symbols or
duplicate-definition suppression. Actual ELF checks verify4378 JNI mappings,
8756 pointer relocations and the original session order, legacy verifier and
32 real metadata APIs. GPU/input/audio/startup/TLS-layout/semaphore/shutdown
checks are retained. Receipt schema validation rejects887 malformed cases.
No PC result is console proof or an OpenGL conformance/performance result.

## Build and delivery

Completed versioned sources, reports and frozen copies are immutable. Use a
new revision if a change is needed. The scripts below refuse to overwrite
their canonical results; they describe the completed build sequence.

```powershell
python native/inet-address-v1/build.py
python native/inet-address-v1/test.py
python native/inet-address-v1/build-runtime.py
python native/inet-diagnostics-v137/prepare-tools.py
python native/inet-diagnostics-v137/build-session.py
python native/gpu/stb-runtime-v137/test-session-link-v3.py
python native/inet-link-checks-v137/test-verifier-link.py
# Also run the seven test-*.py checks in native/gpu/audio-v137.
python native/gpu/window-delivery-v137/schema-reference.py
python native/gpu/window-delivery-v137/package.py
python native/gpu/window-delivery-v137/stage-xml-v3.py --upload
```

Full staging must rehash the entire recorded source closure, validate package
extraction/SELF/OELF/imports, freeze inputs and verify a full FTP readback before
claiming upload. Metadata-only preflight caches never authorize delivery.
`artifacts/gpu-window-delivery-1.37.json` is authoritative only once created
with transferVerified=true; build/package reports alone do not establish that.

## Console operation and continuation

The user manually installs `/data/pkg/PS4-Java-GPU-Probe-1.37.pkg` and launches
PS4 Java GPU Probe once with keyboard/mouse connected. No typing, clicking,
movement or repeated physical input exercise is requested. It runs automatically
and should return home. Never remotely control the PS4, OBS, browser or controller.
FTP is192.168.1.18:2121, one connection at a time, read/project-package upload only.

After the result, preserve per-run raw records and VM logs before launching an
older probe. Run the current receiver with the actual run ID; add
`--normal-exit-confirmed` only after user confirmation. Success requires all
previous gates plus XML result16, balanced JNI frames, joined worker and actual
VM destruction. Do not clear code92 or synthesize a passing record. Retain
the earlier failed runs even if1.37 later passes. Distinct native run IDs get
distinct logs, but the inherited elapsed-process-time ID can theoretically
collide; it is not a persistent random run UUID.

Remaining major work includes reliable network/TLS/entropy, authenticated
official installation, actual game startup/world/save/reload/Fabric, launcher
integration, JIT/performance, and complete public-release source provenance.
The historical source-builder divergence and dependency licensing limitations
remain explicit; this package is a private fixture, not public binary ready.
