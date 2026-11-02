# Desktop development runtime

Run these commands in Windows PowerShell from the project directory:

```powershell
./scripts/bootstrap-desktop.ps1 -WithMesa
./scripts/build-desktop.ps1
./scripts/run-probes.ps1
./build/ps4java-launcher.exe
```

All dependencies are unpacked into `.deps`; no installation, registry changes, or permanent environment changes are made. Archives are SHA-256 checked before extraction. Pinned dependencies are LLVM MinGW 20250709/UCRT (Clang 20.1.8), CMake 3.31.8, Ninja 1.13.1, Temurin OpenJDK 17.0.16+8, and the Mesa 25.0.7 Windows MSVC redistributable from mesa-dist-win. The Mesa archive needs 7zr 26.03 because Windows tar lacks LZMA support. Its executable hash is pinned; if upstream replaces it, bootstrap fails until the pin is explicitly reviewed and updated.

The desktop launcher locates the project-local JDK relative to its executable. Its runtime report includes actual `java -version` output and separately reads the generated probe reports. The Java test exercises records, threading, heap/GC, clocks, files, loopback sockets, zlib, exceptions, direct JNI buffers, and native library loading. The embedding test invokes `JNI_CreateJavaVM` and the same suite. The graphics probe requests an OpenGL 3.2 core context and uses OSMesa/softpipe for real GLSL 1.50 shaders, texture sampling, depth rejection, and framebuffer pixel readback at 640×360. It writes a PPM image and measurements of two triangles, which are not Minecraft performance estimates.

Desktop test launch uses a Java subprocess, waits until it exits, and keeps the caller's profile lock for that entire lifetime. Desktop natives and authenticated Minecraft ownership are required by the service layer. The runtime never records JVM arguments; known access tokens are removed from redirected output before `logs/desktop-launcher.log` is written. Windows process inspection can still see arguments, as with standard desktop Minecraft launchers. `_JAVA_OPTIONS`, `JAVA_TOOL_OPTIONS`, and `JDK_JAVA_OPTIONS` are removed from child environments so profile memory settings control the JVM.

The runtime report always marks native PS4 gameplay disabled. Windows Java, JNI, and Mesa results provide reference evidence for the ports; they do not establish a PS4 JVM, PS4 OpenGL, native LWJGL, controller/audio integration, or console gameplay. The actual console gates and diagnostic package are documented separately.

Primary upstreams: [LLVM MinGW](https://github.com/mstorsjo/llvm-mingw), [CMake](https://github.com/Kitware/CMake), [Ninja](https://github.com/ninja-build/ninja), [Temurin 17](https://github.com/adoptium/temurin17-binaries), [Mesa Windows redistributable](https://github.com/pal1000/mesa-dist-win/releases/tag/25.0.7), and [OSMesa contract](https://gitlab.freedesktop.org/mesa/mesa/-/blob/mesa-25.0.7/include/GL/osmesa.h).
