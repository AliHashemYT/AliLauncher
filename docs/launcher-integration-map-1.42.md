# Launcher integration after accepted GPU1.41

This document maps the existing source to the remaining work. It is not a
claim that the native launcher or Minecraft is playable. The authoritative
changing state is docs/agent-handoff.md; immutable per-version receipts keep
their original scope.

The accepted combined console session is GPU1.41/run2087140. It embeds a
source-built Java17 HotSpot Zero interpreter and the actual LWJGL3.3.1,
GLFW, GPU Zink/RADV Liverpool, image/font, OpenAL, USB input and Orbis file/
local-network adapters. The older PS4 Java Diagnostics application supplied
earlier platform/runtime evidence; that work is already used by the combined
session. Separate probe application names do not mean these ports will be
discarded or reimplemented for the launcher.

The current new component is jdk.zipfs. Its seven-module image uses a platform
loader for the source provider and preserves all six existing bootstrap
modules. GPU1.42 adds its32-check archive fixture to the existing272 selected
Java checks and19 management checks. A normal home return alone cannot accept
the new component: the formal collector must validate every result and its
package/build/run association. See native-gpu-stb-1.42.md.

An actual cached official Minecraft1.20.1 entry experiment on PC exposed the
missing ZIP provider. A later host experiment loads the source provider and
reaches required-option validation at Main:100. These observations give a
specific reason for the new module, but they use a host VM and do not establish
Orbis client startup. No client JAR is distributed in the probe package.

The next integration gates are:

1. Accept or diagnose the real1.42 ZIP-provider result. Then prepare a bounded,
   separately identified actual-client entry test, preserving legitimate
   installation and excluding credentials from diagnostics. Do not turn a
   missing-option stop or dependency test into a game-start success.
2. Complete game-required Java/native paths exposed by real entry. Check actual
   TLS, DNS and secure entropy separately; current loopback TCP/selector/socket
   option results do not establish these services.
3. Connect the existing LauncherServices to native PS4 filesystem, HTTP/TLS,
   hashing/randomness and UI implementations. Current CMake/WinHTTP/BCrypt and
   child-JVM execution are Windows harness implementations, not Orbis adapters.
   Preserve token-in-memory, staged install/hash repair, profile isolation,
   archive confinement and game-running write restrictions.
4. Use this project's public-client registration and authorized Minecraft API
   access for legitimate login/entitlement/downloads. Feed verified launch
   details to the embedded runtime without logging tokens, save launcher state
   before handoff and close cleanly after the game ends.
5. Verify vanilla menu, first world, rendering, audio, memory, save/reload and
   direct USB mouse/keyboard before Fabric. The existing compatibility mod is
   a separate client-only Fabric1.20.1 mapped-gamepad bridge; controller gameplay
   still needs an actual Fabric run. Avoid two simultaneous controller mappers.
6. Finish sustained Fabric/modpack/profile/paired-LAN behavior and performance
   work. The current VM is Zero, not a working HotSpot C1/C2 JIT. The static
   readiness audit and C1-first research direction are in hotspot-jit-readiness-v1.md.
   A JIT port needs its own coherent VM/backend and actual compiled-method,
   GC, exception, threading and JNI evidence; a configuration flag cannot
   enable JIT in this Zero binary.

Existing shared service sources are include/ps4java/services.hpp,
src/services.cpp and the platform seam in include/ps4java/platform.hpp. The
desktop harness remains src/{platform_windows,runtime,server,main}.cpp and web.
Current target runtime source/bindings are found through
artifacts/gpu-java-window-build-1.41.json and the new1.42 session report,
rather than the early primitive native/ps4/runtime_host.h alone.

Future GitHub delivery should separate the integrated launcher from reusable
Java, GPU and other component ports while preserving upstream license notices
and exact provenance. Publication is not authorized by this progress note.
Whole-stack reproducibility and public binary redistribution remain limited
by recorded historical recipe divergence and an unresolved Mojang logging
notice. No game assets, secrets or private fixture material should be added
to public source. Native Play remains locked; no shader-pack compatibility,
PC-equivalent performance, game frame rate or build-count estimate follows
from the current correctness probes.
