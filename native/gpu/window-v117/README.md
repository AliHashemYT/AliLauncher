# Native GLFW GPU window candidate 1.17

GPU 1.16 run 2359124 passed the complete native 1280x720 four-frame display
test, with matching flip acknowledgments, guarded GPU readbacks, handle closure
and resource cleanup. Java17/LWJGL then returned GL511, destroyed the JVM and
returned home normally. Its package, source, raw records and success receipt
remain frozen. This verifies a native window followed by Java offscreen GPU
rendering, rather than Java GLFW window handoff or Minecraft gameplay.

Candidate 1.17 replaces the window's direct EGL setup with genuine pinned
upstream GLFW3.4, which exports the117 functions required by the existing
LWJGL3.3.1 Java ABI. A static resolver supplies real linked Mesa EGL/OpenGL
entrypoints, maps default display requests to EGL_PLATFORM_ORBIS_MESA and uses
the native token1 verified by1.16. Upstream GLFW sources are unchanged.
The initial backend supports one unshared fixed1280x720 core OpenGL window;
unsupported sizes, compatibility contexts and software requests fail explicitly.
Physical keyboard/mouse and gamepad adapters remain separate and unchanged.

Genuine GLFW clears and swaps an initial black frame while checking context
attributes. That real frame is retained as an additional submission and
acknowledgment. The four changing, sampled patterns follow it, so complete
success requires five real flips, four guarded pattern readbacks, GLFW/EGL
cleanup and the unchanged Java offscreen test. Initialization-frame markers
and malformed-result checks prevent erasing or inventing that initial swap.
Submission and acknowledgment share the two-second bound established by1.16.

PC references execute real GLFW with supplied EGL/GL endpoints. They verify
native display routing, current-context TLS, four forwarded swaps, fixed-size
behavior, rejection of multiple/software windows, creation rollback, recovery
and reinitialization. Failed early context cleanup and failed normal context
destruction are separately tested and quarantine the backend until process
shutdown. No PC reference claims actual GPU rendering. The native archive and
combined GPU/JVM executable are strictly linked with all real117 GLFW ABI
functions,4050 JNI bindings and602 retained GPU entrypoints. Complete GLFW
sources and its zlib/libpng-style license accompany the dependency sources.
The separate foundation README records its earlier PC-only build scope;
this versioned candidate adds the native console execution harness.

Install `/data/pkg/PS4-Java-GPU-Probe-1.17.pkg` manually and launch once.
The intended result is a brief black initialization frame, four changing
quadrant patterns, the Java offscreen interval and automatic return home.
Keep FTP enabled for saved evidence. No keyboard/mouse exercise or console
input automation is needed. This test is still native GLFW followed by Java
OpenGL; actual Java GLFW calls and input integration with the GPU remain a
separate, unverified step. Minecraft/Fabric, shader packs and sustained
performance remain unverified. Native Play remains locked, with the target
unchanged: base PS4 FW11.00 / Minecraft1.20.1 / Fabric / Java17.
