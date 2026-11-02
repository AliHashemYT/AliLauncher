# LWJGL 3.3.1 STB milestone

This directory builds the complete generated STB JNI surface from LWJGL commit
`ad602750ad87939276d1889b28a757061e90715b`. All eleven generated C sources remain
unchanged. The resulting Orbis archive contains 215 generated JNI exports and
the project's `JNI_OnLoad_lwjgl_stb` alias, which negotiates JNI 1.8.

STB's configurable allocator variables use compile-time names beginning with
`ps4java_stb_`. This keeps their state separate from the statically linked LWJGL
core allocator. The generated `LibSTB.setupMalloc` implementation still receives
the actual allocator function pointers. Orbis compilation additionally includes
`string.h`, because upstream DXT otherwise relies on desktop headers to declare
`memcpy`. No generated implementation is copied or rewritten.

The source-built Java module includes all 37 generated Java sources. Its only
source change uses the raw `lwjgl_stb` library name on Orbis. A separate core JAR
adds that name to the existing Orbis allowlist; every other baseline core entry
remains byte-for-byte identical. The new same-VM bootstrap updates the core JAR
hashes used by both the original core and OpenGL probes, preserves the GLFW and
frame workers, and appends STB before JVM destruction.

Run the following from the workspace root, using the existing pinned dependency
tree and LLVM-MinGW/JDK runtimes:

```powershell
python native/lwjgl/stb/build-native.py
python native/lwjgl/stb/build-java.py
python native/lwjgl/stb/test-java.py
# The root integration builds artifacts/openjdk-zero-stb-candidate.json next.
python native/lwjgl/stb/build-runner.py
python native/lwjgl/stb/test-runner.py
```

`Ps4JavaSTBSession.run` executes on a joined Java worker and returns mask 255 when
all eight groups complete:

| Bit | Actual test |
| --- | --- |
| 1 | Probe/API/core JAR origins and PNG metadata |
| 2 | Exact RGBA pixels and guarded output integers |
| 4 | RGB conversion with original channel metadata |
| 8 | Native PNG encoding through a real Java/libffi callback, then decoding |
| 16 | Malformed images and truncated PNG rejection |
| 32 | Constant-color native upsampling with output canaries |
| 64 | Rectangle packing without overlap and invalid font-header rejection |
| 128 | Repeated decoding and explicit image, buffer, struct, and callback cleanup |

The fixture PNG contains four project-generated pixels, not Minecraft assets.
The desktop tests use the source-built STB DLL and Java API. The native Orbis
archive is strictly linked against the actual core/libffi and public OpenOrbis
libraries. Desktop results do not establish console execution or gameplay.
Truetype glyph rendering, Vorbis playback, OpenAL output, and Minecraft startup
are outside this image milestone even though their generated STB bindings are
compiled.

LWJGL uses its BSD 3-clause license. Each bundled STB source offers MIT and
public-domain alternatives; this build selects MIT and packages every source's
license block alongside LWJGL's notice inside the Java module JAR. The pinned
upstream source files also retain their original notices.
