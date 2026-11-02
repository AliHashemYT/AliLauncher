# OrbisCraft Launcher 2.21 — OptiFine headless dimension repair

Native base PS4 FW11.00. Physical OptiFine title/gameplay remains unverified. The working Minecraft 1.8.9 Vanilla/1080p configuration and modern Minecraft 1.20.1 engine are retained.

## Confirmed physical 2.20 failure

`artifacts/native-launcher-2.20-outcome-v1.json` binds the targeted collection `G:/OrbisCraft-Builds/native-launcher-console-2.20/all-20261026T140532820876Z` and separate game run1793023099216644. Original initialization failed at `java.awt.Dimension.<clinit>` with `NoClassDefFoundError: java/awt/Toolkit`, called by genuine OptiFine `Config.getDisplayModeDimensions` / `Config.getDisplayModes` while constructing GameSettings. This happened before any game GL context, submitted flip or GPU allocation. The VM requested exit -1, rather than a gameplay watchdog, licensing failure or graphics OOM. The220 guard worked: the same first Throwable and actual crash report were saved instead of the219 secondary no-current-context JNI abort.

No account vault, token, SaveData or world was retrieved or modified by this collection. Private derived Minecraft/OptiFine artifacts stay outside the distributable package.

## Scoped repair

`native/legacy-runtime-v221/headless/Dimension.java` derives from pinned OpenJDK17 BSD source commit4393b4c31a406bdf46aea1c092c1828846a5b962, retaining its GPL2/Classpath notice and corresponding license files. It is a relocated value carrier: width/height, constructors, rounding, cloning, equality, hashing and Java serialization keep upstream behavior. Its desktop Toolkit/native-init block is removed; the JavaBeans Transient annotation unavailable in the linked image is omitted. It does not implement or pretend to provide a desktop AWT toolkit.

`LegacyClassMapping.java` maps references to that value type only when the existing genuine OptiFine mode is enabled. All original Vanilla transformed classes remain byte-identical to220. `LegacyOptiFineImages.java` uses the matching type for STB-read image dimensions. This covers resolution enumeration and texture-size consumers consistently, avoiding a second descriptor mismatch. No OptiFine feature or game error is faked, no exception is suppressed, and the220 original-error capture remains intact.

The original upstream OptiFine M5 JAR, genuine patcher/local derivation, pinned game downloads, ownership checks, vecmath, display facade, initial1080p/F8 recovery, VBO migration and shutdown-race guard are unchanged. No native archive/JVM/GPU backend, modern game method, heap budget, render distance, world/save algorithm, audio/networking, FO49/Controlify configuration or controller-FPS fix changes.

## PC evidence

`artifacts/launcher-headless-dimension-2.21-v1.json` binds exact sparse-image-compiled helpers, pinned source, interpreter/C1 value tests and a controlled reproduction of the physical error. With Toolkit deliberately unavailable, previous220 genuine OptiFine reproduces the same Dimension -> Config -> GameSettings startup failure. Candidate221 with the same genuine console-derived M5 runtime passes the actual title, native1080p/F8 framebuffer resize, two world entries, save/reopen and normal Quit, with queried GL errors0. It uses C1-only, SerialGC, four processors,768MiB initial/1536MiB maximum heap,16MiB class space,128MiB metaspace and64MiB code cache. Host OpenAL is null; this does not prove audible PS4 sound or PS4 performance.

- Reproduced previous failure: `G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T141423295024Z`.
- Fixed OptiFine, Toolkit unavailable: `.../run-20261026T141212107188Z`.
- Normal Vanilla title/world/save/reload/quit: `.../run-20261026T141212106672Z`.
- Preserved original-initializer error report test: `.../run-20261026T141313900851Z`.

The all-class differential records the exact OptiFine classes whose Dimension type references change, with no Vanilla class differences. Genuine FO49 Knot/Mixin, native launcher/input/account/TLS, memory/graphics rollback/upload-ring/screenshot and frozen-input preservation checks must pass for packaging. Reused pipeline-plan receipts deliberately retain earlier source paths; their bound bytes are checked against the unchanged current source, rather than claiming those plans were regenerated. Collector/parser tests include221, historical producer handling and malformed-output cases.

No PC test establishes physical OptiFine compatibility, PS4 FPS, shader support or Forge+OptiFine support. The first physical221 run must establish whether the confirmed startup blocker is removed and expose any subsequent real failure.

## Delivery and minimal physical test

Authoritative build/package/delivery receipts use2.21-v2. Install only `/data/pkg/OrbisCraft-Launcher-2.21.pkg` after full readback verification. Select the existing Minecraft1.8.9 Optimized profile and press Play once. Report title, return-to-launcher error or PS4 error. Leave FTP enabled and any failure visible without opening an older build. No Vanilla retest or world reset is needed. If the title opens, test only an existing1.8.9 test save or a separately named new1.8.9 world; then Save and Quit, reopen and Quit Game. Never open/copy a1.20.1 save into1.8.9.

The rescue app, original instance directories/worlds and default i-bench204-fo are untouched. Legacy heap1536MiB; modern heap2048MiB. Historical whole-engine public clean-build provenance remains partial; do not publish proprietary original/derived Minecraft or OptiFine artifacts.

## Package validation

Build `4b73508c-5e95-42ce-977d-4fb47afa4a10`. Local package `G:\OrbisCraft-Builds\native-launcher-package-2.21\run-20261026T141915532460Z\IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`, 843,841,536 bytes, SHA-256 `30ba6cce6a093af2003457164bee0bc4e9ebdf561817e6a53039c832094190d2`. Crypto validation and all2,071 extracted payload checks passed. All49 FO JARs,17 standard-template files and30 distinct native archives are preserved. The exact headless Dimension class and its source/license files are present in the extracted package; no reference-fixture bytecode is included. All317 frozen220 source files are unchanged. The new OptiFine type mapping is the only algorithm change, with no Vanilla transformed-class differences. Physical221 remains pending. Full delivery status must be read from `artifacts/native-launcher-delivery-2.21-v2.json`.

## Verified delivery

Uploaded `/data/pkg/OrbisCraft-Launcher-2.21.pkg`. All843,841,536 remote bytes were read back and SHA-256 matched `30ba6cce6a093af2003457164bee0bc4e9ebdf561817e6a53039c832094190d2`. No console installation, launch or remote input was performed. Physical221 OptiFine startup/playability remains pending the manual test.
