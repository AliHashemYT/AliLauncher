# GPU1.31: actual legacy bytecode verification

Accepted combined baseline is GPU1.29. GPU1.30 passed seven dependency groups,
but JOML major46 classes raised VerifyError before four math checks. Its original
collector rejection and complete raw evidence remain preserved.

This candidate adds pinned OpenJDK inference verification through a static
resolver. The actual C engine passes host JNI against four unmodified JOML
classes, accepts a valid major46 fixture and rejects three malformed fixtures.
Production verification stays enabled. All15 original JARs,41 assertions, image,
4347 JNI bindings and the later GPU/input/audio/destruction paths remain.

The new receiver allows up to65536 typed trace lines within the unchanged2MiB
limit; the earlier collector remains frozen. Expanded-bound and rejection tests
must pass before delivery. This is a private fixture package; unresolved Mojang
logging licensing still blocks a public bundled binary release.

No physical input exercise or remote console control. Source provenance retains
historical divergence qualifications. No Minecraft startup, world, Fabric,
JIT, performance, shader or conformance success is claimed. Native Play is locked.
