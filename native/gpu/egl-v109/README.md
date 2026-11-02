# Native Orbis EGL/Zink probe

1.09 retains every real RADV/common/WSI entrypoint definition referenced by
Mesa's weak dispatch tables. The ordinary archive group used by1.08 omitted
implementations present in the working1.07 whole-archive build, including
`vk_common_GetPhysicalDeviceProperties2`. Explicit undefined-symbol roots keep
those real objects while allowing normal selection of shared utility objects;
there is no duplicate-definition suppression or altered driver archive.

GPU1.09 is a separate C application compiled with public OpenOrbis interfaces.
It reuses the unchanged GPU1.07 native Vulkan probe, checked GNM provider,
submission wrappers and fatal context decoder. Their exact compiled objects
and source bindings are recorded. The fatal callback keeps format version1.07;
the new application passes its current build/run identity to that callback.

The Vulkan precheck verifies the native AMD Liverpool device and real draw
readback before calling the genuine native Orbis EGL implementation. EGL is
requested explicitly through `EGL_PLATFORM_ORBIS_MESA` (0x31e0), with a640×360
OpenGL3.2 core pbuffer. Current context, display, draw/read surfaces and queried
surface dimensions must match. There is no generic DRM/surfaceless or software
fallback.

Typed OpenGL addresses come from `eglGetProcAddress`. GLSL150 vertex/fragment
shaders, indexed VAO/VBO/EBO geometry, two changing2×2 textures and an RGBA8
color/depth framebuffer produce two four-pixel reference patterns. A farther
solid quad drawn last tests depth rejection. GPU fences, error queries,
readback canaries and resource cleanup must all pass. Timed-out GPU resources
are retained rather than freed while in flight.

`build.py` compiles and strictly links the candidate against unchanged native
RADV, EGL, Gallium, glapi and Expat archives. It records the actual include
closure, command arguments, stack usage, import providers, hashes and new
compiled identity. It does not package, contact or execute on the console.

The application logs only to its own `/data/ps4java/gpu-probe/v109-N-*` files
and requests a normal return home automatically. SystemService initialization
precedes even failed log opens; a returned exit request never falls through
the previously failing CRT exit path.

Console OpenGL execution remains unverified until the saved result is read.
A successful scene would prove the operations tested, not full OpenGL
conformance, TV presentation, Java GPU integration, shader packs, Minecraft or
performance. See `../egl-validation/README.md` for the source feature review
and known border-color profile discrepancy.
