# Source-built AudioFormat metadata types

Selected recipe: native/audio-format-subset-v1/build-v2.py.
Report: artifacts/java-audio-format-subset-v2.json.
Fixture: native/audio-format-subset-v1/AudioFormatRuntimeProbe.java.

The unchanged AudioFormat.java source from OpenJDK commit
4393b4c31a406bdf46aea1c092c1828846a5b962 produces AudioFormat and
AudioFormat.Encoding. The separate java.desktop archive preserves the two
existing JavaBeans implementation classes byte for byte and exports the new
sampled-format package. Source GPLv2/Classpath notices are preserved. There
are no added native methods or audio-device implementations.

The fixture compiles against the actual source-built target module archives,
with the separate new desktop subset. A host VM patched with these emitted
source classes passes 32 assertions covering PCM sample/frame metadata,
endianness, wildcard matching, property snapshots/read-only maps, encoding
identity and text formatting. This is host execution, not PS4 execution.

Compilation of AudioFormat itself uses Java 17's compiler symbol catalog for
AudioSystem.NOT_SPECIFIED. Both the pinned source and compiler catalog are
checked to define that constant as -1. No AudioSystem implementation or host
class is copied. Actual emitted instruction listings are retained privately
and show no AudioSystem reference. All other class references close over the
actual target base and desktop subset.

The initial build.py attempt conservatively rejected a retained but unused
AudioSystem Class entry in the constant pool. Its failed D: run and recipe
remain unchanged. The selected v2 checks actual instructions before exempting
that exact unused entry. It does not treat arbitrary unresolved references
as harmless.

This archive is not a linked runtime image and is not integrated into GPU 1.40.
Future integration must link a new image, verify preserved resources/module
metadata, bind it to a new package and run the fixture on the PS4 alongside the
existing workload. No Ogg decoding, full sampled-audio API, AWT/Swing, Minecraft
startup or console result is established by this component.
