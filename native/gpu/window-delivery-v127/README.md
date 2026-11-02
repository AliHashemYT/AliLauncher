# GPU Probe1.27: real VM management

GPU1.26 is held and its installable filename was withdrawn. Its module/library
checks did not enable the VM's JMM backend.1.27 replaces that feature-disabled VM
with a consistent rebuild of all509 VM members, using management/services enabled
throughout. The real JMM_VERSION3 interface is present in the final linked ELF.
The VM's internal image-size gate now matches the exact three-module image too.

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

Normal package extraction, hash binding, immutable source preservation and full
FTP readback are required before delivery. New native VM initialization, GC,
accounting and shutdown remain console gates. Native Play remains locked.
