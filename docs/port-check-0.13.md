# Port Check 0.13 â€” Java-owned Vulkan drawing candidate

AliLauncher â€” created and maintained by AliHashemYT.

**Physical PS4 result: FAILED. No visible triangle or demonstration.**
Two matching console runs stopped at `AssertionError: real WSI extent`, then
shut down the JVM and requested Home after 3.84 and 4.00 seconds. Installed SFO
confirms0.13; no frames were presented. [Physical evidence](evidence/port-check-0.13-physical.json).
This is not Minecraft or a PS4 performance result. Native compilation and strict linking have passed;
the final package passed extraction/hash checks and complete FTP readback.
PC fault checks passed. Physical execution failed as recorded above.

## What changed from 0.12

The preserved 0.12 physical result includes 717 submitted frames, 717 actual
VideoOut acknowledgments and clean JVM/native shutdown for its selected tests.
That build created the SDL window and Vulkan instance from Java, then used a
native helper for the final drawing loop. See
[the separate physical report](port-check-0.12.md).

0.13 moves the device, swapchain, render pass, SPIR-V shader pipeline, vertex
buffer, command recording, triangle draws, queue submission, presentation and
resource destruction into the genuine LWJGL 3.4.3 Java/JNI path. It targets the
existing direct Mesa/RADV PS4 Vulkan implementation, without OpenGL/Zink in this
diagnostic. The native observer prepares the PS4 environment and records real
VideoOut flip acknowledgments; it does not secretly render the triangle.

Presentation semaphores are allocated per swapchain image. An image must be
reacquired before its presentation semaphore is reused; a rendering fence alone
does not prove that a presentation semaphore wait has retired. Acquisition,
command and presentation work are tracked separately. If completion is uncertain,
resource destruction is deferred to process termination rather than freeing
memory that the GPU may still own. A cleanup/observer failure is attached as a
secondary exception instead of replacing the first startup/rendering exception.

The original AliLauncher shaders are compiled and validated by the pinned host
Khronos glslang tool, then embedded as SPIR-V words. **This does not port ShaderC
to PS4 or prove runtime GLSL compilation.**

## Evidence available before the physical test

| Check | Current result | Limit |
|---|---|---|
| Native Java 25/C1/LWJGL/SDL/RADV integration build | Orbis compilation and strict link passed | Native execution not yet tested for 0.13 |
| Real Java-owned Vulkan draw/present loop | Windows Java 25, NVIDIA GeForce RTX 2070 SUPER: 2,013 draws and frames, cleanup completed | Host SDL/Vulkan drivers; no PS4 VideoOut acknowledgment test |
| Failure preservation | PC injected init, acquire, fence and acknowledgment failures retained the first exception | Fault simulation, not a physical GPU fault |
| Package payload/integrity and delivery | SELF/TLS/lifecycle/PKG validation; all 165 extracted payloads verified; entire FTP file read back and SHA-256 matched | Physical installation/execution pending |
| PS4 draw/present and shutdown | FAILED: Java extent assertion, zero draws/presents; orderly shutdown | Numeric caps were not logged; corrected0.14 must prove selection and presentation |
| Minecraft 26.3 | Not executed | No title, world, controls, saving or FPS claim |

The ignored local host receipt is
`artifacts/java25-lwjgl343-host-reference-v013.json`; its bound log contains
`ALI25_JAVA_VULKAN_DRAW_OK frames=2013 draws=2013 cleanup=1`. It also records
explicitly that the host adapter replaces VideoOut observation and that PC
native libraries are not packaged for PS4. Build, package and delivery receipts
must bind the actual final source and payload hashes; raw local logs stay out of
Git.

## Isolation and superseded manual test

This remains the separate **ALIP26301** Port Check application. It replaces a
previous Port Check installation, not the working **PSJV00004** AliLauncher.
Authentication, Minecraft downloads, account stores, profiles and worlds are
outside this test. Existing launcher, Java 17 runtime and rescue packages remain
unchanged.

Verified FTP destination:
`/data/pkg/AliLauncher-26.3-Port-Check-0.13.pkg`.

Full-file SHA-256 readback passed. This failed candidate is superseded; do not reinstall it for gameplay.
Expected output is a colored triangle over changing backgrounds for approximately
12 seconds followed by PS4 Home. No world loading or input exercise is needed.
Report triangle/colors, Home/error/black screen, and leave FTP available for
per-run collection. Colors or Home alone are insufficient: acceptance requires
Java draw markers, actual flip acknowledgments, no pending/error presentations,
safe resource cleanup, successful JVM shutdown and matching build/run IDs.

## Remaining 26.3 integration gates

The verified official target descriptor is
[Minecraft 26.3 metadata](https://piston-meta.mojang.com/v1/packages/5df1795e16eea19d75b923d66ecca9ce183353c5/26.3.json),
SHA-1 `5df1795e16eea19d75b923d66ecca9ce183353c5`. It selects Java 25,
LWJGL 3.4.3, main class `net.minecraft.client.main.Main` and asset index 34.

The existing native scope adapters still lack ShaderC, SPIRV-Cross and VMA
integration. Their authentic Java wrappers request native modules that the
current Orbis loader does not provide; adding JARs alone cannot resolve this.
The current Java 25 image contains `java.base` only, so complete game/module
closure, networking/crypto/resource data, full FFM behavior and required native
libraries remain unproven. SDL input, audio, resize/fullscreen, actual game
startup, world generation, controls, multiplayer, save/reload and launcher
lifecycle are separate future checks. The existing 0.12 selected Java/C1 tests
do not establish all of these capabilities.

This is a private incremental developer build using recorded local runtime and
graphics inputs. It is not a fresh-clone/public-alpha readiness claim and does
not remove registration approval or redistribution gates.

## Delivered candidate

Source commit: `ffddebd1b0eab1dc522b183149c5ebc9cb091525` on `experimental/java25`.
Build: `alilauncher-java25-vulkan013-a59b29a05752404a`. PKG: 81264640 bytes.

SHA-256: `2c19f6256417d621607e35ab65b6760c376b961a9cd21240bc68cf879c8e1b23`.

[Sanitized candidate receipt](evidence/port-check-0.13-candidate.json) records
source, package and PC checks. Immutable local build/package/delivery receipts
remain alongside their respective outputs, with raw logs outside Git. The
physical 0.13 failure is now recorded; no gameplay milestone, stable tag or alpha release is claimed.
