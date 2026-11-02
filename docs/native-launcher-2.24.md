# OrbisCraft Launcher 2.24: 1.8.9 controller world-entry repair

2.23 reached Forge/OptiFine/Joypad's title, recognized Orbis DualShock 4, and failed entering both a new world and an existing world. Both archived game sessions report the same Java error. This candidate repairs that class-loader failure; physical verification is pending.

## Console evidence

Read-only FTP collection at 192.168.1.15:2121 preserved 56 files without errors:
`G:/OrbisCraft-Builds/native-launcher-console-2.23/all-20261031T165923868812Z/receipt.json`.

| Run ID | First title from process start | World-entry result |
|---|---:|---|
| 1793087598199813 | 112.131 s | New-world action, Java failure, exit -1 |
| 1793465451200158 | 77.613 s | Existing-world action, same Java failure, exit -1 |

In both logs, `Minecraft.func_71371_a` calls `NetworkManager.func_150722_a`. Mojang's Netty `Bootstrap` initializes `com.mojang.patchy.BlockingICFB`, whose interface `javax.naming.spi.InitialContextFactoryBuilder` cannot be resolved. Minecraft stops/saves the integrated server and writes a crash report before requesting exit -1. This is a Java crash-report exit recovered by the launcher. It is not evidence of a watchdog, heap shortage or native GPU fault. At exit the recorded GPU allocation, physical direct allocation and native thread-create failure counters are all zero.

The JNDI module is already packaged, hash-checked, resolved and assigned to the platform class loader. LaunchWrapper 1.12's URLClassLoader has a null parent; its existing `javax.` transformer exclusion only searches local URLs. Stock desktop Java puts JNDI in a different loader layout, so the previous host world test missed this platform-specific defect.

See `artifacts/native-launcher-2.23-outcome-v1.json`; all per-run original logs and native exit snapshots remain separately archived. Earlier optional mod-discovery warnings are not the terminal error.

## Repair and scope

`native/legacy-runtime-v224/NativeTweaker.java` delegates `javax.naming.` and `com.sun.jndi.` through the existing isolated parent to the real JDK platform modules. No JNDI stubs, Netty security bypass or swallowed successful-result substitution is used. Mojang's real BlockingICFB still installs.

Only the Forge native-tweaker payload changes behavior. The controller polling/facade payloads, all native runtime/GPU/JVM archives, standalone 1.8.9 Vanilla/OptiFine transformations, modern FO49/Controlify, audio, login, LAN stack and default modern profile are retained. Legacy heap remains 1536 MiB; modern heap remains 2048 MiB. No world/reset/import/migration is performed.

The separate controller instance remains `i-legacy189-controller` / “Minecraft 1.8.9 Controller”, with its own `game/saves`, `mods`, `config`, `options.txt`, screenshots and logs. Do not open 1.20.1 saves in 1.8.9.

## Verification

| Check | Classification | Evidence |
|---|---|---|
| 2.23 failure reproduced with the exact Orbis module-loader map | PC passed | `launcher-forge-naming-reference-2.24-v1.json` |
| Real Mojang Netty initializes; original JNDI blocker installed; vecmath remains isolated | PC passed | Same before/after test, old/fixed logs |
| Genuine Forge + M5 + Joypad title, new world, save, reopen, save, normal quit | PC passed | Host run `run-20261031T170807718760Z` |
| Sparse PS4 desktop class restrictions and unavailable Toolkit | PC passed | Same actual game test |
| Joypad selected/enabled throughout that game test | PC passed using a synthetic native controller boundary | `FORGE_REFERENCE GENUINE_JOYPAD_ACTIVE`; not a real DS4 claim |
| Native controller state/event/release/caching regression | PC passed | `launcher-joypad-integration-2.24-v1.json` |
| Actual DS4 gameplay with this repair | Physical PS4 pending | Manual test below |
| PS4 FPS/startup improvement | Unmeasured | No speedup claim |

Host fixture uses the actual Orbis JNDI loader assignment. Host desktop additionally needs its standard `java.datatransfer` and `java.prefs` modules; those two host-only assignments are documented in the fixture and never packaged. Real game test uses Windows graphics and a null audio device; it cannot prove PS4 GPU, audio or input behavior.

## Build and delivery

Build ID: `727f390f-39e8-484c-8075-9df898474747`.
Sources: `native/launcher-v224`, `native/legacy-runtime-v224`, `native/legacy-controller-v224` (unchanged controller payload reused and hash-bound).

Reproduce preparation/build: `python -X utf8 native/launcher-v224/prepare_repair.py`, then `python -X utf8 native/launcher-v224/verify_naming.py`, then `python -X utf8 native/launcher-v224/build.py v2` in a fresh absent output revision. Delivered receipts are immutable and scripts refuse their overwrite.

Build/package/delivery/preservation receipts are `artifacts/*2.24-v*.json`. The delivery receipt is authoritative for upload and complete SHA-256 readback; packaging alone does not mean installed or physically passed. Expected manual-install path: `/data/pkg/OrbisCraft-Launcher-2.24.pkg`.

No Minecraft, original OptiFine or Joypad binary is bundled. Existing separately hash-verified personal mod cache is reused. Previous source/packages remain available; no license redistribution permission is inferred.

## Minimal physical test

Install only 2.24; select the existing “Minecraft 1.8.9 Controller”. Open the 1.8.9 test world that failed in 2.23 (no reset or new world needed). Check DS4 move/look/jump/inventory, keyboard/mouse and audio briefly. Save and Quit to Title, reopen once, then Quit Game. Leave FTP enabled. On failure leave it visible and do not open another build until logs are collected.

The inherited standalone F8 reflection issue recorded in `native-launcher-2.22-outcome-v2.json` remains outside this repair. No resolution exercise is requested.
