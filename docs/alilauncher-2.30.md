# AliLauncher 2.30 — layout repair and gentler touchpad

By **AliHashemYT** — https://www.youtube.com/@AliHashemYT

The user reported overlapping text/buttons on physical PS4 in 2.29 and requested slightly lower touchpad sensitivity. This update repairs native frontend layout; it does not change Minecraft, Fabric/Controlify, authentication, Java/C1, GPU/audio/networking code or world files.

## Confirmed causes and fixes

- The full instance header and Content/Logs/Screenshots tabs were rendered on Settings and browser pages. Settings actions and rows occupied the same coordinates as those tabs/header controls. Shared page geometry now reserves separate header, title, toolbar and content areas. Detail tabs only appear on detail pages.
- Discover/Browse labels were painted manually and then again by their buttons. The keyboard dialog also had several drawing paths for its buttons. Each visible control now paints its label once; dialogs use an explicit modal layer instead of painting the underlying page through it.
- Sidebar links and top-level shortcuts reused the same hit-test IDs. The header menu, Rename row, header cover and Change Cover action also shared IDs. Distinct IDs/values now give hover/focus the correct visible rectangle. The instance three-dot button opens Settings rather than unexpectedly opening Rename.
- Long titles, filenames, authors and labels lacked consistent text cells. Bounded text boxes now use stable font baselines, clipping and ellipses. Mod name/filename and author columns stay separate from action buttons. Last-played labels no longer encroach on Play. Text-selection highlighting stays inside its editor.
- The on-screen keyboard has a visibly labeled Space key. The three-dot menu uses an explicit centered icon so narrow-button text clipping cannot erase it.

Settings, instance details, mod/modpack browsers, version catalog, import/cover/trash lists, account/download pages and all naming/search/confirmation dialogs are included in the layout review. Existing functions and data paths are retained.

## Touchpad

Launcher pointer speed is **20% lower** in both axes (1320/720 logical units per full pad span, previously 1650/900). The optional stick-pointer fallback is reduced by the same proportion. Two-finger scroll sensitivity and tap thresholds are unchanged. Slide, tap/press/Cross, Square context, Circle back, the visible arrow and controller search keyboard remain available. Gameplay camera sensitivity is unchanged.

## Verification

`reference_layout.cpp` executes the actual native C++ renderer and shared hit geometry across **39 states**, including root/scoped pages, grid/list views, all dialogs, experimental creation templates, content categories and long-text fixtures. It checks:

- Unique `(ID, value)` pairs for every visible control.
- Every hit rectangle inside the 1280×720 logical canvas.
- Zero unintended control intersections. Parent-card/Play and parent-row/action containment are explicitly allowed.
- Actual page rasterization for visual inspection, including the previously overlapping scoped Settings and browser screens and the keyboard dialog.
- Header menu behavior and clickable creation controls.

The native touchpad/cursor tests retain click-release/disconnect/error/busy-state guards, both output-coordinate mappings, search-keyboard activation and actual Create-button actions. Their expected movement checks are updated for the lower speed. Existing native UI/content tests and the 74 service regression checks are retained.

PC results do **not** establish physical PS4 layout acceptance. The launcher still uses the existing 720p logical canvas and optional 1080p scanout scaling. Physical verification is pending on this package.

All runtime payloads and the complete Java bridge remain byte-identical to 2.29. Same `PSJV00004`, content ID, account keystone and persistent paths preserve existing instances, artwork, account state and saves. The rescue app and prior packages are unchanged.

## Build and handoff

New source: `native/launcher-v230`. Immutable baseline: `native/launcher-v229` and `artifacts/alilauncher-build-2.29.json` / `alilauncher-package-2.29.json`.

```powershell
python -X utf8 native/launcher-v230/verify_ali.py
python -X utf8 native/launcher-v230/build_ali.py
python -X utf8 native/launcher-v230/package_ali.py
python -X utf8 native/launcher-v230/deliver_ali.py
```

Receipts: `artifacts/alilauncher-{reference,build,package,delivery}-2.30.json`. These bind the actual native build, PC checks, package crypto/extracted files and full FTP readback. Sources/whole-runtime provenance limitations from earlier private development builds remain disclosed; this is not a claim of public-release readiness.

## Short physical test

Install only `/data/pkg/AliLauncher-2.30.pkg`. Use the touchpad to open an instance, its three-dot Settings button, Browse Mods/Add Content and Search. Check the Settings rows, page headings, mod rows and on-screen keyboard for overlaps; try the Space/Done/Cancel keys. Compare pointer speed with 2.29. Keep FTP enabled and report any screen/action that still overlaps. No world loading, reset or gameplay exercise is required for this UI test.
