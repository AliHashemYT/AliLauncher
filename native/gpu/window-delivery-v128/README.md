# GPU Probe1.28: corrected bootstrap module map

The accepted combined baseline remains GPU1.25. GPU1.27 exposed a startup error:
the generated loader map assigned java.management to the application loader,
whose definition of java.* packages is rejected during VM initialization.
1.28 uses a source-built map assigning java.base, java.management and
jdk.unsupported to the bootstrap loader. Two independent image builds and host
startup tests bind that correction; all479 source-built management classes
and the unchanged management JNI fixture remain.

The v8 VM archive retains508 enabled members by hash and recompiles only the
exact image-size gate. All509 members retain the consistent management/services
profile from1.27, and the real JMM_VERSION3 interface remains in the final ELF.

The optional native-memory-tracking diagnostic is registered only when NMT is
built. Thread CPU timing remains explicitly unsupported (-1). The undeclared BSD
attach peer-identity API fails closed with ENOTSUP, and the actual Java startup
options explicitly disable JVM attach. Neither optional service is advertised
as working.

The unchanged19-check management fixture runs before the accepted GPU/font/USB
polling/OpenAL tests. No physical keyboard/mouse exercise is needed. Original
JNI session success/failure cases remain bound to identical C++ source and JAR;
the new compiled executable receives fresh JNI table, lifecycle, TLS/import and
graphics/audio routing checks. All4340 bindings remain.

The actual bootstrap adds a per-build class-load log under the project evidence
folder. The collector retrieves it twice with a2MiB cap and requires stable
bytes before retaining it. This optional log has build identity only and may
be replaced by a repeated launch of the same package; it cannot establish a
per-run success result. Strict trace, summary, fault and driver checks remain.

Normal package extraction, hash binding, immutable source preservation and full
FTP readback are required before delivery. Native startup, counters, GPU/input,
audio and destruction still require a new console run. Native Play stays locked.
