# Native Zink/EGL validation review

This is a source review for the first GPU OpenGL probe. It is not a console
result, benchmark, OpenGL conformance claim, or evidence that Minecraft runs.
The pinned Mesa-PS4 revision is
`1a59cc147b54e3970814b37313e2f27357672e9d` (26.3.0-devel). The separate
software-reference Mesa 25.0.7 build is not this backend.

## Select the native path explicitly

Use `eglGetPlatformDisplay(EGL_PLATFORM_ORBIS_MESA, EGL_DEFAULT_DISPLAY, NULL)`;
the public platform constant is `0x31E0`. Native display must be NULL and the
Orbis display accepts no attributes. Generic surfaceless EGL follows DRM device
discovery; it is not the intended PS4 route.

`platform_orbis.c` sets both DRM descriptors to -1, fixes the Gallium driver to
`zink`, requires kopper, and supports pbuffer and window surfaces. Pbuffers stay
off the swapchain path and do not establish TV presentation. A native window
surface uses the public nonzero token convention and a different WSI/VideoOut
gate; do not count pbuffer readback as a flip.

Before the first EGL/Zink call, set and verify process-local
`LIBGL_ALWAYS_SOFTWARE=0`, `D3D_ALWAYS_SOFTWARE=0`, and
`LIBGL_KOPPER_DISABLE=0`. Remove and verify absence of
`MESA_GL_VERSION_OVERRIDE`, `MESA_GLSL_VERSION_OVERRIDE`,
`MESA_GLES_VERSION_OVERRIDE`, `MESA_EXTENSION_OVERRIDE`, and
`ZINK_USE_LAVAPIPE`. The first two software options select a CPU Vulkan device;
the obsolete lavapipe option makes screen creation fail even if its value is
`0`. Do not force advertised GL or GLSL versions to make a context pass.

The Orbis EGL device-query label is software because discovery is DRM-only,
although the rendering route is native RADV. That label is not a GPU evidence
gate. The Orbis Zink source resolves Vulkan directly through the statically
linked `vk_icdGetInstanceProcAddr` and obtains device dispatch after instance
creation. Bind the native EGL/Gallium/RADV archives and public loader to the
tested package; reject desktop, software, or alternate ICD/provider inputs.

## Record identity, then prove behavior

The pinned Zink renderer is formatted as
`zink Vulkan <major>.<minor>(<Vk deviceName> (<driver-ID suffix>))`.
Require a bounded, nonempty renderer with this prefix, Liverpool identity, and
`MESA_RADV`; reject llvmpipe, lavapipe, softpipe, swrast, software, and foreign
hardware case-insensitively. Record the complete bounded vendor, renderer,
version, and GLSL strings for diagnosis. Strings alone do not prove execution.

Where the probe can collect Vulkan properties independently, require one
matching integrated AMD device (vendor `0x1002`, device `0x9920`) and record its
UUID/driver identity. A separate successful Vulkan probe is useful preceding
evidence, but does not by itself identify a later EGL context.

Request desktop OpenGL core 3.2 explicitly, then query actual major/minor,
core-profile mask, current-context identity, and error state. OpenGL ES or a
compatibility context must fail this target. Require all used GL entry points
before allocating resources.

Use GLSL 150 vertex/fragment shaders, checked compile and link status, a VAO,
VBO/EBO indexed quad, a 2x2 RGBA texture, and a complete RGBA8 color FBO with a
depth attachment. Disable dithering, blending, framebuffer sRGB, and MSAA for
deterministic nearest-filtered color checks. Draw far background, then a nearer
textured quad, then a farther solid quad last. Four interior quadrant samples
must match the texture rather than the clear/far colors. Coordinates are in
OpenGL's bottom-left origin, away from triangle and texel boundaries.

Change the texture and draw again with a different pattern. This distinguishes
actual updates from clear-only or stale readback. Clear to a color absent from
both patterns. Check errors per phase, bounded completion, protected readback
buffers, resource deletion, `eglMakeCurrent` detachment, context/surface
destruction, and termination. If work may still be in flight after a timeout,
do not claim cleanup or free memory still referenced by GPU work.

## Source feature expectations are not runtime proof

`zink_device_info.py` marks maintenance1, maintenance5, create_renderpass2,
dynamic_rendering, and descriptor_update_template as required. Screen creation
also rejects absent robustness2 `nullDescriptor` and absent timeline semaphore
support. The old three-extension Vulkan probe mask does not cover these gates.

The pinned RADV source advertises these extensions/features, timeline emulation,
scalar block layout, geometry shaders, depth clamp, and the baseline GL core
features. Read actual device features/extensions/formats before treating them
as available; successful simple Vulkan drawing does not exercise them all.

The pinned `VP_ZINK_gl32_baseline` profile is broader than screen creation. It
includes 2.1/3.0/3.1 requirements, sampler limit >=16, conditional rendering,
transform feedback, D32_SFLOAT_S8_UINT depth-attachment support, depth clip,
geometry shaders, and alternative scalar/timeline and line-rasterization
capability groups. Preserve those alternatives; flattening them into a list
that requires every alternative is incorrect.

There is a specific research discrepancy: that profile includes
`VK_EXT_border_color_swizzle`, while RADV advertises it only for `gfx_level >=
GFX10`; Liverpool is an older family. Zink has texture-border swizzle quirks,
so this is not proof that basic GLSL/texture/FBO rendering will fail. It means a
successful small scene must not be described as full profile compliance or
general OpenGL conformance. Keep the discrepancy explicit for later border
color/legacy texture tests.

## Useful negative cases

- Missing/wrong platform, display, config, API, profile, entry point, context,
  or strings; software and foreign renderer identities; version overrides.
- EGL/API failure despite plausible strings; GL errors despite matching pixels;
  compile/link failure; incomplete FBO; no depth attachment; wrong dimensions.
- All-clear, all-one-color, swapped red/blue, wrong quadrant orientation,
  correct first frame but stale second frame, missing far-depth rejection.
- Truncated pixel data, invalid component values, changed guards, timeout,
  incomplete cleanup, run/package/archive mismatch, duplicate/stale receipt.

Inject these into the actual probe's PC endpoints or receipt validator and keep
injected acceptance separate from actual console execution. One automatic
console run can check the scene without repeating the user's keyboard/mouse
exercise.

Official reference documentation: [Mesa Zink](https://docs.mesa3d.org/drivers/zink.html)
and [Mesa EGL](https://docs.mesa3d.org/egl.html). The pinned source reviewed here
is authoritative for this experimental build; published latest documentation
may describe a different version.
