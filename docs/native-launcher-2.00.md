# OrbisCraft Launcher 2.00 — controller startup repair

Native base PS4, firmware 11.00; launcher PSJV00004. This is a focused candidate, not a claim that all launcher/modpack features are complete. Rescue PSJV00003 and original worlds remain available.

## Physical 1.99 evidence

All allowlisted diagnostic sessions are archived separately under `H:/PS4-Java-Builds/native-launcher-console-2.00/all-20261023T185305733674Z`. The collector directory name does not establish a 2.00 console run.

The earlier separate run1792780177321166 used Safe Mode and loaded four runtime entries. New runs **1792780600330619** and **1792780836327891** loaded **148 Fabric entries**, including nested libraries, from **49 top-level pack JARs**. Both loaded authentic Controlify1.6.0+1.20 and reached a stable title. The user reported no controller response with Safe Mode OFF.

Controlify loaded its config but never logged `Discovering and initializing controllers...`. Read-only in-memory configuration inspection retained only allowlisted flags, count and hash: `delegate_setup=true`, vibration onboarding false, desktop vibration natives false, zero controller records. The complete live configuration was not retained on the PC. Authentic upstream bytecode shows that this flag postpones discovery until Controlify's settings page. This is a confirmed startup configuration defect, not proof that every underlying input path already works.

The missing `com/sun/jna/orbis-x86-64/libjnidispatch.so` HID error is caught before the successful titles. It is not the terminal failure; no HID/SDL port is claimed. Bindings are in `artifacts/native-launcher-1.99-outcome-v1.json` and **v2**. Neither full-pack gameplay nor final normal exit for both runs is established by these captures.

## Changes

The user requested removal of Safe Mode. Its Settings row, automatic post-crash activation and Java empty-mods override are removed. Native selection writes the legacy flag as zero; Java ignores an old value of one. Existing recovery directories are left untouched. Individual mod enable/disable remains available in Content.

`fabric/ControlifyProfilePolicy.java` runs after genuine Knot/YOSBR preLaunch, before Controlify's client initialization. It is restricted to the validated launcher instance boundary and exact authentic upstream1.6.0+1.20 JAR/hash. Once per instance it sets:

* `delegate_setup=false`: enable upstream controller discovery at startup.
* `load_vibration_natives=false`, `vibration_onboarded=true`: use upstream GLFW without offering desktop SDL vibration natives.

The mod JAR, mappings and bindings are retained. Beside `game/config/controlify.json`, the migration preserves `controlify.orbis-2.00.original.json` and a hash journal `controlify.orbis-2.00.migration.json`. It uses bounded strict JSON, exclusive creation, forced writes and atomic replacement. Interrupted pre-rename transactions can resume. Backups are never overwritten, later user settings are retained, and malformed/unsafe/conflicting files fail without resetting them. Saves and account data are outside this operation.

`fabric/ControllerInventory.java` takes one census on the existing render-thread screen-transition hook: joystick presence, gamepad mapping and Orbis DS4 counts. No buttons, axes, GUIDs or serials are logged. This supplies evidence if discovery still fails. It does not replace Controlify or synthesize keyboard input.

The C1 VM, 2 GiB Xmx, boot image, AMD GPU/audio/network libraries, FO49 upstream JARs, shared Minecraft content and original instance data are retained. No renderer/world-generation/memory/authentication rewrite is included.

## Verification boundary

| Check | Result |
|---|---|
| 1.99 full-pack titles; no controller response | Physical logs and user report, outcome v2 |
| Current native UI/store selection, mouse/keyboard/controller actions, FO49 Play and legacy flag zero | PC passed |
| Java selection with old `safe=1` | PC: actual installed mods retained; no empty recovery directory created |
| Original backup, bindings/unknown fields, idempotence, later edits, interrupted update, malformed/conflicting/oversize inputs | PC transaction tests passed |
| Symlink transaction fixture | Windows could not create test links; rejection code present, dynamic branch not claimed passed |
| Genuine FO49 Knot/Mixin/preLaunch/resources and authentic GlobalSettings field names | PC passed; stops before Game Main |
| Exact final bridge hook order, native selection, unchanged upstream mod bytes | Build-bound integration passed |
| Strict TLS/auth, storage/input doubles, metadata/loading lifecycle, archive scope and engine preservation | Separate PC checks passed |
| 2.00 discovery/calibration, controller menu/world input, audio and save/reload | **Physical PS4 pending** |

The first concurrent PC HTTP interpreter test hit its unchanged two-second trusted-loopback HTTPS deadline. Its failure log is preserved. A fresh serial run passed interpreter and C1 with certificate/hostname rejection intact. No HTTP runtime or validation timeout was changed. No PS4 performance or controller improvement is inferred from PC results.

## Build and delivery

Additive source: `native/launcher-v200/`. Do not run copied historical dependency generators. Reuse archive-pool1.99-v2, VM1.97, FS-copy1.98, module1.95, resource-pool1.94 and FO-seed1.96 receipts. Run `verify_controlify.py`, `build.py`, the final native UI/metadata/directory/loading/preservation/file-budget/boot/archive/HTTP/auth checks, combined Fabric reference, resource/Controlify integration checks, input/shared/storage fixtures, then `package.py`. Check extracted own-app keystone and payloads before `deliver.py`.

Authorities: `artifacts/native-launcher-build-2.00-v4.json`, `native-launcher-package-2.00-v4.json`, `native-launcher-delivery-2.00-v1.json`. Delivery requires matching full-file FTP SHA-256 readback. The agent does not install/launch. Intended remote path **`/data/pkg/OrbisCraft-Launcher-2.00.pkg`**. No proprietary Minecraft client/assets are bundled; ownership, official downloads and strict TLS remain. Whole-runtime historical provenance is partial; public redistribution readiness is not claimed.

Manual gate: install only2.00, select Fabulously Optimized and Play. There is no Safe Mode setting. Check genuine controller discovery/selection/calibration, D-pad/buttons and both sticks at the menu. If usable, briefly open an existing disposable/test world, check movement/look/audio, Save and Quit and Quit Game. Do not reset worlds. Leave failures available with FTP enabled.

## Completed delivery

Uploaded and fully SHA-256 readback verified at `/data/pkg/OrbisCraft-Launcher-2.00.pkg`: 820051968 bytes; SHA-256 **f7380fda97e1db8d49e8b07284dd36f345f79732e1feafd0a628b473e5eba960**. Native build ID **622f8abd-cdc7-44d9-b9d2-c2101834f7ea**. All1803 payloads matched extraction; package crypto and own-app SaveData keystone checks passed. No console installation/launch was performed. Physical2.00 controller input remains pending.
