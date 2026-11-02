# Real Minecraft startup bridge: host evidence and native candidate

Recorded 2026-10-20 UTC. The target remains a native base PS4 on firmware
11.00, Minecraft Java 1.20.1, Java 17 and the existing Mesa/LWJGL adaptations.

## Confirmed console baseline

GPU 1.54, build `e17ab749-bd4e-4a69-b49d-ede8d1dbe478`, run `1704365`,
passed its formal package/run receipt. See
`artifacts/gpu-window-console-1.54-success.json` and
`artifacts/launcher-progress-tls-1.54-success.json`.

All 53 TLS assertions passed across seven loopback scenarios: encrypted
TLS 1.3 HTTP exchange and mutual close; wrong hostname; unrelated root;
expired leaf; stalled-peer deadline; missing close_notify; response size
bound. The last six scenarios require rejection. No TLS scenario failed.
The 358 prior selected assertions and 19 management checks were retained;
workers joined, DestroyJavaVM completed and the user confirmed normal return.
This establishes loopback TLS with the public test identity. It does not
establish production trust, external HTTPS, authentication or entropy strength.

## Complete real-game inputs

`native/minecraft-launch-v1/prepare.py` reads the existing pinned official
1.20.1 metadata. The unchanged legitimate local client is 23,028,853 bytes,
SHA-256 `56b71336d2b4fdffd197f56595b0da93e32a946f78f382a299b8f4b92758bb0f`.
It remains outside source and the diagnostic PKG. Official library originals
are hash-verified; native classpath entries substitute the existing adapted
core, GLFW, OpenAL and STB JARs. OpenGL retains its original Java binding JAR.
The native inventory has 43 unconditional Java artifacts. Desktop native
classifiers are excluded from the Orbis classpath; JNA/OSHI, tinyfd and optional
narration remain subject to actual game startup, not assumed ported.

Asset index 5 has official SHA-1
`3d1e8e9cad62f188270564f4bdfd3a79df9be65a`.
Every one of its 3,575 unique objects was downloaded through validated HTTPS,
checked against the official size and SHA-1, and retained outside the source
tree. Unique object bytes total 650,385,396; repeated logical entries account
for the larger metadata total. The FTP activation additionally checks SHA-256
of every uploaded byte. No HTTPS certificate/hostname checks are disabled.

`artifacts/minecraft-launch-content-delivery-v1.json` records 3,621 files and
707,571,491 bytes staged under `/data/ps4java/minecraft-1.20.1`, with full
readback verification. The pre-existing external client received a fresh full
readback and was not uploaded again. This operation does not install or launch
a PS4 application and does not change accounts, firmware or system DNS.

## Actual title screen on the PC reference

`artifacts/minecraft-real-launch-reference-v4.json` records the original
`net.minecraft.client.main.Main` reaching actual mapped title-screen class
`euw`, with its loading overlay absent for 25 consecutive observations.
The observer first waits for actual `Minecraft.runTick(boolean)` execution;
it does not initialize Minecraft on its observer thread or construct a menu.
The normal client stop is then requested. The original game exits with code 0.
The source-built text subset is patched into this host reference. Windows
Java/native libraries and host GPU/audio still execute: this is not a PS4 menu
or performance result.

Startup uses the game's built-in `--demo`, disables multiplayer and chat,
passes an empty access token, and makes no ownership/authentication claim.
Vanilla's 401 response and its own offline fallback remain visible. A separate
missing-trust-store host run also reached the actual title while certificate
validation remained enabled. Production authentication remains required for
the eventual normal launcher. The authenticated desktop launch gate is intact.

The game arguments include explicit username/version, writable game directory,
asset root/index 5, an offline test UUID, empty token, legacy test user type,
release version type and 1280x720 dimensions. No Fabric/quick-play arguments
are used. Fresh test options set `onboardAccessibility:false`, windowed mode,
four-chunk distances and a 30 FPS limit. These are game settings, not a
substitute screen or a performance measurement. Existing differing remote
files are retained; mutable game options are not a per-launch hash gate.

## Fixes bundled for the first native full startup

The first actual host attempt exposed a signed-package conflict: an unsigned
default-package launcher helper shared the client's default package. The
current helper has its own `org.ps4java.launch` package and loads the unchanged
signed client in a separate URLClassLoader. Signature verification stays on.

The actual game loaded `java.awt.font.TextAttribute`, absent from the old
target image. `native/minecraft-text-v2` compiles the unchanged pinned OpenJDK
TextAttribute, JavaAWTFontAccessImpl and NumericShaper sources into six classes.
Their reference closure resolves against the actual target modules. Twenty-two
source-host serialization, bidi and numeric-shaping checks pass. Two independently
linked images match; all old resources except the desktop descriptor and jlink
metadata are byte-preserved. No host implementation classes or new native
bindings are copied in. See `artifacts/java-minecraft-text-image-v2.json`.

The full-game host run used over 200 MiB of live Java heap and about 75 MiB of
metadata. The diagnostic 128 MiB heap/64 MiB metadata limit is inadequate.
`native/minecraft-heap-v1` produces a separate Zero VM with explicit
1024 MiB heap, 2048 MiB RAM policy and 128 MiB metadata cap. It preserves 508
of 510 archive members. All original guards remain; 148 exact gate checks and
39 real host mapping/canary/failure checks pass, including 1024 MiB pages.
Native allocation and game behavior at that budget still need console evidence.

The original game closes with System.exit. The native JNI exit hook records
that path and requests the PS4 shell exit; it does not claim that the JNI call
returned, its local frame was popped, its worker joined or DestroyJavaVM ran.
`artifacts/minecraft-real-native-session-reference-v1.json` executes the actual
C++ bridge, checkpoint registration and JNI exit hook with the real game on PC.
It reaches the real title. Its zero Orbis video observations deliberately fail
the target video gate. Host success cannot satisfy native presentation checks.
`artifacts/minecraft-observation-policy-v1.json` separately exercises 1,000,046
synthetic policy checks plus 100,000 concurrent observation calls. Those injected
observations are explicitly not hardware or gameplay evidence.

## Native candidate and continuation

`artifacts/gpu-java-window-build-1.55.json` binds the strict-linked native
candidate, UUID `b1d5c841-28d0-440f-a4ee-bff49fc3a759`. It retains the GPU 1.54
test workload, adds the complete original Main invocation, extends the worker
deadline to 900 seconds for Zero bring-up, and hashes 48 immutable launch inputs
before invocation. All 3,575 asset objects are independently verified during
the FTP activation. The client and game content remain external.

This build has no console result yet. Consult a separate package/delivery
receipt before asking the user to install anything. Do not remotely control the
PS4. The user's manual observation of an actual Minecraft menu and matched run
logs are still required. Do not repeat keyboard/mouse exercises for this build.

Per-run records use `/data/ps4java/gpu-probe/v155-<run>-*`. Inspect the normal
summary or `-minecraft-exit.json`, `-minecraft.log`, phase trace, fault file and
build/run class log. A normal System.exit path has an exit-hook record rather
than a joined-worker summary. Only actual title phase 5, successful complete
input preflight, at least five equal VideoOut submissions/acknowledgments,
closed video resources, no video errors and exit code 0 can satisfy the new
native menu/lifecycle gate. Return home alone does not establish success.

On a failure, retrieve the full real game exception/last phase and fix the first
actual blocker. Preserve failed outputs. Do not create another tiny diagnostic
PKG for a host-reproducible correction. Native Play remains locked; no console
title, world/save/reload, Fabric, JIT or game performance result is claimed.

All completed source/build/evidence files are immutable. Use new revisions for
corrections. Historical source reproducibility and combined-binary licensing
qualifications remain; private game fixtures are not cleared public releases.
