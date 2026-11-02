# Bandit reference and remaining work

Credit: **veroxsity / BanditVault**, authors of
[Bandit Launcher (JavaUWP)](https://github.com/veroxsity/JavaUWP).
The source was reviewed at commit
[`590afa6a3abf087ca8acbce6d1fd1073fa219fb6`](https://github.com/veroxsity/JavaUWP/tree/590afa6a3abf087ca8acbce6d1fd1073fa219fb6).

Its [MinecraftJavaUWP Custom Use License](https://github.com/veroxsity/JavaUWP/blob/590afa6a3abf087ca8acbce6d1fd1073fa219fb6/LICENSE)
allows private personal/research modifications, with the copyright and license
retained. Redistributing its code, modified code or packaged builds requires
prior written permission. Attribution alone does not grant redistribution.
It is source available under these terms, rather than permissively licensed
open source. Third-party components have their own licenses.

Six pinned reference files, including the complete license, are retained under
`D:/PS4-Java-Builds/bandit-private-reference/590afa6a3abf087ca8acbce6d1fd1073fa219fb6/`.
Each file was checked against the Git blob at that commit and SHA-256 recorded
in `artifacts/bandit-private-reference.json`. No upstream code has been imported
into the launcher or console package. Reproduce the private reference with
`python scripts/fetch-bandit-reference.py`.

| Reviewed area | Useful for this project | PS4 work still required |
| --- | --- | --- |
| Runtime manager and embedded JVM launch | Ordering of runtime preparation, native setup and Java entry invocation | Orbis runtime, filesystem, native loading and actual game entry execution |
| Fabric finalization | Explicit client JAR and per-profile mods paths; pin the loader and its entry class | Verify Fabric metadata and dependencies, then run on the PS4 after vanilla startup |
| Architecture | Keep authentication, profiles, downloads, loader setup and gameplay lifecycle distinct | Deploy the existing shared services through native PS4 UI and HTTP/TLS adapters |
| Platform boundary | Identify where Xbox-specific code stops being reusable | Windows/UWP APIs and the Xbox graphics backend cannot serve as native PS4 adapters |

The current console milestone is **GPU Probe 1.21**: actual Java 17/LWJGL GLFW
rendering through Mesa Zink/RADV on the PS4 GPU, followed by actual Java OpenAL
playback, complete audio teardown, joined workers and successful JVM destruction.
Run `1864729` has four native and four Java GPU frames, five acknowledged flips
per window and 73 PCM submissions (18,688 frames; 72 nonzero blocks). The user
separately confirmed a quiet tone and normal return home. The
[success receipt](../artifacts/gpu-window-console-1.21-success.json) and
[audibility observation](../artifacts/audio-audibility-user-confirmed-gpu-1.21.json)
bind these claims to the delivered package and run. The private semaphore adapter
completed the tested OpenAL shutdown; the exact cause of earlier crashes remains
unproven. Existing frozen pre-test reports keep their original pending status.

Java NIO, compressed-JAR class loading and Java-to-LWJGL core execution retain
their earlier console proofs. Direct USB keyboard, text, mouse buttons/movement
and scrolling passed through actual Java callbacks, with mapped gamepad
recognition, in Diagnostics 1.38. Image decoding passed separately in Diagnostics
1.41. These older probes are separate from the combined GPU/audio runtime;
physical controller button events and actual Fabric controller gameplay remain
unverified.

The remaining sequence is:

1. Consolidate the image/codecs and font bindings with the working GPU/audio
   runtime, then integrate the already-proven input backend. Test actual Java
   use, resource lifecycle and failure paths; wrapper compilation alone does
   not satisfy this gate.
2. Resolve Minecraft 1.20.1's remaining Java modules and native libraries,
   including its platform assumptions. Complete native HTTP/TLS, filesystem,
   JVM handoff and launcher UI adapters for the existing shared services and
   provide the project's own Microsoft registration/API access. Verify
   authenticated official installation, then start vanilla Minecraft.
3. Create, render, save and reload a world. Measure memory, stability and actual
   game performance on the base PS4. The current VM is the Zero interpreter;
   JIT execution, full OpenGL conformance, playable frame rates and shader-pack
   compatibility have not been established by the GPU patterns or audio tone.
4. Add Fabric and the controller compatibility mod. Complete console checks for
   login, downloads/repair, profile isolation, mods/modpacks, settings and paired
   file management, followed by a sustained Fabric session. The desktop services
   already implement much of this logic; native integration and gameplay
   verification remain separate work.

The [current capability snapshot](../artifacts/launcher-progress-gpu-audio-1.21-success.json)
keeps Native Play locked until actual Minecraft requirements pass. Target
firmware and game version remain 11.00 and 1.20.1/Fabric. No credible completion
date or percentage follows from these component probes: the remaining runtime
compatibility and first-world performance results still determine feasibility.
Package/run associations are recorded, while complete clean-source reproducibility
remains unestablished because historical builder divergence is retained in the
build evidence.
