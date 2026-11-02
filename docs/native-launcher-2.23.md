# OrbisCraft 2.23 — 1.8.9 OptiFine + genuine Joypad controller candidate

Native OpenOrbis PS4, base console firmware 11.00. This is a private development candidate, not a claim of physical controller verification or general Forge-mod compatibility.

## Preserved physical baseline

The user reports 2.22's Minecraft 1.8.9 Optimized profile is usable. The reply does not specify a highest render distance or establish a long stability benchmark. See `artifacts/native-launcher-2.22-outcome-v1.json` for separately archived console sessions. Keep `/data/pkg/OrbisCraft-Launcher-2.22.pkg` available for rollback.

The existing Vanilla and standalone OptiFine profiles, all saves, modern 1.20.1 Fabric/Fabulously Optimized 49-mod configuration, genuine Controlify, login, audio, networking, GPU archives and rescue PSJV00003 are retained. No world is automatically imported, copied, downgraded or reset.

## New separate experimental profile

`i-legacy189-controller` / **Minecraft 1.8.9 Controller** uses Minecraft 1.8.9, Forge 11.15.1.2318, genuine OptiFine HD U M5 and genuine Joypad/Splitscreen. Heap remains 1536 MiB; the modern profile retains 2048 MiB. It starts with an empty game directory, at:

`/data/ps4java/launcher/v1/instances/i-legacy189-controller/game/`

Its saves/mods/config/resourcepacks/shaderpacks/screenshots/logs are separate. A one-time marker prevents recreating an explicitly deleted starter. The proven modern default `i-bench204-fo` is not changed. Create Profile also offers the controller template; cloning retains the Forge/optimized selection without changing the original profile.

Play requires the existing verified Java ownership capability. It uses the normal fresh-process game handoff. No licensing/demo restrictions are removed from the distributed launch path.

The mod and OptiFine originals are **not bundled in the PKG**. The selected controller profile installs their hash-verified originals from a personal cache or the author's download workflow, into its own `mods/` only. Existing mismatched files are rejected rather than overwritten. User configuration is preserved. Default Joypad configuration selects the real GLFW name `Orbis DualShock 4`, device zero. If selection is needed, use Minecraft Options → Controls and select that device in Joypad's own screen.

## Actual upstream mod and provenance

- Author: [Joypad/Splitscreen download page](https://retro-hack.blogspot.com/p/minecraft-joypad-mod.html).
- [Upstream 1.8.9 source](https://github.com/ljsimin/MinecraftJoypadSplitscreenMod/tree/055d3e15a7772d57bccd3d5506f7b0192ded3243), reviewed privately at commit `055d3e15a7772d57bccd3d5506f7b0192ded3243`.
- Author-linked release: `https://www.mediafire.com/file/nur6xp6l410gug1/JoypadMod-1.8.9-11.15.1.1722.jar/file`.
- Original JAR: 157768 bytes, SHA-256 `068b372c337e7bf1a62ec18a308e76b04afe7b19bbbe3c2793e6fa4453d003df`.
- Actual Forge mod ID/version: `JoypadSplitscreenMod` / `1.8.9-0.21`. The artifact filename is not the mod's reported semantic version.
- No explicit upstream LICENSE was found in the reviewed branch. Do not infer broad redistribution rights. Upstream source/JARs stay outside our public source and PKG. The author-linked personal download is used; no custom Minecraft controller mod replaces it.
- [Controlify upstream backports](https://github.com/isXander/Controlify#backports) target 1.19.4 and newer. Modern Controlify remains untouched; its JAR cannot supply 1.8.9 support.
- OptiFine original SHA-256: `2739760a70fca6ae5c7dc817bcc6283f18f55e38fa23778da7f387a6b724b2c4`. Its [copyright](https://optifine.net/copyright) remains applicable. Genuine FML and OptiFine transformations run on the user's local game files.

## Platform work

`native/legacy-controller-v223/` implements the LWJGL 2 Controller/Controllers contract using the existing native GLFW/scePad gamepad path, with a reusable GLFWGamepadState and one snapshot per presented frame. Getters do not allocate/poll per button. Axis/button mappings, trigger resting values, POV, bounded events and release-on-disconnection are tested. No rumble/gyro capability is advertised.

An alternate Keyboard/Mouse facade exposes the old buffered fields that Joypad's genuine VirtualKeyboard/VirtualMouse use. The mod's actual input events, held states, camera deltas and cursor coordinates are merged with USB input. Only the controller profile selects this facade; the working standalone path keeps its original facade. This is a platform API adaptation, not a Minecraft controller mod.

Forge needed actual Java 17 compatibility repairs: its original object-holder/capability reflection relies on removed private reflection methods/Field.modifiers. Explicit holder fields are adapted before class definition and written using standard typed Field.set; the registry retains its discovery semantics. No Unsafe writes to initialized final fields or VM metadata are used. The exact Forge white-texture operation is implemented with the existing headless image codec instead of claiming full Graphics2D support.

The native early transformer performs Forge initialization repairs; a final transformer runs after OptiFine's cascading replacements so both sides use the same image ABI. Both original M5 and the reviewed FML-remapped TextureUtils inputs remain hash-bound. Existing Vanilla/M5 transformed game classes are byte-identical to 2.22, as checked by a full archive differential. Additional Forge mods using EnumHelper enum creation or unsupported desktop/native APIs remain unverified; this is not a general compatibility promise.

Architectural research reference: [lwjgl3ify-1.8.9](https://github.com/Nume704/lwjgl3ify-1.8.9) for predefinition object-holder adaptation; no implementation from that project was imported. Reviewed upstream/decompiled analysis stays in the private build directory.

## Evidence and limits

| Check | Result |
|---|---|
| 2.22 standalone OptiFine usable | User-reported physical PS4 result |
| Genuine Forge + M5 + Joypad title, world creation, save, reopen, normal quit | PC passed, including the final sparse-image-compiled adapters |
| Actual loaded Joypad ID/version and original M5 | PC logs confirm |
| Genuine Joypad virtual key/mouse hold, release, cursor and camera integration | PC passed |
| Mappings, cached polling, bounded queue, unplug releases and reconnect | Deterministic PC native-boundary fixture passed; not physical scePad evidence |
| Personal-cache installation, exact hashes, idempotence, configuration/save preservation and tamper rejection | PC passed |
| Native C++ profile creation, eight template hit targets, restart/idempotence and isolation | PC passed |
| Real PS4 Joypad controls, FPS, world/save, audio and Forge rendering | Pending manual test |
| Modern runtime/49 mods/native archives | Retained and PC regression checks passed; no new physical pass inferred |

Primary receipts: `launcher-joypad-integration-2.23-v1.json`, `launcher-joypad-install-reference-2.23-v1.json`, `launcher-legacy-controller-2.23-v1.json`, `launcher-legacy-failure-reference-2.23-v1.json`, `launcher-mesh-alignment-reference-2.23-v2.json` under `artifacts/`. The input fixture uses no physical controller and must never be packaged as native GLFW. The actual combined reference game uses legitimate private local files, no account credentials or online authentication claims; production ownership gates are unchanged.

The existing headless geometry payload remains exactly 2.22's. Native archives, C1 policy, renderer and modern controller batching are unchanged. No FPS improvement is claimed. The HTTP test's TLS request fixture has a bounded ten-second allowance for interpreter execution; its explicit short timeout, untrusted-certificate and hostname-mismatch rejection checks remain intact. Production TLS validation/timeouts were not changed.

## Build, package and manual test

Build entry: `python native/launcher-v223/build.py v2`. Exact consumed files/commands are bound in `artifacts/native-launcher-build-2.23-v2.json`. Legacy payloads are pinned in `launcher-legacy-payloads-2.23-v2.json`; the controller facade/backend builder is `native/legacy-controller-v223/build.py`. Existing immutable source-built Java/GPU artifacts remain dependencies; this does not claim the historical entire engine builds from a pristine checkout.

Package: `python native/launcher-v223/package.py`, followed by keystone/extracted-payload preservation checks and full-file FTP SHA-256 readback. Intended remote: `/data/pkg/OrbisCraft-Launcher-2.23.pkg`. Only a successful delivery receipt proves upload.

Install 2.23 manually, select **Minecraft 1.8.9 Controller**, and use its new clean 1.8.9 test world. Check DS4 menu navigation, movement/look, jump, inventory and held-button release alongside keyboard/mouse; save, reopen and quit normally. Use Joypad's Options → Controls device selector if needed. Never open or copy a 1.20.1 world into 1.8.9. Leave any failure visible with FTP enabled. Physical success is recorded only after the user's result and console logs.
