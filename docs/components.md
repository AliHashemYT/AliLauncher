# Source components

AliLauncher — created and maintained by AliHashemYT.

These credits describe original integration work; all upstream notices remain.
The component import commits use their actual creation dates, not invented
dates for the earlier non-Git development sessions.

| Component | Main source locations |
|---|---|
| Launcher core and lifecycle | native/launcher-v231/core; earlier launcher-v* snapshots; src; include |
| Native Orbis integration | native/ps4; native/nio-*; native/network-* |
| Java17 and C1 | native/openjdk; native/hotspot-*; native/libjava; native/libnio; native/jni |
| Minecraft1.8.9 | native/legacy*; native/forge189 |
| LWJGL and GLFW | native/lwjgl; native/legacy-lwjgl2 |
| Mesa/Zink/RADV/Vulkan | native/mesa; native/gpu; native/gpu-memory* |
| Controllers and audio | launcher input/auth-independent controller adapters; native/audio; OpenAL and GLFW device adapters |
| Authentication | launcher-v231/auth; core/account.cpp; core/shared capability adapters |
| Official installation/catalog | launcher services; native/launcher-v231/services; metadata/download adapters |
| Fabric/Forge/modpacks | launcher fabric/pack/services code; native/forge189; compatibility probes |
| AliLauncher UI/branding | launcher-v228..231/core UI/layout/artwork; assets; Icon.png |
| Experimental Java25/26.3 | native/minecraft-263 on experimental/java25 |
| Tests/benchmarks/packaging | scripts; tests; probes; component verify/reference/build/package scripts |

The benchmark instance `i-bench204-fo` remains the existing user-selected proven
1.20.1 Fabric configuration. No world/profile migration or reset is part of Git
setup. Templates and downloaded content are separate from user save data.

Historical builders often depend on local ignored artifact receipts and external
G:/D: build archives. They are retained for provenance, not advertised as a
one-command clean-machine build. Portable dependency/bootstrap reconstruction
and CI build coverage remain release work.
