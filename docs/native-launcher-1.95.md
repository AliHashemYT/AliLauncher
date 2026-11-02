# OrbisCraft Launcher 1.95 — Controlify setup HTTP API repair

## Physical 1.94 outcome

The user saw Minecraft pass the red Mojang loading screen, reach genuine Controlify setup, then return to the native launcher. All collected sessions are preserved separately in `H:/PS4-Java-Builds/native-launcher-console-1.94/all-20261023T150403707427Z/`. Sanitized evidence is bound in `artifacts/native-launcher-1.94-outcome-v1.json`.

Game run **1792767100434933** discovered 78 Fabric entries, including nested mods. At **14:53:19** it initialized Controlify; at **14:53:41** upstream GLFWControllerManager discovered **Orbis DualShock 4**. At **14:53:43** it displayed SubmitUnknownControllerScreen. At **14:54:00**, its submit-button handler failed:

```
ReportedException: Ticking current controller
Caused by: java.lang.NoClassDefFoundError: java/net/http/HttpClient
  dev.isxander.controlify.gui.screen.SubmitUnknownControllerScreen.submit:150
  dev.isxander.controlify.gui.screen.SubmitUnknownControllerScreen.onSubmitButton:137
Caused by: java.lang.ClassNotFoundException: java.net.http.HttpClient
```

Minecraft requested JVM exit **-1**, wrote its crash report and returned to the launcher. The per-run native fault file is empty; no termination signal was recorded. This is a captured Java failure, not evidence of a native GPU crash, watchdog deadline or authentication failure. The responsive-render watchdog had disarmed. There were 2,846 completed frames; first observed frame was 77,804 ms after the native run began. No Fabric world/player was observed. Do not treat setup-screen FPS as gameplay performance.

The 1.94 resource fix survived resource loading: descriptor counts remained **220 after Knot, after all resource roots, and before Main**. Kernel soft/hard limits remained 13,952. The census still scans only 4,096 slots and is marked incomplete. This is progress through the prior failing boundary, not proof of an indefinitely leak-free game session.

Controlify's missing Orbis JNA/HID service was caught and its real GLFW fallback proceeded. Its virtual project GUID describes standardized DS4 arrays, not a physical USB vendor/product identity. It therefore can appear as unknown to the upstream HID identification database. This build does not spoof another controller's identity or replace Controlify. Optional animated WEBP help images also failed because the Orbis AWT/ImageIO codec provider is unavailable; those errors were caught, resource loading continued, and they are not the terminal stack above. Decorative images remain a limitation.

## Implementation

- Compile all 144 Java source files of **java.net.http** from the already pinned public OpenJDK 17 BSD source commit; verify each input against its Git blob. Package its real APIs and implementation as a modular JAR, with source and GPL/Classpath notices.
- Keep the exact PS4-proven **35,736,145-byte boot image and C1 VM archive**. No JVM/image regeneration, native engine rewrite or substitution of desktop classfiles/native libraries.
- Add the module to the standard external module path and explicit roots. Extend the existing source-built ModuleLoaderMap platform-module assignment, retaining bootstrap assignments. SHA-check the module and loader-policy class before JVM creation.
- Check the standard HTTP API's presence before starting Fabric setup. Missing APIs now fail at the checked boundary rather than after the user presses a setup button.
- Keep the authentic upstream Controlify **2.1.2** JAR and all existing mod/config payloads unchanged. Bytecode inspection identifies `HttpClient.newHttpClient()` followed by **synchronous `send()`**, not `sendAsync()`, in this release's submit method.
- Preserve the 1.94 bounded ZipFS pool, native launcher input, licensed startup and fresh-process game handoff, original native C1/GPU/audio/network archives, selected game directories and 2 GiB heap policy. No console world, account or rescue file is changed by this repair/delivery.

Tests never contact Controlify's report endpoint. No automatic controller-information submission is added. Its upstream optional form can be declined during setup. HTTPS certificate and hostname validation remain enabled.

## Verification and limits

| Feature | Current observed behavior / cause | Changed files | PC result | Physical PS4 result | Remaining gate |
|---|---|---|---|---|---|
| Mod resource loading | Prior archive-handle failure no longer stops startup | Retained 1.94 pool/loader hook | All 74 roots / 72 metadata reads; Safe Mode pass | 1.94 passed through resource loading | Sustained Fabric gameplay |
| Controlify setup | Submit failed on missing HttpClient | `build_http_module.py`, `build.py`, `fabric/FabricBoot.java` | Exact source module executes synchronous/async POST, redirects, timeout/refusal, trusted TLS; rejects bad trust and hostname | 1.94 controller enumeration/setup observed; 1.95 untested | Setup completion, actual gamepad gameplay |
| Runtime module loading | HTTP API absent from reduced runtime | External HTTP JAR, loader policy | Runs on a stripped host image without stock host HTTP module substitution, interpreter and C1 | Pending 1.95 | Native HTTP selector/TLS behavior |
| Authentic mod integration | Real Fabric/Knot/Mixin and upstream Controlify retained | API preflight only | Final bridge, actual mod roots/config and empty-mod Safe Mode pass | 1.94 setup visible; no world proven | Title, world, audio, controls, save/quit |
| Account, Vanilla, servers | Working 1.93/user baseline; no auth algorithm change here | None | Protocol/refresh/guards, JNI signatures, handoff, native UI and install rollback checks pass | Earlier physical login/server/Vanilla baseline | No new 1.95 physical pass claimed |
| WEBP help images / SDL HID extras | Optional image codec/JNA native unavailable | None | Not claimed fixed | Caught warnings in 1.94 | Separate platform work if required |

The Windows host fixture is JDK 17.0.16; pinned source is 17.0.20. The latter exports `jdk.internal.ref` to java.net.http, while the former's descriptor predates that export. The fixture adds **only that qualified export**, after asserting the actual Orbis base already has it. This fixture accommodation is not packaged. It neither changes TLS nor replaces the boot image.

Source APIs and loopback IO tests do not establish physical PS4 HTTP behavior, full Minecraft initialization, Controlify calibration or modded-world compatibility. There are no PS4 FPS improvement claims in this build.

## Build, evidence and next physical test

Source: `native/launcher-v195/`. Primary receipts under `artifacts/`:

- `native-launcher-1.94-outcome-v1.json` — archived physical failure.
- `launcher-modulepath-1.95-v1.json` — pinned source/module/policy.
- `launcher-modulepath-reference-1.95-v1.json` — source-module IO and TLS execution.
- `launcher-http-integration-1.95-v1.json` — exact upstream call site, synchronous POST/TLS checks and final native payload binding.
- `native-launcher-build-1.95-v1.json`, review/auth/boot/preservation v3, directory v2, input/shared/storage/FD v1, core actions v2.
- `native-fabric-combined-reference-1.95-v3.json`, `fabric-resource-integration-1.95-v1.json` — final bridge and unchanged pool integration.
- `native-launcher-package-1.95-v3.json`, delivery v1 — exact built bytes and full-file FTP readback when present.

Commands: `python native/launcher-v195/build_http_module.py`, then `build.py`; module, HTTP integration, Fabric combined, boot, account/native input/core and preservation checks; then `package.py`, `deliver.py`, `finalize.py`. All commands run from the repository root. Pool/source preparation is reused from immutable 1.94 with exact payload hashes. Do not regenerate the frozen VM/image as a workaround. Historical whole-runtime clean-build provenance remains partial; this is not a public-release completeness claim.

Package title **PSJV00004 / OrbisCraft Launcher**. Remote **/data/pkg/OrbisCraft-Launcher-1.95.pkg**. User manually installs and launches; no PS4 remote control. Keep the existing Fabric instance, keyboard/mouse connected and Safe Mode OFF. Finish normal Controlify setup; decline optional controller-information submission if desired. Report whether Minecraft reaches title. If it does, open an available test/existing world without resetting it, check controls/audio, then Save and Quit and Quit Game. No new-world generation is required. Keep FTP enabled and preserve failures for run-separated collection. The standalone rescue PSJV00003 and existing worlds remain intact.

Local package-v2 was not uploaded. Final package-v3 refreshes inherited delivery/source instructions to describe the actual HTTP repair and current build receipts; runtime payloads are unchanged.
