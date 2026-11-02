# GPU 1.50: explicit network module initialization

This is the separate native PS4 FW 11.00 repair candidate after the
[1.49 crash](native-network-1.49-crash.md). It explicitly loads
`ORBIS_SYSMODULE_INTERNAL_NET` through the pinned OpenOrbis API before invoking
Net initialization. Nonzero module/init codes and failed pool creation stop DNS
and preserve their codes. The existing Java random-source observation remains
independent. The owned pool is released only after creation; its SDK destroy
API is void, so the record claims a returned call, not a cleanup status.

The production change is limited to the native network component and its
summary fields. Main/bootstrap/fault changes carry the new identity only. The
seven-module image, 128 MiB Zero VM, 4424 JNI bindings, all 59 existing compiled
Java payloads, GPU, STB, audio, input, TCP, ZIP/JAR and real Minecraft required-
options checks remain unchanged. No module unload or global NetTerm is added.

The source-patched host/JNI reference passed 21 cases, including failed negative
and positive module codes, DNS skip, independent random-source execution,
init/pool failures, Java exceptions, random I/O errors and canaries. Host Net
and module APIs are injected; they do not execute PS4 firmware. The exact-build
receiver passed 273 component failure cases and 1203 retained session-schema
checks. An automatic full console run and clean exit are still required.

Use `native/network-prerequisites-v3/build-session.py`, the selected
`native/gpu/window-delivery-v150/package.py`, then `stage.py` for checked
preservation and transfer. Record actual runs with `record.py`; the companion
`native/network-evidence-v150` helpers derive success or partial observations.
Never treat returning home by itself as a successful Java workload.

The independent eight-module EC image and unapproved trust-store candidate
are outside this package. The historical source-builder divergence and
dependency-license qualifications remain. No authenticated game/menu/world,
Fabric, JIT, secure entropy, TLS, frame-rate or shader-pack success is claimed.
