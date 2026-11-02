# Launcher integration map at GPU1.39

This map distinguishes existing source from a working native launcher. The
current accepted console baseline is GPU1.38; GPU1.39 is the TCP candidate.
The diagnostic apps already share the newer combined runtime. Their separate
package names do not mean that the earlier Java/GPU work will be discarded.

## Existing shared services and desktop harness

include/ps4java/services.hpp and src/services.cpp implement LauncherServices:
profile state, authentication flow, installation/repair, Fabric, Modrinth and
modpack handling. HttpClient in include/ps4java/platform.hpp is the HTTP seam.
Tokens/launch details are held in memory; callers must not persist launch_details.

The current CMakeLists.txt explicitly builds for Windows and links
src/platform_windows.cpp with WinHTTP and BCrypt. src/runtime.cpp launches a
desktop child JVM; its capabilities explicitly describe that desktop.
src/server.cpp, src/main.cpp and web provide the desktop harness. Their presence
does not establish native PS4 HTTP/TLS, UI or game-launch integration.

## Actual console runtime

Use artifacts/gpu-java-window-build-1.39.json and its bound
zero_bootstrap_gpu.cpp, table, activeJvmArchive and runtimeImage when following
the current combined runtime. The source recipe is
native/tcp-diagnostics-v139/build-session.py. This embeds actual Java17 Zero,
LWJGL, native Zink/RADV GPU windows, image/font, audio and input work.

The older native/ps4/runtime_host.h is a primitive platform interface, not the
complete current JVM. Do not restart the port from that early header or mistake
its original "future ports" wording for the state of the newer combined runtime.
The latest authoritative source and outcome bindings are the per-version
session/delivery/console receipts and docs/agent-handoff.md.

## Remaining connections

1. Complete the native runtime paths actually required by the game and installer.
   Current networking declarations/registry audit is in
   artifacts/network-closure-static-audit-v1.json; it is not a game call graph.
   PS4 TCP needs its own result; DNS, TLS and secure entropy still need evidence.
2. Build PS4 implementations for HTTP/TLS, hashing/randomness, confined filesystem
   operations and durable profile writes. Retain existing failure/staging/path
   rules. Do not treat WinHTTP/BCrypt or desktop std::filesystem behavior as
   native evidence. Verify the public OpenOrbis C++ library closure.
3. Connect native launcher UI/settings to shared services through these seams.
   Test legitimate authentication using this project's own public-client
   registration and authorized Minecraft API access, then official installation.
4. Build a game classpath/argument handoff from verified profile launch details
   to the embedded JVM. Keep tokens out of logs and saved metadata. Save state
   before invoking Minecraft and close the app cleanly when gameplay ends.
   Diagnostic check counts do not prove that the actual game entry point starts.
5. Verify vanilla menu, world creation, rendering, save/reload and memory use
   before Fabric. Measure Zero/JIT and actual gameplay rather than extrapolating
   from GPU patterns.
6. Add Fabric and the optional controller bridge, then complete modpack/profile/
   paired-LAN and sustained-session checks on the console.

compat-mod already contains a compiled client-only Fabric1.20.1 mapped-gamepad
bridge. Its README records controls, settings and PC build scope. Direct USB
keyboard/mouse remains primary; actual controller gameplay and live Fabric on
PS4 are unverified. Avoid stacking two controller mappers in a profile.

Native Play remains locked. Independent Java/GPU/component publication is a
future release task: preserve each upstream license, remove private fixture/
credential material, resolve source provenance and the Mojang logging notice
issue, and publish the integrated launcher separately from reusable ports.
No release, complete reproducibility or game-performance claim follows from
these existing sources.
