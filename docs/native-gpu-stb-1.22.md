# GPU1.22: Java PNG and TrueType data on the native GPU path

The successful GPU1.21 run is retained in
`artifacts/gpu-window-console-1.21-success.json`. The user's quiet tone and
normal exit are recorded separately from automated PCM and lifecycle evidence.

The new candidate preserves that native/Java GPU and audio sequence. Between
the unchanged Java window and OpenAL workers it adds a bounded Java STB window
with two sampled frames: decoded PNG pixels and a readable Abel font canvas.
It verifies resource release, direct-buffer canaries, renderer identity and
native VideoOut acknowledgments. All workers finish before JVM destruction.

The JVM registry grows4057→4273 genuine entries. Registry capacity8192 and
all previous mappings are checked with the production resolver. The original
503 non-registry VM members remain identical. The LWJGL core JAR changes only
its native-library allowlist class; the bootstrap and both existing core/GL
runners receive the same new expected JAR digest and size.

Desktop codec/font tests execute actual upstream STB JNI, including malformed
font, missing-native and wrong-origin failures. Supplied JNI/EGL/video tests
execute the production C++ observer at malformed-buffer, canary, phase,
renderer, port and cleanup boundaries. The final ELF is independently checked
for4273 real function mappings, scoped OpenAL routing, worker call order and
32-byte TLS alignment. Abstract event-grammar tests remain clearly separate
from hardware evidence.

The package includes complete pinned LWJGL sources with STB, the licensed Abel
fixture and its SIL Open Font License1.1, exact source overlays, notices and
build receipts. Existing source-reproducibility qualifications remain explicit.

Console execution of this candidate is pending until its exact package/run
records pass the collector. A successful graphics sample does not establish
Minecraft compatibility, OpenGL conformance, useful FPS or shader-pack support.
