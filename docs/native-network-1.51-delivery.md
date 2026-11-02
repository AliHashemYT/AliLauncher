# GPU 1.51 delivered with application-only router DNS

GPU 1.51 is uploaded and complete-file readback verified at
`/data/pkg/PS4-Java-GPU-Probe-1.51.pkg`, `192.168.1.18:2121`.
Title ID: `PSJV00003`; build ID: `edefee92-3a3e-4ec2-80c3-cc5fa7ad78b9`.
The 593,166,336-byte built package and readback share SHA-256:

`53ca6533feac1c520d0912a37ca7860c841d1c9da0b796e8f4156117479f0c44`

The [delivery receipt](../artifacts/gpu-window-delivery-1.51.json) and
[derived progress record](../artifacts/launcher-progress-entry-1.51-delivered.json)
establish delivery. No 1.51 console run is accepted yet.

The [1.50 console run](native-network-1.50-console.md) exited normally and
passed native network setup and operational random-source checks, but DNS
failed. The user confirmed system DNS 127.0.0.1 / 0.0.0.0 for blocking and
selected router 192.168.1.1 for this application. Direct PC queries to that
router resolved all three tested Minecraft/Microsoft service names.

[1.51](native-gpu-stb-1.51.md) supplies the selected server to the existing
SDK resolver within this process and preserves the genuine system-mode path.
It records actual getaddrinfo results and wrapper counters. There is no
firmware DNS setter, console/router settings change, replacement DNS protocol,
static Minecraft IP substitution or silent public-resolver fallback. The C API
supports startup configuration; the private fixture selects this user's router.
Production settings/UI integration remains pending.

Twenty-four policy cases, 21 integrated host/JNI cases, 365 component failure
cases, 1203 session-schema cases, five preservation cases and the compiled
JNI/audio/input/startup/thread-local-storage checks passed. Final inspection
verified all five actual JNI/resolver/policy routing edges. Host target-wrapper
calls are explicitly injected and are not console DNS evidence. The selected
builder is build-session-v2.py and selected delivery script is stage-v2.py;
the initial direct-linker option error and correction remain preserved.

Delivery checked 23,262 package inputs, 21,635 session inputs and 468 payload
files. The preservation index has 26,764 files, including 25,635 independently
rehashed ancestor copies; its SHA-256 is
`61641b33766739ba71631f1b459a095120d098f00eb9b923690004ff69dc5f71`.
All 59 compiled Java payloads, the seven-module image, 128 MiB Zero VM and
4424 JNI mappings remain unchanged. One native policy object is added.

Next: manually install and launch **PS4 Java GPU Probe** once and let the
automatic test finish. Leave system DNS unchanged. Report returned home,
crashed or black beyond 130 seconds. No keyboard/mouse exercise is needed.
Keep FTP enabled; if it crashes, leave the error screen without opening an
older probe. The exact-build/run receiver must check real override/lookup
calls, all DNS/random assertions, retained workload and cleanup. A return
home alone cannot satisfy the full-success gate.

The accepted complete baseline remains 1.47. The 1.50 operational random
component is a separate partial observation, not entropy-strength or TLS
certification. Independent EC image and trust candidates remain outside
1.51. Historical source-builder divergence and license qualifications remain;
whole-source reproducibility, public redistribution, authentication, Minecraft
menus/worlds, Fabric, JIT, performance and shader packs remain unverified.
