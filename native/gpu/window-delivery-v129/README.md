# GPU Probe 1.29: net/NIO initialization

GPU 1.28 started and destroyed Java cleanly, but its combined result was
rejected with UnsatisfiedLinkError during management. Later sessions were
skipped. The accepted full baseline remains 1.25, run 2104232.

This candidate supplies seven pinned OpenJDK native initialization bindings:
net OnLoad, IOUtil field/vector-limit/descriptor access and FileChannelImpl
field/page/transfer-limit initialization. Only the VM registry member changes;
508 other enabled VM members, the corrected bootstrap loader map and runtime
image are retained. All 4340 previous bindings remain; the total is 4347.

Actual extracted C bodies execute in five PC JNI cases with explicit injected
OS operations. The console archive uses real POSIX capability probes and the
existing runtime page-size backend. IPv6 is explicitly disabled by the upstream
branch. This does not establish Java socket, DNS, channel I/O, mapping or TLS.

The original 19 management checks, GPU/font/input/audio sessions, strict receiver
and clean shutdown requirements remain. No physical keyboard/mouse exercise is
needed. Fresh actual ELF checks and package extraction bind this candidate.
Immutable 1.28 copies may be reused only after independent rehash; new inputs
are frozen separately. Delivery requires full FTP readback.

The optional per-build class-load log is bounded to 2 MiB and is not per-run
success evidence. Native Play remains locked. No Minecraft, Fabric, performance,
JIT, shader-pack or OpenGL-conformance result is claimed.
