# OrbisCraft Launcher 2.18 — legacy gameplay repair candidate

Native base PS4 firmware 11.00. This candidate changes the isolated Minecraft Java 1.8.9 route. Its physical results are pending. The 1.20.1 engine, FO49/Controlify, audio/LAN, C1 runtime, 2 GiB modern heap, worlds and rescue installation remain preserved.

## Physical 2.17 evidence

`artifacts/native-launcher-2.17-outcome-v1.json` binds all collected files to game run 1792916886231660/build e013e644-0dc1-4fae-a9af-27a3d3097b47. The official 1.8.9 client reached the real title and world. The user reports persistent terrain holes, slow screen changes and Save and Quit freezing. No stable-save/reload claim.

Original Main began at 29.076 s; the actual menu was observed at 192.941 s. Preparing spawn began at Unix ms 1792917209480 and player login at 1792917299303 (89.823 s apart, including preparation and connection, not a pure generation benchmark). Save and Quit logged server stop and all three dimensions at 1792917561886–1891. Display swaps then remained 11,517 while the observer continued for over 11 minutes. No terminal Java exception, native fault or GPU allocation failure is recorded. Last non-atomic direct census showed 2,234,777,600 bytes free and largest span 2,210,693,120 bytes; this is not a certified total application budget. The legacy heap maximum was 1,556,938,752 bytes.

The old observer did not sample Java stacks. The exact physical shutdown wait therefore remains inferred, not established from a physical stack dump.

## Repairs

- `native/legacy-runtime-v218/LegacyShutdown.java` handles an orphan integrated-server stop task only after the actual server Thread has TERMINATED. It executes the original FutureTask, preserves errors and interruption, and never skips saving, times out a responsive game, or runs server work concurrently. `LegacyRepairs.java` binds the single original stop wait to the reviewed SHA-256 of bpo; all other game behavior is retained. Forge-transformed classes are not silently treated as this verified Vanilla class.
- The class loader retains at most 96 verified local class JAR handles for its own lifetime rather than reopening and reparsing signed manifests for each class. Certificates/CodeSource, parent/child isolation, class bounds, close and exception behavior remain enforced. Archive opens/read timing are measured.
- The genuine Minecraft VBO chunk renderer is selected once per legacy instance, avoiding the legacy display-list chunk path. Existing options are backed up in `game/config/options-before-vbo-2.18-<hash>.txt`; only useVbo changes. Render distance, Fancy and resolution are retained. The migration marker lets later explicit settings changes persist. This is a rendering-path mitigation awaiting PS4 testing, not a proven low-level Mesa bug diagnosis.
- Read-only legacy frame, mesh build/upload, screen/world transition and sparse thread/CPU observations use fixed-size counters and 10/30-second summaries. They do not alter terrain, saves, render distance or game timers.

## Host evidence and limits

The real original client (official demo mode with no account credentials, isolated disposable PC worlds) is tested through title, world, normal Save and Quit, reopen and original Quit Game. A reference-only injection forces the server to finish its real save/shutdown immediately before the stop task is enqueued. The old wait remains stuck; the new guard completes that same original task and returns normally. This injection is never packaged.

Initial host title runs with the old per-class JAR reopening took 18.739–21.436 s; retained-JAR runs took approximately 3.0 s. The final sparse-image-compiled class run reached the menu in 4.090 s and saved/reopened the real demo world twice; 170+ VBO uploads and zero queried GL errors were observed in the related race/VBO fixture. These are host observations with a warm filesystem and NVIDIA OpenGL, not a PS4 speedup prediction or controlled storage benchmark. The new physical archive/frame counters will measure console behavior. The actual PS4 missing-hole cause and corrected VBO geometry still require console verification. No 1.8.9 Forge/mod/OptiFine compatibility is claimed.

## Manual physical check after verified delivery

Install only the delivered 2.18 PKG, select the same Minecraft 1.8.9 Vanilla instance and its existing separately created 1.8.9 test world. Check persistent holes and screen responsiveness, move briefly, Save and Quit to Title, reopen once and Quit Game. Keep keyboard/mouse connected and FTP enabled. Never open/copy 1.20.1 saves in 1.8.9. Do not reset original worlds. Leave a failure visible for separate logs. No resolution or long benchmark exercise is needed.

Build: `python native/launcher-v218/build.py v2`; strict package checks and full FTP SHA-256 readback are required before delivery. Exact artifact paths and final hashes are recorded in the build/package/delivery receipts. No package is claimed uploaded by this document alone.

## Final package validation

Build ID `e9b35d9d-aba0-49f8-9d14-44b8e6397507`. Local package `G:/OrbisCraft-Builds/native-launcher-package-2.18/run-20261025T091730700278Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`: 841,678,848 bytes; SHA-256 `f4d7777984e5ce336e1b02bf63a308fc2de8e5ce0e55aedf844c00be890b088f`. Crypto and 2,042 extracted payloads pass. All native archives, FO49 mod JARs and 17 template files are retained. Only six expected non-source files change from the delivered2.16 baseline: executable, bridge, SFO, metadata/manifest/readme. No proprietary Minecraft client/assets or substitute controller mod is packaged. Exact new source/object bindings are retained; historical whole-engine public clean-build provenance remains partial.

Host checks include the old-race reproduction, guarded normal save/reload, original VBO mesh uploads, settings backup/preservation, original GUI clipboard and logging, native UI/input/store/default selection, genuine FO49 Knot/Mixin integration, graphics rollback/ring/capture, authentication and certificate/hostname rejection. One accidentally invoked obsolete190 contract wrapper referenced a nonexistent218 contract; the current195 module/image policy is verified by `launcher-boot-integration-2.18-v2.json`. The obsolete wrappers now direct to that current gate. Source newline differences in copied controller policy are normalized for source comparison while final controller class bytes must still match the old proven build exactly. No failing runtime check was waived.

Host-only finalization, targeted collector/parser helpers and these delivery details were completed after packaging. They do not change the consumed native/Java runtime sources. Full remote readback status is authoritative only in `artifacts/native-launcher-delivery-2.18-v2.json`.

Preservation: all 30 linked native archives match the previous engine; all 49 FO mod JARs and 17 standard-template files retain their hashes. All 357 files frozen in the delivered2.17 source handoff remain unchanged. New helpers and host tests live only in the versioned2.18 directories. No console world/account/rescue data has been retrieved or changed by this development turn.

## Verified delivery

Uploaded `/data/pkg/OrbisCraft-Launcher-2.18.pkg`. All 841,678,848 remote bytes were read back and SHA-256 matched `f4d7777984e5ce336e1b02bf63a308fc2de8e5ce0e55aedf844c00be890b088f` (`artifacts/native-launcher-delivery-2.18-v2.json`). No console installation, UI operation or game launch was performed. Physical2.18 is pending the user's same-world terrain/transition/SaveQuit/reopen test.
