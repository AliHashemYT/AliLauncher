# Native window presentation1.14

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
starts; the JVM then owns its signal setup and separate1.14 fatal-log path.

The window test is native C, preceding genuine Java/LWJGL GPU rendering. It does
not yet connect a Java GLFW window to EGL. Minecraft, sustained performance,
full GL conformance and shader packs remain unverified; Native Play stays locked.

Version1.12 failed before Java startup in two runs. Surface creation returned;
the marker immediately before eglMakeCurrent was the last durable record.
Fault files remained empty despite installation markers, so no instruction
address is known. Version1.14 retains that order and observes driBindContext and
six real Vulkan WSI calls. Actual final-ELF relocations and disassembly establish
interception; PC typed endpoints establish forwarding, not hardware success.
No crash fix is asserted. Native fatal capture is still experimental.

Version1.13 run2133444 reached CreateSwapchainKHR after four successful WSI
queries, then crashed. Version1.14 checks mapped/readable object fields and
executable callbacks in both the WSI and device tables. Offsets come from the
pinned public Mesa target headers/options. Missing or invalid pointers produce
a named preflight failure and skip that driver call. The probe also observes
wsi_swapchain_init, wsi_create_image and VideoOut open/register entry.
Successful preflight does not prove the subsequent driver will work.
