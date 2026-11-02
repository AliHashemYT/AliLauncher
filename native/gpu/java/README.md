# Java GPU integration candidate

`opengl_bridge.c` provides the same six genuine JNI names used by the verified
LWJGL3.3.1 Java OpenGL probe, using the native Orbis Zink/EGL backend instead of
the separate software OSMesa reference. It requests and checks a real core3.2
640×360 context, current ownership, renderer and API versions, and returns real
EGL-resolved OpenGL addresses. JNI1.8 initialization, bounded direct-buffer
names, wrong-handle rejection and sequential resource cleanup are explicit.

Partial cleanup retains ownership and blocks another context; it does not
report successful destruction. No firmware module, software-renderer fallback
or GL version override is introduced. Context resources are private to the
calling thread. The existing Java probe reads GL pixels explicitly; the input
direct buffer establishes its expected size but is not an OSMesa backing store.

`build-bridge.py` compiles this adapter with the real JNI/EGL headers and
strictly links it with the source-bound GPU1.09 stack and602 retained native
entrypoints. This is a build gate, not Java execution. No PKG is created or
uploaded. The full embedded VM must still link and run the actual Java probe;
GLFW, VideoOut presentation and Minecraft integration are separate follow-ups.
The established runtime, software reference and console packages remain intact.
