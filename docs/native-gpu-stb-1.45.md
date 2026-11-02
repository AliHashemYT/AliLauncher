# GPU 1.45 candidate: official client entry validation

This candidate preserves GPU 1.44's VM, seven-module source image, 4424 JNI
bindings, graphics/input/audio and 304 selected Java assertions plus management.
It adds an eight-check fixture invoking the unchanged official 1.20.1 client
inside an isolated URL loader. The exact client is kept separately under
/data/ps4java/runtime-validation and checked by size and SHA-256 in native and
Java code. It is not included in the source repository or diagnostic PKG.

The fixture only passes `--help`, supplies no credentials, and requires the
client to reject exactly its absent accessToken/version options. It verifies
class origin, method signature and URL-loader closure. This does not start a
world or bypass authentication. Native Play remains locked.

The heap ceiling rises from the diagnostic 32 MiB to 128 MiB because the earlier
PC entry attempt exhausted 32 MiB during signed-JAR/ICU loading. This value is
not a sufficient-memory or performance claim for the game. The worker deadline
remains 120 seconds; the existing signal/worker/VM teardown policy is retained.

PC checks use the target source-built jmods to compile the fixture, actual
production JNI bodies, and an actual official-client entry attempt on Windows
Java17 with the source ZIP/desktop classes patched. Negative cases reject absent,
wrong-size and shadowing clients, wrong return count, thrown exception and a
missing probe. Error messages are excluded from the native summary. Console
results must be recorded separately after a verified delivery and manual run.

The runtime remains HotSpot Zero without C1/C2 JIT. DNS/TLS, secure entropy,
authenticated game startup/world/Fabric and game performance remain unverified.
Existing dependency-license and historical source-provenance limitations remain.
