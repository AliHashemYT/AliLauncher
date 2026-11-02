# AliLauncher 2.28 — by AliHashemYT

Native frontend upgrade for base PS4 firmware 11.00. This is a physical-test candidate, not a claim that the new UI has passed on console.

The app keeps title ID `PSJV00004`, content ID `IV0000-PSJV00004_00-ORBISCRAFT000000`, the existing SaveData keystone, `/data/ps4java/launcher/v1`, and the standalone rescue app. Branding changes do not migrate or rename existing profiles/worlds. The frozen 2.27 final-v8 package remains the rollback baseline.

## Delivered implementation

The actual C++ native renderer implements a left navigation sidebar, search, grid/list library, sorting/filtering/groups, cover cards, instance header/Play/duplicate/version controls, Content/Logs/Screenshots tabs, and instance-specific Mods/Data Packs/Resources/Shaders/Worlds categories. The creator panel uses the exact owner-supplied `H:/JAVA PS4/Icon.png`, derived non-destructively, and a QR for https://www.youtube.com/@AliHashemYT. CurseForge screenshots are layout references only. No CurseForge logos, advertising or proprietary illustrations are used.

There are six selectable original/owner-art cover options. PNG/JPG imports come from USB root (`/mnt/usb0` or `/mnt/usb1`) or `/data/ps4java/launcher/v1/imports/images`. Decoding happens on a bounded background worker; center-cropped cached thumbnails composite into the native frame. Images are limited to 16 MiB, 8192 per dimension and 16,777,216 pixels; decoder allocations are capped separately. There is no arbitrary remote filesystem or credential-file picker.

Per-instance appearance lives in `instances/<id>/appearance.ini`, with a content-named `cover-<hash>.png/jpg` beside it. It is separate from the strict historical `instance.ini` format so rollback builds can still read the instance. Rename keeps the same ID. Clone and instance export/import preserve artwork and grouping. Built-in artwork is only a fallback and never overwrites a selected custom image. Fresh templates contain no benchmark worlds/player data.

Content rows use installed files, including disabled mod JARs. Fabric `fabric.mod.json` and Forge `mcmod.info` supply names/authors/versions/artwork when available. Missing authors/icons remain unavailable rather than invented. Pack icons come from their `pack.png`; worlds use `icon.png`; screenshots preview the real image. Modrinth browser/pack artwork uses permitted HTTPS metadata/CDN URLs with bounded image retrieval. Downloaded executable content retains the existing verified hash/size checks and transactions.

Mod enabling/disabling and dependency-aware installation reuse the existing worker. Update checks are explicit; only known repository updates enable the update control. Checkboxes select mods for Update Selected; with no selection it updates all eligible managed mods. Each mod/dependency transaction commits atomically; a multi-mod update can retain earlier successful transactions if a later one fails. Local/unmanaged JARs require their original source for updates. Repository compatibility does not mean PS4 verification.

Resource/shader/data-pack ZIPs can be imported from USB root or `imports/content`. Data-pack import first selects the target world within the selected instance. Availability toggles rename files with `.disabled`; these indicate file availability, not that a pack has been selected in Minecraft's in-game pack settings. Removed mods/content/worlds go to instance `content-trash` with restore metadata. Restore refuses to overwrite a current item. Instance removal remains recoverable in launcher `trash`. Active-game writes, symlinks, path traversal, archive escapes and oversized entries are rejected.

Import accepts `.mrpack` and `.ocinstance.zip` from launcher imports/exports or USB root. Packs always create separate instances and preserve the existing game/runtime protection rules. Backup/export excludes temporary `mods.previous` transaction folders (the new round-trip test found and fixed that historical mismatch). Saves and selected covers are included. Large exports retain the existing 512 MiB compressed / 4 GiB expanded safety limits and report an error if exceeded.

Create shows five PS4-tested profile families by default: Fabulously Optimized + genuine Controlify 1.20.1; Vanilla 1.20.1; Fabric Custom 1.20.1; Vanilla 1.8.9; Forge + optional user-obtained OptiFine 1.8.9. `Show untested versions / templates` reveals experimental templates and the full official catalog. Arbitrary additional Fabric/Forge mods are not implied to be tested. Existing compatibility labels are preserved instead of being silently promoted. OptiFine is not bundled. The complete official catalog remains live-refreshed by the existing Mojang service, with unsupported runtime versions labeled honestly.

The library preserves the existing `i-bench204-fo` startup preference. Users keep their existing instance names. UI credits, app title, loading/failure/sign-in screens, package credits and source notes identify AliHashemYT. Original OpenJDK/Mesa/Fabric/Controlify/other upstream ownership and licenses remain intact; attribution cannot prevent copying.

## Input and display

- Mouse: real visible cursor, hover/focus outlines, left-click actions, right-click instance/content menus, wheel navigation; text fields use the same coordinates as hit testing and drawing.
- Keyboard: native physical text editing, caret/selection, Backspace/Delete, Enter/Escape/Tab/arrows; existing USB hotplug logic is retained.
- DS4: D-pad/stick selects cards/rows; Cross selects; Circle backs out; Triangle plays from the library; Square clones there; L1 enters sidebar navigation. R1 enters the action toolbar; arrows cycle actual visible buttons and Cross activates the focused action. In Create, Square toggles untested templates. Naming/search has the controller keyboard.
- Launcher Settings offers 720p or 1080p VideoOut. The frontend uses a 1280×720 logical canvas scaled to the chosen scanout; **this is not a claim of native 1080p UI rasterization or a change to Minecraft's internal renderer**. Pointer scaling uses the physical output size. F8 or L1+R1+Circle requests 720p recovery; allocation/present failures also attempt recovery. Physical HDMI output and recovery need console testing. The default remains 720p.

## Runtime preservation and evidence

`build_ali.py` recompiles the frontend and only replaces `LauncherServicesWorker` / new `ContentLibrary` classes in the bridge JAR. All other bridge entries are compared byte-for-byte with 2.27; JVM, C1, Mesa/Zink/RADV, LWJGL, legacy runtime, audio, controller bridge and game adaptations are inherited unchanged. The launcher log producer is 2.28; unchanged game-engine log producers can still say 2.27. Do not confuse the two when correlating runs.

No Minecraft client JAR, proprietary assets, authlib or OptiFine is added to the package. Authentication/entitlement and downloaded game installations stay in the existing flow. Account storage paths and platform key remain unchanged. No tokens or private account data are read by this UI work.

| Feature | PC result | Physical PS4 result for 2.28 |
|---|---|---|
| Native card grid, list, detail layout | Actual C++ renderer executed and previewed | Pending |
| Shared mouse/keyboard/DS4 action paths | Native action harness executed | Pending |
| Verified preset gate | Five defaults / untested toggle tested | Pending |
| Custom cover/group after clone/rename | File sentinel and reload tested | Pending reboot test |
| Real metadata/icon projection | Actual JAR fixture parsed | Pending actual console list |
| Mod toggle, trash/restore | Filesystem acceptance passed | Pending |
| World trash/restore and isolation | Sentinel survived, traversal/active-game rejection passed | Pending; no real world removed |
| Backup/import with appearance | Round trip passed | Pending |
| Existing download/dependency/mrpack services | Existing regression suite passed | No new physical pass claimed |
| Login, game runtime, FO49/rescue preservation | Payload/JAR identity and keystone checks | Prior runtime passes; new handoff pending |
| Launcher 1080p scanout/recovery | Cross-compiled | Pending HDMI test |

PC fixtures are explicitly labeled in preview images and never installed on PS4. No PC result establishes PS4 FPS, HDMI correctness or mod compatibility.

## Rebuild and package

Use Python 3 with Pillow/qrcode, the pinned public OpenOrbis/LLVM/JDK tools already in `.deps`, and the archived receipts/dependencies referenced by the scripts. From `H:/JAVA PS4`:

```powershell
python -X utf8 native/launcher-v228/build_assets.py
python -X utf8 native/launcher-v228/verify_ali.py
python -X utf8 native/launcher-v228/build_ali.py
python -X utf8 native/launcher-v228/package_ali.py
python -X utf8 native/launcher-v228/deliver_ali.py
```

The generated original cover is retained in `assets/emerald-isles-original.png`; rebuilding does not require generating another image. Barlow font/OFL and stb_image's embedded dual license are included. Whole-runtime historical builder/source divergence is inherited and disclosed; this is a reproducible focused delta against archived 2.27, not a claim that the entire historical runtime can already be rebuilt from a clean machine.

Receipts: `artifacts/alilauncher-reference-2.28.json`, `alilauncher-build-2.28.json`, `alilauncher-package-2.28.json`, `alilauncher-delivery-2.28.json`. The package script checks crypto, ELF/SELF/TLS, same keystone, FO49, runtime identity and every extracted payload. Delivery uploads one new file and retrieves its complete bytes for SHA-256 verification. No installation or console control is performed automatically.

## Manual physical test

Install only `/data/pkg/AliLauncher-2.28.pkg`; open **AliLauncher by AliHashemYT**. Keep FTP enabled. Confirm the existing optimized instance/default and worlds remain. Try search/filter/grid/list using mouse/keyboard and DS4. Open a disposable instance, change its cover, rename/clone it, quit/reopen and confirm the cover persists. Use a small PNG/JPG in USB root for imported-cover testing if convenient.

In the copy, check real Mods/Resources/Shaders/Worlds counts and rows; toggle one optional mod and restore it before Play. Check Logs/Screenshots tabs, and test a recoverable removal only on disposable content. The original world need not be deleted or reset. Launch the working optimized instance, briefly check controls/audio, Save and Quit, then Quit Game and confirm return. Optional display test after saving: Settings → launcher display 1080p → 720p; F8 (or L1+R1+Circle) requests recovery if needed. Report the first failing action and leave it visible for separate session-log collection.
