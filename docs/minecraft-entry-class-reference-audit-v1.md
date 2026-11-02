# Cached Minecraft 1.20.1 dependency inventory

The read-only recipe native/minecraft-entry-audit-v1/audit.py produced
artifacts/minecraft-entry-class-reference-audit-v1.json. It scanned 7,436 classes
in the existing official client JAR after matching its 23,028,853-byte size and
SHA-1 0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838 against the previously pinned
official version metadata. The audit downloaded, executed and packaged no game
files. Local Fabric intermediary and Yarn 1.20.1+build.10 mappings supply class
labels; method names in the report retain the original names.

Of 493 referenced classes recognized in the host Java 17 module catalog, 440
exist in the six source-built target module archives and 53 do not. The host
catalog supplies names/module ownership only; its classes are not copied into
the target. Constant-pool references can be dormant or optional and are not a
startup call graph or 53 demonstrated blockers.

| Missing module references | Classes | Examples of referring code |
| --- | ---: | --- |
| java.desktop | 38 | Client sound metadata, dedicated-server GUI, image/world helpers |
| java.naming | 4 | RedirectResolver |
| jdk.jfr | 11 | Flight recording and profiling |

The selected Main, MinecraftClient, SharedConstants, SystemDetails, RenderSystem
and GlStateManager classes have no directly missing JDK class references in
this inventory. That does not establish their transitive runtime compatibility.
For example, SystemDetails references OSHI hardware queries, which require
their own platform behavior; the audit does not execute them.

A concrete next dependency is javax.sound.sampled.AudioFormat and its nested
Encoding class. Six client sound classes reference AudioFormat: AlUtil,
OggAudioStream, RepeatingAudioStream, SoundLoader, Source and StaticSound.
The old desktop subset has only two JavaBeans types. A separate source build
and host reference now exist; see java-audio-format-subset-v2.md. They are not
part of GPU 1.40 or an accepted console image.

The report does not inventory every third-party JAR, reflective class load,
native registration, resource, asset, service provider or dynamically selected
code path. It establishes no game startup, authentication, world, Fabric,
JIT, performance or PS4 result. The current target remains Minecraft 1.20.1.
