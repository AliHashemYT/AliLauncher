# Interactive Minecraft JIT 1.71: world-handoff repair and measured-budget experiment

## What changed

The first confirmed 1.70 world blocker is repaired at the native JNI layer: `java.net.NetworkInterface.init()` and eleven related interface methods are now bound. Minecraft's original Netty jars run a real local-channel request/response before the game starts, exercising `DefaultChannelId`, server/client creation and cleanup. The game, its signed jar, libraries and assets are unchanged.

Unavailable native BSD enumeration is reported as `SocketException`; Netty's own existing fallback handles it. No console MAC/address/interface is invented. Native MTU remains explicitly unsupported. The adapter's source and public BSD header references retain their provenance and licensing under `native/network-interface-v1`.

The C1 phase sampler now recognizes the C1 label. Replay reduces 127907 entries to 2153 while retaining every functional checkpoint; actual game-save fsync is preserved. Host replay does not measure PS4 time saved.

This candidate experiments with `ActiveProcessorCount=min(observed allowed affinity bits,4)` and does not change CPU affinity. A bounded checksum-verified explicit-thread workload measures 3–6 workers if allowed. It is a synthetic scaling experiment, not a Minecraft or ActiveProcessorCount matrix benchmark. Existing 1 GiB heap, Serial GC and 64 MiB C1 code cache remain. Read-only direct/flexible pool snapshots and actual metaspace/Java-thread stack reservation totals complement existing heap, GC, frame and process-CPU telemetry.

Change-triggered spawn-listener progress is recorded independently of Minecraft's render thread by the existing Java observer. A client-world/player checkpoint is required for world-presence evidence; a 100% loading screen alone is insufficient. Native completed-frame intervals continue after that checkpoint. Exact click-to-first-world-render latency and complete per-allocation GPU/native accounting remain unestablished; do not describe the added pool query as a maximum safe heap measurement.

## Validation and identity

- Build: `artifacts/minecraft-c1-build-1.71-v1.json`; build ID `67b1993d-17cd-4344-adb9-90c7bdd466d2`.
- Preserved all **568** C1 archive members byte-for-byte; no old architecture-selection or runtime fix was removed. All **4433** prior static JNI/native entries remain; twelve interface entries bring the table to **4445**.
- Host: seven-phase C1 arithmetic/exception/GC/JNI/worker suite, compiled dispatch regression, interactive recovery policies, nineteen JNI/BSD fixture checks, seven real original-Netty roundtrips covering normal and malformed/unavailable enumeration, C1 phase predicate/replay, checksum-verified 3–6-worker host kernel, and strict malformed-output/identity reader checks pass. Host fixtures are explicitly synthetic; they do not certify target enumeration or timings.
- Package: `artifacts/minecraft-c1-package-1.71-v1.json`. Strict ELF link, lifecycle, TLS layout, OELF/SELF checks, package cryptographic validation and byte comparison of **598** extracted payloads pass.
- Package SHA256: `58c5026f64144e017cfbfa8a3ff37a84b85b85cb0b2770afc05957639ba7324f`.
- Remote target: `/data/pkg/PS4-Java-Minecraft-JIT-1.71.pkg`. Only `artifacts/minecraft-c1-delivery-1.71-v1.json` with `transferVerified=true` confirms full FTP readback; a local build alone does not establish delivery.
- Sources/builds/logs are preserved additively. Whole inherited binary reproducibility/public redistribution readiness is not claimed; the historical provenance limitation is retained in package metadata. No GitHub publication is part of this test.

## Manual meaningful test

The user installs and launches **PS4 Java Minecraft JIT** manually. Leave USB keyboard/mouse connected and FTP enabled at `192.168.1.18:2121`. Choose **Play Demo World**. If a real world appears, try WASD, mouse look and jump; then **Escape → Save and Quit to Title**, reopen that save once, save again and **Quit Game**. Record the furthest step, transition delay and observed responsiveness. No repeat keyboard exercise is needed before the world.

There is no automatic menu exit or gameplay timer. If startup/loading shows no visible change for three minutes, leave the app open and report it so live logs can be inspected. Do not force Close Application merely to stop a bounded observer. On a crash, leave that screen and do not launch an older build before collecting its run evidence.

Run `python native/minecraft-c1-v171/collect.py` after the manual test. It retrieves one build/run-bound snapshot and reports changing/live records as incomplete. Inspect `REAL_MINECRAFT_NETTY`, `REAL_MINECRAFT_CPU_SCALING`, `REAL_MINECRAFT_LOADING_PROGRESS`, world metrics, actual C1 metadata, native frame/process/memory snapshots, faults and exit reason. No claim that 1.71 fixes the real PS4 world handoff or improves its performance is made until that evidence is available.

Read [the 1.70 outcome](native-minecraft-c1-1.70-outcome.md) for the precise exit, observed menu FPS, six-bit affinity, heap and trace costs. Native GPU, cursor, audio/input, signed game data, save profile, firmware, accounts and system DNS remain preserved. HTTPS verification is unchanged; original online-service trust-anchor failures remain separately documented.
