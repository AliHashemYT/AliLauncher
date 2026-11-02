# GPU 1.29: net/NIO initialization

The accepted combined console baseline remains GPU 1.25, run 2104232.
GPU 1.28 run 2182790 started and destroyed Java normally and the user confirmed
return to the home screen. Its combined receipt was rejected: management
returned UnsatisfiedLinkError before later window/font/input/audio sessions.
The optional build-level class log reaches IOUtil and FileChannelImpl through
the management buffer-pool query. The exact missing method message was not
captured, so the inferred dependency is distinguished from the observed error.

This candidate adds seven exact native bindings from pinned BSD OpenJDK 17:
net library initialization, IOUtil field initialization/vector limit and
descriptor access, and FileChannelImpl field/page initialization and transfer
limit. Upstream function bodies are preserved. The page query uses the existing
PS4 runtime backend, with invalid sizes rejected. IPv6 is explicitly disabled
using the upstream branch; this is a port configuration, not a console claim.

The native archive compiles for OpenOrbis. Five PC cases execute the actual C
bodies with real host JNI field access and injected OS operations, covering
supported/unsupported socket capabilities, reuseport failure, vector fallback,
invalid page sizes and rejected JNI version. Those tests do not establish
console networking, Java sockets, DNS, file-channel I/O, mapping or TLS.

Only the VM registry member is recompiled. The remaining 508 enabled VM members
and corrected three-module runtime image remain identical to 1.28. All 4,340
previous bindings are retained, with seven additions for a total of 4,347.
The real management interface, disabled attach mechanism and unsupported thread
CPU timing remain. The unchanged 19 management checks run before the original
GPU/window, PNG/font, automatic input polling, audio and destruction checks.
No physical keyboard/mouse exercise is needed.

Fresh actual ELF table/relocation, lifecycle, TLS, import and routing checks,
receiver rejection cases, package extraction, immutable input preservation and
full FTP readback are required. A normal exit alone is not a passing combined
result. Console validation is pending. Native Play remains locked; no Minecraft
startup, world, Fabric, shader pack or performance result is claimed.
