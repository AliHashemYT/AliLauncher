# Separate native GPU prototype

This directory investigates **native base PS4 firmware 11.00 GPU acceleration**
without changing the launcher or its Mesa 25.0.7 OSMesa/softpipe baseline.
Compilation and PC guard tests are not console results.

## Source and license boundaries

`sources.lock.json` pins the public Mesa-PS4 RADV/Zink source and the matching
OpenOrbis 0.5.4 overlay/porting-kit set documented by their maintainer on
2026-09-18. `fetch.py` downloads commit-addressed public source archives into
`D:/PS4-Java-Builds/gpu-sources`, retains their SHA256 receipts and license
bindings, and materializes only source links whose targets stay inside that
cache. No Sony SDK or firmware binary is fetched. The existing OpenOrbis SDK
is read only.

The overlay is MIT except its named BSD-3-Clause header. The kit is MIT except
its GPL-3.0-only linker script. Mesa requires its per-component/SPDX notices.
The overlay's `LICENSING.md` records remaining questions about the public SDK's
component provenance and redistribution; this prototype does not redistribute
that SDK. `host-tools.lock.json` pins the public Khronos glslang 16.6.0 Windows
release by its published SHA256. Host tools are never linked into the PS4
program. Their retained notices remain in the source/tool caches.

## Build

Run from the project root on this Windows workspace:

```powershell
python native/gpu/fetch.py
python native/gpu/fetch-host-tools.py
python native/gpu/build.py
```

For an incomplete native build, keep its objects and continue with:

```powershell
python native/gpu/resume.py --seconds 240
```

The build retains an exact attempt at the upstream Nix-based entry point.
The current machine has WSL but no registered Linux distribution and no Nix.
An independent Windows cross-build therefore uses the **same pinned public
cross template**, LLVM-MinGW, the existing Mesa Python/generator tools, the
matching compiled overlay and an empty target pkg-config directory. No desktop
GPU driver or software renderer can substitute for a missing native library.
This initial equivalent configuration disables shader disk cache/compression;
that is a prototype build choice, not a performance claim.

Two minimal Windows cross-generator corrections are recorded with before/after
hashes: remove WinFlex's Windows-only `--wincompat` output and its C-only
`__STDC_VERSION__` override from the C++ scanner. Scanner generation runs
serially because concurrent WinFlex instances can collide on external-m4
temporary filenames. Compiler jobs can then run in parallel. The driver and
rendering implementations are unchanged.

Every build writes a separate timestamped directory under
`D:/PS4-Java-Builds/gpu-prototype` and reports commands, tool/source hashes,
outputs and concrete failures in `artifacts/gpu-prototype-build.json`.
The first Ninja run is bounded to four minutes and retains partial build
output. A driver archive and fully linked probe are required before packaging;
an object file alone cannot be installed on the console.

## What the probe actually does

`probe.c` creates a Vulkan instance/device and accepts only an AMD integrated
device whose native identity names Liverpool. CPU, desktop, LLVM, llvmpipe,
lavapipe and softpipe identities are rejected. The host build rejects execution
even if supplied properties resemble a PS4. The PC test checks this rejection
policy only.

On the native path it records the three Zink extension prerequisites under
investigation, allocates an optimal RGBA image, compiles the original vertex
and fragment shaders, submits a full-screen red triangle, waits at most two
seconds for its fence, copies the result to a host-visible buffer and verifies
four interior red pixels. The image is deliberately only 64×64 for driver
bring-up. This is an **offscreen Vulkan draw**, not OpenGL or television
presentation. Missing extensions stay visible even if this narrower draw works.

The original GLSL shaders are compiled for Vulkan 1.0 by the pinned Khronos
host compiler using `--spirv-val`. GPU execution remains unverified. If GPU
completion times out, the probe retains in-flight resources instead of freeing
memory still owned by submitted commands or inventing a clean result.

`main.c` saves a startup record and the returned native observations beneath
`/data/ps4java/gpu-probe`. It requests the shell exit through the same public
SystemService API used by the working diagnostic. No package has been uploaded
or remotely launched by this work.

## Next hardware gate

After a complete source build, strict ELF link and import audit, create a
separate package with a bound run ID/hash. A manual run on the **base PS4 at
firmware 11.00** must return a real Liverpool device, successful shader draw,
acknowledged fence, four matching pixel samples and safe cleanup. That evidence
still leaves VideoOut presentation and a genuine Zink/EGL OpenGL 3.2 context to
verify. Only after those gates should this backend join the existing Java/LWJGL
frame test. Minecraft and shader-pack performance require separate measurements.
