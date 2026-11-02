# GPU 1.46 candidate: consistent bounded heap policy

The actual1.45 run returned home after native patterns, but Java did not start.
Its bootstrap requested Xmx128m while the source VM explicitly required Xmx32m.
The runtime stopped at gate2; no Java or Minecraft entry result is accepted.
The original binary, delivery, raw records and rejected receipt are preserved.

This revision keeps the exact1.45 Java fixtures, source image,4424 JNI registry,
GPU/input/audio and separate official-client input. It selects a dedicated Zero
VM requiring explicit Xmx128m/MaxRAM256m and the same16MiB class-space/64MiB
metaspace caps and SerialGC/signal/stack options. MaxRAM is a bounded configuration
policy, not a physical/available RAM measurement. The mapping preflight ceiling
also rises from32 to128MiB; only two of510 VM archive members change. The other
508, including both verifiers, GC, JMM, signals and JNI, are byte-preserved.

The actual old/new startup bodies pass128 host checks with dependency injection,
including20 heap/RAM combinations each and the observed1.45 mismatch. The actual
mapping body passes39 host checks with real protection, decommit/reset/readback
and release through128MiB. A separate check compares actual bootstrap literals
to the selected VM constants and link, rejecting21 option drifts. These are PC
results; native128MiB mapping and VM startup still require console evidence.

The unchanged entry fixture only invokes official Minecraft1.20.1 Main with
`--help`, requiring the exact missing accessToken/version rejection. No credentials
or game/world arguments are passed. The game JAR remains outside the PKG.
No typing, clicking or repeated physical input exercise is required.

The receiver requires all old304 Java assertions, management19, entry8,
GPU/input/PCM cleanup, VM shutdown and confirmed normal exit. Native Play, JIT,
authenticated game startup/world/Fabric and game performance remain unverified.
The existing private dependency-license and historical source-provenance limits
remain unchanged.
