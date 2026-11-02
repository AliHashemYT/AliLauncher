# Native window presentation1.12

The source-bound Java/GPU1.10 session passed three retrieved console runs. This
next candidate exercises the native window before starting the Java offscreen test.
It exercises the native
Mesa Orbis EGL window path at1280×720. Real GLSL150 indexed draws render four
rotating2×2 color patterns. Guarded samples and GPU fences precede each swap.
The existing WSI owns the VideoOut handle and scanout buffers.

Five link-time observation wrappers transparently forward the real firmware
open, register, submit, status and close calls. A successful EGL swap alone does
not establish presentation. Each frame must reach a real successful flip and a
matching acknowledged flip ID with no pending ownership. Successful teardown
requires equal open/close counts. A single rejected direct-buffer registration
may use the pinned driver's registered-copy fallback; that rejected call is
retained rather than erased. GPU rendering remains native in either scanout
storage path. No zero-copy or frame-rate claim is made.

For this correctness test, `ORBIS_EGL_MODE=1280x720` and
`ORBIS_WSI_NO_DEFER=1` are set before WSI's policy caching. This avoids the
default one-frame deferral obscuring the identity of each displayed test frame.
Diagnostic knobs that suppress or poison presentation are rejected. The native
window token1 follows the pinned public Mesa platform contract; it is not a
Sony SDK object. No proprietary SDK or firmware binary is redistributed.

On an unfinished GPU fence or pending flip, context/scanout ownership is retained
for process shutdown rather than freeing in-flight objects. Failed cleanup
steps do not report success. Real return codes, source/package hashes and
per-run records accompany the candidate. Owned native fatal capture records the
pre-JVM phase. Prior signal actions must be restored and checked before the JVM
starts; the JVM then owns its signal setup and separate1.12 fatal-log path.

The window test is native C, preceding genuine Java/LWJGL GPU rendering. It does
not yet connect a Java GLFW window to EGL. Minecraft, sustained performance,
full GL conformance and shader packs remain unverified; Native Play stays locked.

Version1.11 completed Java rendering and shutdown, then crashed during window
setup. Its last durable marker precedes surface creation; the exact faulting
call remains unknown. Version1.12 changes phase order and adds markers around
surface creation, make-current, API resolution, renderer queries and shaders.
This isolates lifecycle influences; it does not assert that the crash is fixed.
