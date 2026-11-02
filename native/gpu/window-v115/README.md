# Explicit VideoOut service startup 1.15

Version 1.14 run 1811807 passed all WSI/device preflight checks, swapchain
initialization and four native image allocations. Its last durable marker was
immediately before VideoOut open. The later marker also followed observer
bookkeeping, so neither the exact crashing instruction nor its cause is known.
The fault file was empty. The original package, trace and receipt are preserved.

A comparison with the frozen, working Diagnostics 1.41 executable found a
concrete difference: that program explicitly loads the public OpenOrbis
VideoOut service (0x80000022) before opening video. The GPU probe loaded only
SystemService. The linked import NID, provider, wrapper forwarding and argument
audit did not identify an import or calling-convention defect.

Candidate 1.15 loads VideoOut on main before creating the native worker, records
the before/after result and stops if initialization fails. The existing VideoOut
arguments, worker order, driver archives and Java fixture are unchanged. A raw
return marker now precedes observer mutex/statistics work. This is a targeted
candidate correction; console success and crash causality remain unverified.

PC checks compile the actual initialization helper against the public SDK,
exercise success and three failure results, verify real observer forwarding
and marker order, and reject missing/failed/reordered startup evidence.
Unchanged WSI guard and dispatch endpoint checks are reused only after comparing
the actual source text; current executable interception is checked separately.
The package contains dependency sources, licenses and exact build receipts.
Delivery freezes inputs and verifies the entire uploaded package by readback.

Install `/data/pkg/PS4-Java-GPU-Probe-1.15.pkg` manually and launch once.
The intended result is four changing color-quadrant frames, then the Java
offscreen interval and automatic return home. No keyboard/mouse exercise is
needed. Keep FTP enabled for saved evidence; no console input is automated.

Java 17/LWJGL native GPU offscreen rendering remains verified by 1.10. Native
window presentation, Java GLFW handoff, Java/OpenAL audibility, Minecraft/Fabric
gameplay, shaders and sustained performance remain pending. The user confirmed
one startup beep in Diagnostics 1.41; that is a qualified version-level report.
The target remains base PS4 FW 11.00 / Minecraft 1.20.1 / Fabric. Native Play
remains locked. The pinned GPU dependency source-build qualification remains
`partial_historical_builder_divergence`; a reproducible clean rebuild is not
claimed.

The native window uses EGL_PLATFORM_ORBIS_MESA with native token 1, ORBIS_EGL_MODE=1280x720 and ORBIS_WSI_NO_DEFER=1. Guarded framebuffer samples and real matching VideoOut flip acknowledgments are required for every frame. A pending fence/flip retains ownership for process shutdown. No software fallback is enabled.
