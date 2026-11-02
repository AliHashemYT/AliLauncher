# GPU-backed OpenGL bring-up

The base PS4 firmware11.00 target remains Minecraft Java1.20.1 with Fabric,
Java17 and LWJGL3.3.1. The verified software OpenGL backend stays a reference.
It is not relabeled as GPU acceleration.

GPU1.07 completed two real native RADV offscreen draw/readback runs on the
user's console. GNM entry points were resolved from a checked firmware module,
actual cache flush/submission calls returned, fences completed, expected red
pixels were read back, cleanup completed and the user confirmed return home.
That evidence is preserved in `artifacts/gpu-console-1.07-success.json`.

The next separate application, GPU1.08, tests the native Orbis EGL platform
with Zink. It uses the unchanged source-built native archives and checked
GPU1.07 GNM provider. A native Vulkan precheck runs before EGL. The OpenGL test
requests a640×360 core3.2 pbuffer and framebuffer, compiles GLSL150 shaders,
uploads indexed vertex data and textures, and verifies two changing pixel
patterns after depth-tested draws. Guards and GPU fences check the readback
and completion paths. The application rejects software and version overrides.

Logs carry a new build/run identity and both RADV and EGL archive hashes. The
reused fatal callback's format version remains1.07 explicitly; it does not
pretend to be a newly compiled1.08 callback. Packaging verifies SELF/OELF/TLS,
native import providers/NIDs, package cryptography, SFO identity and all
extracted payloads before freezing and full FTP readback.

A normal return home only confirms the observed exit. A graphics pass also
requires the saved result's native device, actual submission, core context,
shader, texture, depth, framebuffer, guarded readback and cleanup evidence.
The console test remains pending until those records are retrieved.

This sample does not establish OpenGL conformance: the source review identifies
a border-color feature discrepancy in the Liverpool profile. Successful basic
rendering would establish the operations exercised by these scenes. It would
not establish every OpenGL3.2 feature, presentation, Java GPU rendering,
Minecraft startup, shader-pack compatibility or sustained performance.
Native Play remains locked while the runtime/game gates are incomplete.

Two retrieved1.08 runs crashed during the preceding Vulkan device enumeration,
before any EGL call. Both saved SIGSEGV records, but the bounded register
decoder rejected their context with native `EPROTO`92, so no crash PC is
claimed. The original receiver incorrectly used host `EPROTO`71; that frozen
receiver is preserved and the later validator recognizes the public native
errno value. Raw files and validation are in
`artifacts/gpu-egl-console-1.08-crashes.json`.

An independent comparison of the real linked executables found that1.08's
ordinary archive group omitted Vulkan implementations retained by1.07's
whole-archive link. Mesa declares these dispatch-table references weakly, which
does not extract implementation objects from a static archive. The1.09 link
explicitly retains602 actual RADV/common/WSI entrypoint definitions, including
`vk_common_GetPhysicalDeviceProperties2`, while retaining ordinary resolution
of shared utility objects. Every required definition is checked after linking;
no driver archive or duplicate-definition policy is changed. The comparison
is saved in `artifacts/gpu-egl-entrypoint-retention-reference-1.09.json`.
This corrects a concrete link omission; its console effect remains unverified
until1.09 is run.

## Verified1.09 console result

Both1.09 runs (`1622072`, `2036339`) completed the native RADV precheck and
genuine Orbis Zink/EGL initialization. Each requested core3.2 context reported
OpenGL4.6 core / GLSL4.60 with the Liverpool RADV renderer. Both compiled
GLSL150 shaders, drew indexed textured/depth scenes at640×360, completed GPU
fences, matched both changing four-pixel patterns with intact canaries, cleaned
up and requested normal exit. The user confirmed return home. Real GNM
forwarding markers were required within each OpenGL scene's fence/readback
interval, independently of the preceding Vulkan precheck.

`artifacts/gpu-egl-console-1.09-success.json` binds the two receipts and raw
files to the frozen package/delivery. This establishes the exercised native
GPU OpenGL operations. The reported4.6 version does not establish complete
4.6 conformance, the broader Zink profile or shader packs. The next gates are
Java/LWJGL GPU integration and actual VideoOut presentation, followed by game
startup, world/Fabric compatibility and sustained performance.

Source review: `native/gpu/egl-validation/README.md`. Build and delivery:
`native/gpu/egl/` and `native/gpu/egl-delivery/README.md`.
