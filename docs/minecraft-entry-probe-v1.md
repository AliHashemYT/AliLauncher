# Isolated Minecraft 1.20.1 entry probe

This component advances beyond third-party library fixtures to invoking the
unchanged official client's Main method. It deliberately stops at required
argument validation: only `--help` is passed, and the exact expected observation
is MissingRequiredOptionsException for accessToken and version. No credentials,
placeholder tokens, profile, assets or game/world arguments are passed.

The eight checks validate the external file's size and SHA-256, absence of a
shadowing parent-loader Main, isolated defining loader, exact code-source path,
public static void entry signature, expected options rejection and loader close.
The fixture JAR contains only project test code. The client stays separate from
the diagnostic package and public source. Its bytes and official SHA-1 are
bound to the existing official metadata/reference before private FTP staging.

PC results:

- artifacts/minecraft-entry-probe-reference-v1.json: compiled against the actual
  seven target source modules; eight-check actual client attempt on Windows
  Java17 with source desktop/ZIP classes patched; six real jopt-simple rejection
  classifier checks; absent/wrong-size/shadowing inputs rejected.
- artifacts/minecraft-entry-session-reference-v1.json: actual production C++ JNI
  wrapper executed against the real fixture and wrong-count/throw/missing cases.
  Local frames close, repeat calls reject and exception messages stay outside
  the summary. These are host JNI results, not Orbis JNI execution.
- artifacts/minecraft-entry-host-loaded-classes-v1.json: 2286 observed host JDK
  classes compared to target archives. The reported differences include Windows
  platform implementations and generated method-handle/module classes; they are
  observations, not a proven target requirement or exhaustive native call graph.

The native 1.45 candidate keeps the accepted 1.44 image, Zero VM, native registry,
all earlier fixtures and GPU/input/audio implementations. A strict link and
compiled control-flow inspection place the new JNI call after ZIP and before
DestroyJavaVM. A separate client precondition verifies the exact file before VM
creation; Java checks it again before loading. The maximum Java heap changes
from 32 to 128 MiB based on a PC entry OOM, without claiming that sufficient for
the full game. All other worker/stack/deadline policy stays unchanged.

Console acceptance must require every prior gate, the eight new checks, trace
order, package/build/run identity, worker/VM cleanup and user-confirmed exit.
A return home alone is insufficient. If an unported dependency stops the test,
preserve the actual failure instead of substituting host behavior or a fake
client. Neither successful argument validation nor these PC results establish
Minecraft menu/world startup, authentication, Fabric, JIT or game performance.
