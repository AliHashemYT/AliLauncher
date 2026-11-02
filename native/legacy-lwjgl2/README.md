# Native legacy LWJGL compatibility bridge

This is an isolated Minecraft 1.8.9 adapter. The frozen Minecraft 1.20.1 engine,
its worlds and its LWJGL 3 JNI archives are not edited by these builders.

The game loader defines the LWJGL 2 facade classes in a child loader. Calls into
`org.ps4java.legacy` resolve in the parent loader, whose `org.lwjgl` classes are
the existing LWJGL 3 port. This preserves real native JNI names and avoids
loading Windows/Linux LWJGL 2 libraries or pretending Orbis is Linux.

## Payloads and receipts

- `java-build-v4.json`: parent GLFW/input/fixed-function proof JAR and child
  Display/Keyboard/Mouse/Sys utilities JAR. Public LWJGL 2 method descriptors and
  keyboard constants are checked against the authentic 2.9.4 nightly JAR.
- `platform-build.json`: isolated native GLFW archive, replacing exactly the
  existing platform member. Only an explicitly requested compatibility profile
  changes context selection. Core-profile requests retain the 1.20.1 path.
- `supplement-build-v2.json`: parent STB image codecs/headless image operations
  and OpenAL 3 routing, plus child OpenAL 2 lifecycle facades. The receipt lists
  all nine required image class remaps for the legacy game loader.

The platform source derives from the exact platform archive linked by 2.15,
not an assumed historical implementation. All other archive members are checked
byte for byte. No proprietary Minecraft files are included in these JARs.

## Verification actually performed

- A hidden Windows OpenGL compatibility context executed real matrix-stack,
  alpha-test, textured display-list and VBO/client-array rendering. Five pixel
  readbacks matched. The actual host renderer was an NVIDIA RTX 2070 SUPER;
  this establishes neither Mesa/RADV nor physical PS4 compatibility.
- A child-loaded facade created an actual hidden GLFW window. Key/text pairing,
  legacy scan codes, repeat suppression, release, inverted mouse Y, deltas,
  buttons, wheel units, cursor capture, monotonic time and cleanup were checked
  through the installed GLFW callback objects. This is not physical USB testing.
- The real GLFW C implementation passed core and compatibility EGL attribute
  routing, surface resize, rollback and failed-cleanup ownership tests. EGL
  endpoints in this C fixture are supplied; hardware output is not claimed.
- Genuine STB native PNG encode/decode round-tripped exact ARGB including alpha.
  Scaling, mirrored skin rectangles, source-over composition, shared integer
  raster access, negative scanline stride, malformed data and IO failures passed.
- Genuine OpenAL Soft opened a real context, allocated a sample/source and
  reached `AL_PLAYING` without AL errors through the legacy lifecycle. The host
  null backend was explicitly selected. Audible playback is not claimed.

`LegacyCompatibilityProbe.run()` is ready for an actual native console process.
It fails on an absent compatibility profile or mismatched rendering readback.
The `presentedFrames()` getter counts returns from real `glfwSwapBuffers`; the
existing native VideoOut acknowledgement log remains the physical output proof.

## Intentional limitations

- Only 1280x720, 1600x900 and 1920x1080 console geometries are exposed. A legacy
  854x480 desktop window request is mapped to the actual 720p framebuffer and
  reported as such. There is no desktop window, AWT Canvas or native icon plane.
- Shared GL/OpenCL contexts, OpenGL ES and unsupported framebuffer formats fail
  explicitly. Custom native cursor images are unsupported; cursor capabilities
  report zero. The existing game scanout cursor path is retained.
- Headless image types are RGB and ARGB, matching the actual 1.8.9 client calls.
  PNG writing is supported; unknown writer formats return false. Decoded images
  are bounded to 16M pixels. This is not a replacement for the full Java2D API.
- Audio sample/source operations remain genuine parent OpenAL 3 operations.
  Capture operations are delegated to the real API and may fail where the Orbis
  backend has no capture device. No input or audio capability is fabricated.
- Forge, OptiFine, arbitrary mods, actual PS4 texture rendering and physical
  keyboard/mouse/audio behavior require separate integration/hardware results.

Reproduce using the pinned local dependency cache and JDK 17:

```
python native/legacy-lwjgl2/build_platform.py
python native/legacy-lwjgl2/build_java.py <new-receipt-suffix>
python native/legacy-lwjgl2/build_supplement.py <new-receipt-suffix>
```

Builders refuse to overwrite an existing receipt. Generated outputs live under
`G:/OrbisCraft-Builds/legacy-lwjgl2`. The original LWJGL 2 license and exact
unmodified class bindings accompany the payloads.
