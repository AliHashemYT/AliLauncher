# Launcher integration after accepted GPU 1.47

The accepted package/run is 1.47/2134494, documented in
[console evidence](native-minecraft-entry-1.47-console.md). This is the current
integration baseline; earlier map files retain their original historical scope.

The integrated session already uses the earlier Diagnostics platform/runtime
work. It runs source Java17 HotSpot Zero, the verified 128 MiB profile, the
seven-module image, 4424-entry native registry, real LWJGL3.3.1, GLFW, GPU
Zink/RADV Liverpool, STB image/font, OpenAL, USB input and Orbis filesystem/local
socket implementations. The 312 selected Java assertions plus management19,
presentation/PCM/cleanup and normal VM/app exit pass. Probe app names do not
represent separate implementations that will be discarded for the launcher.

The exact external official Minecraft1.20.1 client now loads in an isolated
loader and its real Main produces the required missing-argument response. Its
full hash is recomputed through native code during Java invocation. This is
an entry compatibility milestone, not an authenticated menu or world. The eight
checkpoint markers and full receiver keep these claims distinct.

The next implementation gates are:

1. Observe the existing Java resolver and explicit nonblocking OS/Java random
   sources with the new1.48 prerequisite fixture. A missing source must remain
   an explicit failure; do not substitute weak/default random seeding. Output
   smoke checks and a named provider alone do not certify entropy strength.
2. Establish TLS on the actual console with a reviewed entropy source, source-
   bound trust roots, certificate and hostname validation, bounded HTTP reads
   and useful network/certificate/clock failures. DNS or an SSLEngine object
   does not establish a working verified HTTPS exchange.
3. Connect the shared LauncherServices to native PS4 filesystem, HTTPS, hash/
   random and UI implementations. Current Windows WinHTTP/BCrypt and child-JVM
   harness code is not an Orbis implementation. Keep tokens in memory, stage
   installations, verify official hashes, preserve profiles on failure and
   confine archive/LAN writes to allowed profile content.
4. Use this project's public-client registration and authorized Minecraft API
   access for sign-in, ownership and official assets. Prepare a complete
   verified profile/classpath/native configuration, save launcher state before
   embedded VM handoff, and close the application cleanly when gameplay ends.
5. Verify vanilla menu/world creation, graphics/audio, realistic memory, save/
   reload and direct USB mouse/keyboard. Existing input evidence need not be
   repeated unless relevant code changes. Only then introduce the pinned
   Fabric loader and existing compatibility/controller mod, with one active
   controller mapper and actual gameplay verification.
6. Complete profile/modpack/repair/paired-LAN behavior, stability and measured
   performance. The current VM is Zero without C1/C2. JIT needs a separate
   coherent backend port and compiled-method/GC/exception/thread/JNI evidence;
   changing a flag cannot add it to this interpreter binary.

Shared sources remain `include/ps4java/{platform,services}.hpp`, `src/services.cpp`
and the desktop harness/UI. Current native runtime/adapters are located through
`artifacts/gpu-java-window-build-1.47.json`; do not infer their scope solely
from the earliest primitive runtime_host files. Future reusable Java, GPU and
platform components should preserve their exact upstream source/patch/license
records independently of the integrated launcher.

Native Play, authenticated gameplay, Fabric, shader packs, game frame rate and
PC-equivalent performance remain unverified. A full public release also needs
the recorded historical source-reproducibility and dependency-license issues
resolved. The current private fixture package is not a public binary release.
