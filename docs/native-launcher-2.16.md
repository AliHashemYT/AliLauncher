# OrbisCraft Launcher 2.16 — experimental native Minecraft 1.8.9

Target: native Orbis, base jailbroken PS4 firmware 11.00. This candidate adds a genuine 1.8.9 launch route, not PS4 Linux or a streamed PC game. It preserves the working 1.20.1 instance, worlds, C1 runtime, FO49/Controlify, graphics allocator, audio and network archives. Physical 2.16 results are pending.

## What is implemented

Four separate starter profiles are created only once, without importing any world or player data:

| Profile | ID | Loader | Initial heap |
|---|---|---|---|
| Minecraft 1.8.9 Vanilla | i-legacy189-vanilla | Vanilla | 1536 MiB |
| Minecraft 1.8.9 Forge | i-legacy189-forge | Forge 11.15.1.2318 | 1536 MiB |
| Minecraft 1.8.9 Optimized | i-legacy189-optimized | Vanilla; optional OptiFine not installed | 1536 MiB |
| Minecraft 1.8.9 Forge Custom Mods | i-legacy189-forge-custom | Forge, initially empty mods folder | 1536 MiB |

Each game directory is `/data/ps4java/launcher/v1/instances/<id>/game`, with independent saves, mods, config, screenshots, logs, resourcepacks, shaderpacks and options. Existing `i-bench204-fo` remains the startup default. New legacy targets are marked experimental, not PS4 verified. Never open a 1.20.1 world in 1.8.9.

On Play, the existing one-use authenticated account handoff is consumed. Verified Java ownership is required before downloads and Main invocation. Official client/libraries/assets are downloaded over certificate- and hostname-validated HTTPS, with pinned metadata, size/hash checks and staged installation. The 1.8.9 shared cache is `/data/ps4java/launcher/v1/legacy189`; it is separate from modern game files. There is no production demo fallback and no access token in the launch descriptor. The old client accepts `mojang` as its account-type enum; the actual verified Microsoft/Minecraft profile and token are passed unchanged in memory.

The compatibility layer retains the genuine parent LWJGL3 JNI implementation and exposes isolated child LWJGL2 classes. It adapts fixed-function GL, typed buffer APIs, display/input, OpenAL and image decoding. Exactly one GLFW archive member changes to permit explicit compatibility contexts; the modern core-context path is retained. Modern `RealMinecraftStart.runInternal` remains byte-identical beyond version identifiers. Critical mesh/framebuffer/mod compatibility classes are byte-identical. All other linked archives, including C1, RADV, Zink and audio, match 2.15.

Forge uses authentic upstream files and an isolated URLClassLoader. A narrow adapter restores removed Pack200 support and redirects exactly four instructions in one FML metadata-reading method to a modern class-header reader. All other method attributes in that class and Forge patch checks remain intact. Its optional threaded splash is disabled because this platform supports one unshared context; ordinary synchronous game loading remains. The v2 broad ClassReader adapter failed and is superseded by v3. Do not use it.

No OptiFine download, redistribution or compatibility claim is made. Explicit optional OptiFine import remains future work; the Optimized target currently runs the baseline bridge. Forge custom mod compatibility also requires individual tests. The proven 1.20.1 Fabric/Controlify JARs are not injected into 1.8.9. Start the first legacy test with USB keyboard/mouse.

## Evidence and limitations

| Check | Result |
|---|---|
| Official 1.8.9 content, ownership/path/hash/rollback fixtures | PC passed, 756 files / 137,050,340 bytes |
| Legacy referenced GL/AL API descriptors | 208 referenced calls covered; unreferenced unsupported functions fail explicitly |
| Fixed-function GL, textures/readback, input semantics, STB image conversion | Host passed; not PS4 HDMI/input proof |
| Genuine OpenAL playback lifecycle | Host null-driver passed; not audible PS4 proof |
| Actual original Vanilla Main → GuiMainMenu → normal quit | PC passed in 19.55 s, 83 menu swaps, exit 0 |
| Forge full cascading loader and Main transformation | PC preflight passed |
| Forge actual demo Main | Stopped at upstream “FML will not run in demo mode”; rejection preserved, no Forge title pass claimed |
| Native profile creation/default/isolation/old metadata rollback | PC production-code tests passed |
| Existing FO49 Knot/Mixin and modern launcher regressions | Required final candidate checks; no new physical pass inferred |
| 1.8.9 title/world/input/audio/save/reload/network on PS4 | Pending manual test |
| OptiFine and arbitrary Forge mods on PS4 | Not verified |

The host fixture uses an official demo invocation only for its isolated local test. It is not the production launch path, does not assert ownership and is excluded from executable game JARs. Production Forge receives the real verified account. No proprietary Minecraft client/assets are in the PKG. Neither a host title nor successful native compilation proves a physical PS4 title/world.

Evidence: `artifacts/launcher-legacy-integration-2.16-v1.json`, `native-launcher-build-2.16-v3.json`, `launcher-legacy-payloads-2.16-v1.json`, `launcher-mesh-alignment-reference-2.16-v1.json`, `native-launcher-preservation-2.16-v1.json`. The integration receipt binds the component receipts, actual original-title log and retained Forge demo rejection. Internal native builds v1/v2 are superseded by v3 and are not delivered.

## Build and hardware check

Rebuild reviewed component receipts using `native/legacy189/verify.py`, `native/legacy-lwjgl2` builders, `native/legacy-runtime/build_interfaces.py`, and `native/forge189/prepare.py` with the v3 lock. `prepare_legacy_payloads.py` binds public runtime components. Run `native/launcher-v216/build.py v3` only into a fresh absent receipt, then the final `verify_*.py` checks and genuine `fabric/combined_reference.py`. Package conversion, cryptographic validation, extracted-payload comparison, keystone preservation and complete FTP SHA-256 readback precede delivery. Existing immutable receipts are never overwritten. Historical whole-engine public clean-build provenance remains partial; this is a private development candidate.

Install only `/data/pkg/OrbisCraft-Launcher-2.16.pkg`. Select **Minecraft 1.8.9 Vanilla**, keep USB keyboard/mouse connected and allow the first official-content download. Check the actual title, create a separately named 1.8.9 test world, movement/audio, Save and Quit, reopen and Quit Game. Do not reset, copy or migrate existing worlds. If Vanilla is stable, try the empty Forge profile separately. Leave any failure visible with FTP enabled, without launching an older build. Actual native title/input/audio/save/return-to-launcher results must be recorded before claiming compatibility. No automatic gameplay timer or menu-triggered quit is added.
