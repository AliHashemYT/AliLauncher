# Native PS4 GPU backend research

Reviewed **2026-10-13**. This is a source review, not a build or console result.
The target remains base PS4 firmware 11.00, Minecraft 1.20.1/Fabric, Java 17 and
desktop OpenGL 3.2. Diagnostics 1.39 continues using Mesa 25.0.7 OSMesa/softpipe
as the correctness baseline. No GPU backend or SDK dependency was changed.

## Recommendation

Investigate **Mesa-PS4 RADV + Zink/EGL first** in a separate, pinned native
prototype. Its current build already combines the Vulkan driver and OpenGL
translation path. Keep **OpenGNM + vulkan-ps4** as the second candidate for a
small native GPU smoke test and independently developed command/shader work.
This ranking is an engineering inference from the reviewed source, not a claim
that either candidate works on our console.

Neither a host ICD run, a desktop PS4 emulator, a Linux PS4 driver, nor another
firmware's triangle establishes native Orbis firmware 11.00 compatibility.

## Candidate 1: Mesa-PS4 RADV + Zink/EGL

Pinned source: [mesa-ps4 `1a59cc147b54e3970814b37313e2f27357672e9d`](https://github.com/orbis-ports/mesa-ps4/tree/1a59cc147b54e3970814b37313e2f27357672e9d).
Its [VERSION](https://github.com/orbis-ports/mesa-ps4/blob/1a59cc147b54e3970814b37313e2f27357672e9d/VERSION)
is 26.3.0-devel, so it is a separate dependency from our existing 25.0.7 baseline.

The [build script](https://github.com/orbis-ports/mesa-ps4/blob/1a59cc147b54e3970814b37313e2f27357672e9d/build-support/orbis/build.sh)
selects AMD Vulkan and Gallium Zink together, and builds EGL/GLES support. It
requires an OpenOrbis sysroot, the matching orbis-compat library/headers,
orbis-porting-kit cross-file/loader arrangement, Nix-provided Mesa build
dependencies, Meson/Ninja and LLVM tools. Its link probe and host-library
isolation checks are useful build safeguards. The source pin predates subsequent
SDK reorganizations; matching dependency revisions must be resolved before a
reproduction attempt rather than mixing latest branches.

The [port README](https://github.com/orbis-ports/mesa-ps4/blob/1a59cc147b54e3970814b37313e2f27357672e9d/build-support/orbis/README.md)
corrects an old statement that presentation was missing: the native VideoOut WSI
has landed, with reported OpenGothic and RetroArch console presentation. The
[WSI source](https://github.com/orbis-ports/mesa-ps4/blob/1a59cc147b54e3970814b37313e2f27357672e9d/src/vulkan/wsi/wsi_orbis.c)
contains separate native and host arms; the native arm registers buffers and
submits VideoOut flips. Host flips alone supply no visible hardware evidence.

The authors' [CTS record](https://github.com/orbis-ports/ps4-mesa-docs/blob/deb190361652acbc3b0ff49fc8edac1820f16842/cts.md)
reports actual Liverpool console draws, a six-test smoke pass and broader runs
with failures/unsupported cases. This is stronger than a successful link but
does not establish complete Vulkan or OpenGL conformance. The reviewed records
do not identify our base firmware 11.00 configuration as a validated target.
The [documentation repository](https://github.com/orbis-ports/ps4-mesa-docs/tree/deb190361652acbc3b0ff49fc8edac1820f16842)
also warns that historical notes can drift from current source.

Potential reuse: the native no-DRM winsys, Liverpool device setup, allocator,
shader compiler, Zink/EGL integration, VideoOut WSI and bounded diagnostic
examples. Our GLFW OSMesa context creation must gain a separate EGL/Orbis path;
changing a renderer name would not make OSMesa's software path GPU accelerated.
Compatibility with our embedded JVM, thread ownership and libc changes remains
unverified. [Mesa's license documentation](https://github.com/orbis-ports/mesa-ps4/blob/1a59cc147b54e3970814b37313e2f27357672e9d/docs/license.rst)
identifies a predominantly MIT codebase with component-specific licenses/SPDX;
the exact linked files still need an audit and notices.

## Candidate 2: OpenGNM + vulkan-ps4

Reviewed pins: [umbrella `2de9fc54ca33b39baa0ace59c6b0059e5de94a63`](https://github.com/PS4-OpenGNM/opengnm-stack/tree/2de9fc54ca33b39baa0ace59c6b0059e5de94a63),
[opengnm `4b295ca54c82c83acf308d1c646a2dfa9ae57350`](https://github.com/PS4-OpenGNM/opengnm/tree/4b295ca54c82c83acf308d1c646a2dfa9ae57350),
[vulkan-ps4 `f4d940b723771b3fe637e8ac0704bb5d6ab19622`](https://github.com/PS4-OpenGNM/vulkan-ps4/tree/f4d940b723771b3fe637e8ac0704bb5d6ab19622),
and [shader compiler `a92a1228ea3a64e4be9f0e61c2a65a5aa7ffed92`](https://github.com/PS4-OpenGNM/opengnm-psbc/tree/a92a1228ea3a64e4be9f0e61c2a65a5aa7ffed92).
The umbrella's submodule revisions differ from some current component heads;
they must not silently be treated as a proven compatible build set.

The [stack README](https://github.com/PS4-OpenGNM/opengnm-stack/blob/2de9fc54ca33b39baa0ace59c6b0059e5de94a63/README.md)
reports native firmware **9.00** validation, including vertex/fragment shader
triangle rendering. It describes GNM command construction, SPIR-V to NIR/ACO
shader compilation and a Vulkan ICD. Required tools include C11/C++17,
Make/CMake, LLVM/LLD, Python/Mako, OpenOrbis and Vulkan/SPIR-V headers. The
project identifies its own components as MIT; vendored components retain their
licenses. No reported result here establishes firmware 11.00, Minecraft, shader
packs or sustained performance.

For our OpenGL target, Vulkan API version alone is insufficient. The reviewed
[device-extension table](https://github.com/PS4-OpenGNM/vulkan-ps4/blob/f4d940b723771b3fe637e8ac0704bb5d6ab19622/src/vk_ps4_entry.c)
does not advertise `VK_EXT_transform_feedback`, `VK_EXT_conditional_rendering`
or `VK_EXT_depth_clip_enable`. These are requirements along Zink's documented
OpenGL 3.0–3.2 path, alongside feature/limit requirements. Thus this pinned ICD
is not an established drop-in Zink/OpenGL 3.2 backend. Advertised features and
hardcoded limits require execution tests, not just enumeration.

Potential reuse: a small native command submission/texture/depth prototype,
public shader compiler and API adapters. A full desktop-GL bridge would still
need the missing Vulkan features, loader/WSI integration and conformance work.
Review file-level provenance and licenses before importing implementations; no
Sony SDK headers, binaries or confidential material belong in this project.

## OpenGL feature gate and next measurable prototype

[Mesa's Zink requirements](https://docs.mesa3d.org/drivers/zink.html) are a
minimum checklist, not proof of correctness: OpenGL 3.2 adds depth clamp,
geometry shaders and geometry/tessellation point-size support plus depth-clip
enable, on top of the lower-version requirements. Check the exact pinned Zink
source and the enumerated console feature set before enabling its context.

The next GPU prototype should be a separate native package with no Java or
Minecraft dependencies:

1. Record firmware/model, source pins, package hash, run ID, renderer/device,
   Vulkan extensions/features and memory limits. Reject a software fallback.
2. Compile vertex/fragment shaders, render a textured indexed cube with depth,
   blend and framebuffer-to-texture passes at 640×360, and verify deterministic
   pixel readbacks and acknowledged VideoOut frames.
3. Repeat resource creation/destruction; test submission failures and safe
   cleanup. Capture CPU/frame timings and GPU completion with explicit timeout
   results. Package size or a triangle's displayed FPS is not a game benchmark.
4. Only after that native gate passes on base firmware 11.00, attach the same
   backend to the existing Java/LWJGL frame test. Keep input and launcher
   services independent, and preserve the softpipe baseline for comparisons.

No builds, dependency installs, package uploads, firmware changes or console
control were performed for this research.
