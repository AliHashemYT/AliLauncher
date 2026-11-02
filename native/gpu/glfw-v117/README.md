# Native GPU GLFW foundation

This separate candidate adapts the pinned upstream GLFW 3.4 implementation
already used by the LWJGL 3.3.1 Java binding. It routes ordinary OpenGL context
creation through real Mesa Orbis EGL and the native-window token proved by GPU
1.16. The static resolver exposes actual linked EGL/OpenGL addresses, maps the
default display request to EGL_PLATFORM_ORBIS_MESA, and refuses desktop,
Vulkan and OSMesa module loading. No upstream source file is patched.

Initial scope is one unshared 1280x720 core OpenGL window. Unsupported sizes,
compatibility contexts, multiple windows and software-context requests fail
explicitly. GLFW's actual EGL implementation handles context TLS, procedure
resolution, buffer swaps and destruction. Physical input adapters remain
separate and have not been replaced.

The reference runs genuine GLFW against supplied EGL/OpenGL responses on PC.
It establishes routing and API behavior, not GPU execution or presentation.
The strict native link uses the actual preserved PS4 GPU driver and JVM layout.
This foundation is not packaged or console verified and does not connect Java
GLFW to the displayed GPU frames yet. Full error/cleanup observation and the
embedded Java session must pass before console delivery. Existing validated
1.16 sources, artifacts and packages remain frozen.
