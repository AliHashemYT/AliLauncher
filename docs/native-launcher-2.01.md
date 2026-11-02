# OrbisCraft Launcher 2.01 — Controlify Settings crash repair

Native base PS4, firmware11.00. Additive source `native/launcher-v201/`; delivered2.00 is frozen. Launcher PSJV00004, rescue PSJV00003 retained. This is a focused repair candidate.

## Physical 2.00 result

The user confirmed controller input works, then the game returned home while navigating Settings. All allowlisted runs were archived separately, read-only, under `H:/PS4-Java-Builds/native-launcher-console-2.00/all-20261023T191120346712Z`. Primary game run **1792782440261918**, build **622f8abd-cdc7-44d9-b9d2-c2101834f7ea**:

* The2.00 config migration applied. The render-thread inventory found one joystick, one mapped gamepad and one Orbis DS4. The user physically confirmed control; this is a controller/menu milestone, not proof of world movement, reconnect or every binding.
* Real Fabric/FO reached its title. The observer then saw Controlify's ControllerCarouselScreen and `dev.isxander.yacl3.gui.YACLScreen`.
* The terminal exception is **`java.lang.NoClassDefFoundError: java/awt/Toolkit`**, from **`java.awt.Color.<clinit>(Color.java:277)`**, through authentic YACL `AbstractWidget.multiplyColor` and `TickBoxControllerElement.drawHoveredControl`. Minecraft reports **Rendering screen** and invokes JVM exit **-1**. The saved native fault record is empty. Interactive mode has no gameplay/menu deadline.
* Heap OOM is not in this fatal chain. No world/player was observed in this run; do not claim world/save testing occurred. The crash report is already included in the guarded Minecraft log. No account/vault/SaveData payload was retrieved.
* Two animated WEBP help previews also failed preparation because the explicitly limited ImageIO provider is unavailable. Upstream YACL catches these exceptions and removes the failed preview. Bytecode inspection confirms this path. It is separate from the fatal Color class initialization; no WebP/native AWT support is claimed.

Evidence: `artifacts/native-launcher-2.00-outcome-v1.json`, per-run log/exit/trace bindings and the read-only collection receipt.2.00's genuine Controlify configuration, mod files and original worlds remain intact.

## Repair

OpenJDK's unchanged Color class tries loading Toolkit native libraries even under headless mode. The PS4 image deliberately does not implement native desktop AWT.2.01 compiles the pinned public OpenJDK17 Color source with **only that initialization block changed**: require the already-configured headless mode and omit Toolkit/native-ID initialization. Color constructors, component arithmetic, alpha, brighter/darker, RGB/HSB conversion, validation and serial identity remain upstream.

One source-built `java/awt/Color.class` is installed as a **Fabric game-only `java.desktop` patch**, size/SHA-256 verified before VM creation. Account services and Vanilla remain unpatched. The working boot module image, C1 VM, GPU/audio/network archives,2GiB heap, FO49 authentic mod JARs and game content are unchanged. This does not create a fake Toolkit or claim Java2D, ICC/native painting, native image codecs or desktop windows work.

Controlify's2.00 migration source is byte-identical: it keeps the **2.00 backup/journal names** and does not redo onboarding, reset mappings or overwrite subsequent settings. Safe Mode stays removed. No custom controller mod is added and no original save is changed.

## Verification

| Check | Result |
|---|---|
|2.00 controller input, then Settings failure|Physical user report; exact Java crash and exit recorded|
|Pinned source blob, single changed initializer, only Color.class emitted|PC/source inspection passed|
|20,000 deterministic color vectors, alpha, RGB/HSB, components, brighter/darker, invalid inputs|Patched output exactly matches stock JDK; interpreter and normal host execution passed|
|Resource hash proves source-built Color class was executed|PC passed|
|Actual authentic YACL multiplyColor method on concrete checkbox type,2,048 cases|PC passed inside genuine FO/Knot/Mixin fixture; no game window or physical pass claimed|
|New patch restricted to headless Fabric; pre-VM hashes; old runtime/mods unchanged|Build-bound check|
|Native UI/input/store, auth/storage/TLS, archive, loading lifecycle and preservation|Separate PC receipts|
|2.01 repeated Controlify/YACL Settings navigation and controller input|**Physical PS4 pending**|
|Animated help previews / complete AWT|Unsupported; not claimed repaired|

The first boot-integration check detected stale collector regexes copied from2.00. The2.01 collector now explicitly includes v200/v201 and2.00/2.01 frontend stages; the check was rerun. This changed diagnostic collection only, not the compiled runtime. No new FPS/performance claim is made.

## Delivery and manual gate

Build authority `artifacts/native-launcher-build-2.01-v4.json`; color policy `launcher-headless-color-2.01-v1.json`; integration `launcher-headless-color-integration-2.01-v1.json`. Package/delivery authorities are `native-launcher-package-2.01-v4.json` and `native-launcher-delivery-2.01-v1.json`. Upload is established only by a matching full-file FTP SHA-256 readback. Intended path **`/data/pkg/OrbisCraft-Launcher-2.01.pkg`**. The agent does not install, launch or control the console.

Reproduce using immutable archive-pool1.99-v2, VM1.97, FS-copy1.98, module1.95, ZipFS1.94 and FOseed1.96, then `build_headless_color.py`, `verify_controlify.py`, `build.py`, build-bound checks, combined Fabric reference, resource/Controlify/color integration and package/keystone/delivery checks. Do not rerun historical copied dependency generators. Public-source color patch/legal files accompany the package; historical whole-runtime provenance remains partial. No proprietary Minecraft client/assets or account secrets are included and no public redistribution readiness is claimed.

Install only2.01 manually, select Fabulously Optimized and Play. Open the same Controlify Settings pages, move focus over the checkbox controls, switch pages and return to title several times. Report whether controller input and the menus remain usable. If successful, optionally make a brief existing test-world/audio/save check. Do not reset worlds. Keep FTP enabled and leave any error visible.

## Completed delivery

Uploaded and full-file SHA-256 readback verified at `/data/pkg/OrbisCraft-Launcher-2.01.pkg`: 821362688 bytes, SHA-256 **d886b968ea2f438e7ffecd88592e89c9bf8f5e3d35ea4bdea163f2289ba564b4**. Build ID **cd93c18c-ba98-45ae-be26-d1c1b36624bc**. All1814 payloads matched extraction; crypto, own-app SaveData key and source-built Color patch checks passed. No agent installation/launch. Physical2.01 menu repair remains pending; physical2.00 controller input remains recorded separately.
