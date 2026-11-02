# OrbisCraft Launcher 2.19 — Minecraft 1.8.9 OptiFine candidate

Native base PS4 firmware 11.00. User confirms 2.18 Vanilla looks fine; 2.19 adds a 1080p initial display for 1.8.9 and genuine OptiFine HD U M5 in the separate optimized instance. Physical 2.19/OptiFine testing is pending. No performance improvement is inferred from PC results.

## Preserved physical baseline

`artifacts/native-launcher-2.18-outcome-v1.json` binds the targeted FTP archive, all 24 retained files and game session 1792922952422601. Original Main began at 28.039 seconds; the observed title appeared at 42.282 seconds, versus 192.941 seconds in the prior 2.17 session. These are different console runs, not a controlled benchmark. Original exit code was zero; several world unloads completed and no GPU allocation failure was recorded. The user reports Vanilla looks fine and requests OptiFine next. Explicit physical Save/Quit/reopen and audible 1.8.9 sound were not separately confirmed. Nonterminal queued statistics/achievement task NullPointerExceptions remain in the archived 2.18 log; this is not an exception-free claim.

All 30 native archives remain byte-identical to 2.18. Modern Minecraft 1.20.1 Main, C1/JVM, Mesa/Zink/RADV, FO49/Controlify controller performance, audio, LAN, account state, modern 2048 MiB heap, standard selected profile and existing saves are preserved. Legacy 1.8.9 retains 1536 MiB. No console worlds are copied, moved, reset or overwritten by this development task.

## 1080p and recovery

`native/legacy-display-v219/Display.java` changes only the initial desktop/display dimensions in the legacy facade. The other facade classes and parent platform binary retain their bytes. `LegacyGame` passes 1920x1080 for a first legacy launch; `LegacyResolution` preserves a per-instance recovery setting in `game/config/orbiscraft-legacy-display.ini`. Existing width/height overrides are migrated once with an options backup. Other settings and worlds are untouched. The existing 2.18 VBO migration marker is deliberately retained, so it does not overwrite a user's later VBO setting.

F8 runs on the real render thread, requests the existing 720p native display path and invokes Minecraft's original framebuffer/GUI resize, with matching input dimensions and a persistent 720p next launch. Host tests assert native surface and Minecraft dimensions at 1080p, then the real F8 path at 720p. Physical VideoOut/HDMI behavior remains a required hardware test; host EGL/OpenGL is not that test. No new gameplay timer is added.

## Real OptiFine route

Select `Minecraft 1.8.9 Optimized` (`i-legacy189-optimized`). On Play, after existing legitimate Minecraft ownership verification and official client verification, obtain the unmodified stable OptiFine 1.8.9 HD U M5 from its official mirror flow and the pinned java3d vecmath 1.5.2 dependency from libraries.minecraft.net. TLS and hostname checks remain enabled. Original M5 is 2,585,014 bytes, SHA-256 `2739760a70fca6ae5c7dc817bcc6283f18f55e38fa23778da7f387a6b724b2c4`. The normal official download, cookie session and full integrity verification passed on PC. There is no embedded expiring download URL or borrowed mirror.

The original lives in `/data/ps4java/launcher/v1/legacy189/optional/optifine189/OptiFine_1.8.9_HD_U_M5.jar`. Its genuine upstream patcher applies and validates its own per-entry deltas against official client SHA-1 `3870888a6c3d349d3771a3e9d16c9bf5e076b908`. A separate atomic local derived JAR is cached beside it as `minecraft-1.8.9-optifine-M5-local.jar`, with a SHA-256 receipt. Both original JARs are unchanged. Mojang signatures are verified on original reads; transformed classes are deliberately unsigned and never attributed forged Mojang certificates. The original Vanilla signature policy is unchanged. Neither proprietary original, derived game JAR nor game assets are bundled in the launcher PKG. Public redistribution of OptiFine is not assumed authorized.

The initial real host attempts uncovered (1) signed/unsigned default-package mixing, (2) missing vecmath resolution due to overly broad javax parent routing, and (3) desktop image-reader/Graphics2D calls. The local derived artifact resolves the first; a narrow javax.vecmath child exception and verified dependency resolve the second. Three hash-bound TextureUtils methods use linked STB dimension reading and headless nearest/bilinear ARGB image scaling/copying. Genuine OptiFine rendering, configuration, terrain and resource logic otherwise remain upstream. Original bpo/bho class hashes are accepted only in the explicit M5 route; the original stop-task safeguard is retained.

No Forge+OptiFine, shader pack, OptiFine performance gain or PS4 compatibility is claimed yet. Vanilla stays separate. The working 1.20.1 optimized instance remains the launcher's standard default.

## Verification

`artifacts/launcher-optifine-reference-2.19-v1.json` binds the final native-image-compiled Java classes to genuine M5 title, original world creation, two actual world entries, Save and Quit, reopening, normal Quit Game, native 1080/F8 recovery and zero queried GL errors on the NVIDIA host reference. Official demo mode is used only for the isolated credential-free PC test; production still requires verified ownership and uses the existing authenticated identity. It is not an ownership bypass.

The old orphan-stop-race reproduction remains archived; the new source reruns the forced race and completes the original task only after server termination. Final Vanilla title/world/save/reload and options-backup/isolation references pass. Authentication/TLS rejection, native UI/input/default selection, genuine FO49 Knot/Mixin, graphics allocation rollback, upload ring, screenshots, archive bounds and source/archive preservation pass on PC. None are substituted for physical 2.19 testing.

Build commands: `python native/legacy-display-v219/build.py` binds a new legacy payload policy; `python native/launcher-v219/build.py v2` compiles the additive Orbis candidate. Package crypto, all extracted payloads, keystone preservation and full FTP readback must pass before delivery. Historical whole-engine clean-build provenance remains partial; exact new consumed sources, objects and payloads are bound in receipts.

## Physical test

Install only delivered 2.19. Select Minecraft 1.8.9 Optimized with keyboard/mouse connected and permit its initial official OptiFine download. Check 1080p/title and OptiFine version, then create a new separately named 1.8.9 OptiFine test world. Check terrain, sound, movement, Save and Quit, reopen and Quit Game. F8 requests 720p recovery. Do not open or copy a 1.20.1 save in 1.8.9 and do not reset existing worlds. Leave any failure visible with FTP enabled for the next targeted session archive. No performance or compatibility pass is recorded before the user tests it.

## Final package checks

Build ID `c62d398d-8413-47f0-8486-dadf096de212`. Package `G:/OrbisCraft-Builds/native-launcher-package-2.19/run-20261025T103755327967Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg` is 842,661,888 bytes, SHA-256 `08fbc3be919e61afff6d0e1c8ab99373652ceacb17d39cb6625d3c6c38dccf87`. Crypto validation and all 2,056 extracted files pass. `launcher-package-preservation-2.19-v2.json` confirms all 49 FO mod JARs and 17 standard-template files unchanged, with all 30 native archives matching 2.18. Seven expected non-source payloads change: executable, bridge, legacy Display facade, SFO and the three package readme/metadata/manifest files. No upstream OptiFine, derived Minecraft JAR, game assets, replacement controller mod or host world fixture is packaged.

The final consumed source hashes still match. All 367 source files in the frozen 2.18 handoff remain unchanged. A failed early legacy display compile lacked PointerBuffer on the reference classpath; the final facade adds the original LWJGL API for compilation and proves only Display.class changed. An early synthetic resolution fixture lacked the parent platform JAR; its final full classpath passes. Two parallel wrapper runs reached their binding step before the genuine Fabric combined receipt existed; they were rerun successfully after that dependency completed. The targeted new parser initially excluded v219; the versioned219 parser now accepts it and passes malformed-output/counter fixtures. These host-tool corrections do not alter the consumed native runtime or waive runtime checks.

Targeted collection for future 2.19 runs: `python native/launcher-v219/collect.py`; analysis: `python scripts/analyze-streaming-benchmark-219.py <archive> <absent-report.json>`. No account/vault/SaveData retrieval or remote controller operation is needed. Delivery is authoritative only after `artifacts/native-launcher-delivery-2.19-v2.json` records successful full-file remote readback. Collector/parser/final delivery documentation were finalized after packaging; runtime input hashes remain bound to the package.

## Verified delivery

Uploaded `/data/pkg/OrbisCraft-Launcher-2.19.pkg`. All 842,661,888 remote bytes were read back and SHA-256 matched `08fbc3be919e61afff6d0e1c8ab99373652ceacb17d39cb6625d3c6c38dccf87`. No console installation, UI action or game launch was performed. Physical 2.19 remains pending.
