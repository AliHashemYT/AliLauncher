# GPU 1.30: actual Minecraft dependency fixtures

The accepted combined hardware baseline is GPU 1.29, run 2124867, build
5be1ccdd-8ffe-46ad-a421-4c559189148e. Its strict receipt verifies management19,
native/Java GPU windows, PNG/font, automatic input polling, PCM output, joined
worker and clean Java destruction. The user confirms return home. There is no
Minecraft game/world, performance, conformance or new audible-tone observation.

This candidate adds source-built java.logging from the pinned BSD OpenJDK17
commit. Twenty-three source files plus eleven upstream property bundles produce
66 classes. The four-module image contains java.base, java.logging,
java.management and jdk.unsupported, all mapped to the bootstrap loader.
Two independent images must match. Every old image resource is preserved except
the generated loader-map family and two jlink metadata classes. The logging
module descriptor must match its generated JMOD exactly and preserve the source
descriptor's dependencies, exports, opens, services and uses. No host runtime
classes are copied. The existing VM changes only its exact image-size gate;
508 enabled members, the registry and all 4347 bindings remain unchanged.

The original19 management checks run first. The new fixture then exercises
15 official Minecraft1.20.1 dependency JARs in eight bounded groups: Gson,
Guava/failureaccess, Brigadier, fastutil, JOML, Netty buffers, Commons and
Mojang/SLF4J/Log4j logging. A pass requires mask255, exactly41 assertions and
eight empty failure-type slots. No game JAR, game assets or account is used.
The normal GPU/font/input/audio tests and Java destruction still follow.

PC checks run actual source logging (eleven memory-only assertions), management19
and the real libraries. The actual JNI session executes with a32MiB host heap;
ten cases cover success, missing classes, wrong mask/count, malformed arrays,
Java exceptions and repeat rejection. Local frames must close, and exception
messages are excluded. Fresh target ELF checks inspect the compiled call order,
4347 mappings and8694 pointer relocations. The receipt schema includes749
negative cases; it never accepts a manufactured full hardware success.

Packaging carries available publisher/embedded license and notice texts with a
hashed inventory. Fourteen library licenses are identified. The official
Mojang logging1.1.1 POM/JAR and observed source artifact contain no license
declaration; its status remains unresolved. This personal test package is
explicitly marked private and not ready for public binary redistribution.
Public repository/release work must keep fixture JARs separate and resolve the
inventory before publishing binaries. The full launcher is intended to obtain
official libraries through its download flow.

Console validation is pending. The test is automatic: no typing, clicking or
mouse movement exercise is required. Native Play remains locked. These fixtures
do not prove Minecraft startup, networking/TLS, file-channel I/O, Fabric, shader
packs, JIT or playable performance. Historical whole-build provenance limits
remain explicit.
