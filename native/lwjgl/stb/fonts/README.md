# Independent STB TrueType JNI probe

This directory adds a separate trusted-font candidate worker. It does not change
the existing `Ps4JavaSTBSession` worker, its 255 mask, the 215 STB native bindings,
console package inputs, GPU rendering, or console receipts.

The fixture is the **unmodified 35,220-byte Abel Regular TTF**, from Google Fonts
commit [`3b99d83d2625944fc0b8bd328d793fa819b92381`](https://github.com/google/fonts/commit/3b99d83d2625944fc0b8bd328d793fa819b92381).
Its SHA-256 is `8809dcad25318225052f88333e208c5aad4adcb7b2c934c135735ec19aa410b4`.
The matching [SIL OFL 1.1](https://raw.githubusercontent.com/google/fonts/3b99d83d2625944fc0b8bd328d793fa819b92381/ofl/abel/OFL.txt)
copyright and license remain in `fixture/OFL.txt` and are embedded in the probe
JAR. The reserved font name is Abel. No Windows font or game asset is used.

Run from the repository root:

```powershell
python native/lwjgl/stb/fonts/fetch-fixture.py
python native/lwjgl/stb/fonts/test-java.py
python native/lwjgl/stb/fonts/test-reproducibility.py
```

`fetch-fixture.py` verifies the pinned content hashes before saving either file.
It independently reads bounded SFNT tables to generate expected cmap, hmtx,
vertical metrics, head bounds, and glyf bounds. `test-java.py` recomputes that
metadata, binds the existing `stb-java-build.json` and `stb-native-build.json`
source-built outputs and their inputs, verifies the pinned LWJGL API/C sources
and BSD license, and compiles against the source-built Java 17 base classes.
Fresh outputs go under `D:/PS4-Java-Builds/lwjgl-stb-font-reference/`.

The independent `ps4-java-stb-font-probe.jar` contains
`org.lwjgl.stb.fonts.Ps4JavaSTBFontSession`, the approved font, its license, and
expected metadata. Its integration entry point is `static int run(String jar)`;
the argument must identify that actual JAR. The JAR's directory must contain
`lwjgl-orbis-core-3.3.1.jar` and `lwjgl-orbis-stb-3.3.1.jar`, with the existing STB
JNI available. It runs a joined Java worker and returns **511** only after all
groups pass. This entry point is prepared for later runner integration; it has
not been included in a PS4 package.

The actual PC run uses `-Xcheck:jni`, the source-built desktop core/STB DLLs, and
the Orbis Java loader configuration. It verifies:

| Mask | Verified behavior |
| --- | --- |
| 1 | Worker/API/core origin, exact fixture SHA-256, native initFont/header |
| 2 | cmap and exact independent glyph/codepoint hmtx and vertical metrics |
| 4 | Exact independent glyph/font boxes and empty/missing glyph semantics |
| 8 | Three glyphs at 16/32/48 px, allocated/caller/codepoint raster equality |
| 16 | Subpixel raster equality and antialiased coverage |
| 32 | 95-character ASCII atlas, rectangle non-overlap, advances, quads, UV bounds |
| 64 | Small atlas exhaustion and generated output-capacity/index checks |
| 128 | Truncated/modified fixture hash gate and safe native header negatives |
| 256 | Repeated init/raster hashes, balanced bitmap frees/PackEnd, direct cleanup |

Native integer, float, bitmap, structure, atlas, and row-padding guards are
checked. Two Java workers run per success case; corrupt-fixture, wrong-origin,
and missing-native cases must reject. Two further fresh builds must produce
identical worker/core/STB JARs, DLLs, and actual raster/atlas hashes.

STB TrueType parsing has no supplied input length. Arbitrary malformed font
bytes therefore never reach it: only the exact approved font reaches table,
cmap, outline, bitmap, or packing parsing. The fixed 32-byte negative header
tests use all-zero invalid magic and a zero-table SFNT. Inspection of the
pinned native source confirms those paths read bounded prefixes and follow no
table offsets. This is a fixture probe, not a general untrusted-font validator.

Evidence lives in `artifacts/stb-font-java-build.json`,
`artifacts/stb-font-java-reference.json`, and
`artifacts/stb-font-reproducibility.json`. They state PC execution truthfully.
**Native PS4 glyph execution remains pending.** No PS4, FTP, package, GPU, or
Minecraft integration is claimed. Explicit owned resources are balanced;
no process-wide native allocation leak detector is claimed. Recorded pixel
hashes prove PC repeat determinism, not cross-platform PS4 golden values.
