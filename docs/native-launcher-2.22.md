# OrbisCraft Launcher 2.22 — OptiFine settings tooltip crash repair

Native base PS4, firmware11.00. Physical221 now verifies genuine OptiFine M5 title and world entry. The next candidate repairs its confirmed Video Settings failure; physical222 settings/high-distance stability is pending.

## Physical221 evidence

`artifacts/native-launcher-2.21-outcome-v1.json` binds the50-file/zero-error targeted archive under `G:/OrbisCraft-Builds/native-launcher-console-2.21/all-20261026T143751326525Z`. Both game runs1793024931214777 and1793025167221327 are preserved separately, alongside frontend records. Actual title times34.862 and35.199seconds; native presents/frames6,739 and13,927. Legacy attach/game-screen events verify world entry in both. The native modern-only worldAndPlayer flag does not cover this old client and must not override the legacy evidence.

Both terminal errors are `NoClassDefFoundError: java/awt/Toolkit`, from original `java.awt.Rectangle.<clinit>` -> genuine `TooltipProviderOptions.getTooltipBounds` -> `TooltipManager.drawTooltips` -> OptiFine Video Settings `ayb.a`, reported as Rendering screen. The JVM requests exit-1. This can happen while hovering a control before a render-distance update has been accepted. There are no recorded Vulkan allocation failures, physical direct-memory allocation failures or thread-creation failures in these runs; no gameplay deadline is enabled. The logged optional Launchwrapper transformer lookup is nonterminal: the game continued to title/world afterward. Do not misidentify that earlier optional reflection probe as the terminal failure.

Server saving/unload messages follow the error. This does not certify crash-safe save/reload of every user world. The collection did not retrieve or modify worlds, account vaults, tokens or SaveData.

## Repair

The existing headless java.desktop module patch gains three standard Java value classes: Dimension, Rectangle and Insets, compiled against the actual Orbis JMODs from pinned OpenJDK17 BSD commit4393b4c31a406bdf46aea1c092c1828846a5b962. Only the static Toolkit/native-init block is replaced by an explicit headless guard; unavailable JavaBeans Transient annotations are omitted. Constructors, geometry algorithms, original API descriptors, equality, hashing, clone and serialization are retained. Point and the existing geometry hierarchy remain their original linked classes. This provides geometry math, not a desktop AWT toolkit/window/widget implementation.

The classes live at `/app0/runtime/legacy189/headless-geometry/java/awt/{Dimension,Rectangle,Insets}.class` and are hash-checked before JVM creation. A single patch-module argument adds that directory only to the legacy game process, retaining the existing Color patch. Modern Fabric keeps its exact previous Color-only patch; account/services/modern Vanilla gates remain unchanged. The bootstrap modules image, HotSpot/C1 and all native archives are byte-preserved.

The221 relocated Dimension bridge is replaced with the original java.awt.Dimension API, keeping constructor/method compatibility with Rectangle. The STB dimension helper uses that original API again. The prior relocated class remains unused in the bridge for source/rollback continuity. No game-generation/render/save algorithms, render distance, heap budget, GPU allocation policy, input, networking, authentication or mod JARs change. The original signed downloads and genuine M5 derivation remain separate from the distributed PKG.

`native/launcher-v222/build_headless_geometry.py` pins the source and builds the math patch. Its generated source and GPL2/Classpath notices/licenses ship in the package. No native AWT call is fabricated or reported successful. Toolkit remains unavailable.

## Meaningful PC verification

`launcher-headless-geometry-2.22-v1.json` binds3000 randomized value/shape/rounding/overflow/clone/serialization cases. Stock JDK results match both interpreted and C1 execution with Toolkit deliberately unavailable. `launcher-geometry-integration-2.22-v1.json` binds the exact native argument gate, pre-JVM file verification and real upstream OptiFine references.

The actual previous221 Video Settings tooltip reproduces the Rectangle/Toolkit failure on PC. With the fix and Toolkit still unavailable, genuine M5 renders Video, Details, Quality, Performance, Animations and Other screens;101 controls are exercised per pass, once from title and again inside a world. Five screens have genuine tooltip managers. Upstream Animations has none, and is still rendered/tested; an initial fixture assumption that all six have managers was corrected, not treated as a runtime failure or silently skipped screen. Render-distance values10 ->16 ->12 ->8 are accepted by the real GameSettings API across actual frames inside a world. Two world entries, saving/reopening, normal Quit and native1080p/F8 resizing pass with queried GL errors0.

- Prior221 tooltip reproduction: `G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T144538674739Z`.
- Fixed222 genuine settings/world reference: `.../run-20261026T144705873259Z`.
- Vanilla world/save/reopen/quit with geometry patch and Toolkit unavailable: `.../run-20261026T144557531290Z`.
- Original pre-context error-report preservation: `.../run-20261026T144557530248Z`.

These use host graphics and OpenAL-null, C1/SerialGC/four processors/768MiB initial/1536MiB maximum heap. They do not establish physical PS4 FPS, audible sound or high-distance memory safety. No arbitrary render-distance cap or silent reduction is installed. All-class differential keeps Vanilla transformations byte-identical; the nine OptiFine Dimension references return to the original API. FO49/Controlify, controller-FPS fix, native renderer/audio/LAN, modern2GiB heap, default i-bench204-fo, original instance/save paths and rescue app are preserved. Other existing regression/security/crypto/extraction gates remain mandatory.

## Delivery and focused physical check

Build/package/delivery receipts use2.22-v2. Install only `/data/pkg/OrbisCraft-Launcher-2.22.pkg` after full-file readback verification. Open the existing Minecraft1.8.9 Optimized test world without resetting it. Hover over Render Distance, then change it gradually from the current setting to12 and16; revisit the other Video Settings pages. Report the highest value reached and whether it returns to the launcher. If stable, Save and Quit and reopen once. Leave any failure visible with FTP enabled and do not open an older build before collection. No new world, Vanilla retest or resolution exercise is needed. Never open a1.20.1 save in1.8.9.

No physical222 pass is claimed until that test. The repair addresses the evidenced tooltip exception; larger workloads can have separate memory limits and must be evaluated from their own logs. Historical whole-engine public clean-build provenance remains partial. Proprietary original/derived Minecraft and OptiFine JARs are not redistributed.

## Package validation

Build `e268b173-b423-4d5a-a7d2-bdbb3333b874`; local `G:\OrbisCraft-Builds\native-launcher-package-2.22\run-20261026T145117027322Z\IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`. Package 845,479,936 bytes; SHA-256 `aaf03370f3fce0bc1ba684d9ba9c7b80a89dffb99e745349a78618d4d3dbc7ee`. Crypto and all2,088 extracted-file checks passed. Exact three geometry classes/source/licenses verified; no reference-fixture bytecode ships. All323 frozen221 source files,49 FO mod JARs,17 default-template files and30 distinct native archives are preserved. Three geometry payloads are added; six expected non-source payloads change. Transfer status is authoritative only in `artifacts/native-launcher-delivery-2.22-v2.json`. Physical222 settings remains pending.

## Verified delivery

Uploaded `/data/pkg/OrbisCraft-Launcher-2.22.pkg`. All845,479,936 remote bytes were read back and SHA-256 matched `aaf03370f3fce0bc1ba684d9ba9c7b80a89dffb99e745349a78618d4d3dbc7ee`. No console installation, launch or remote input was performed. Physical222 settings/high-distance behavior remains pending the manual test.
