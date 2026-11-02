# Load the native Net module before initialization

This separate revision preserves v2. `native_net.hpp` adds a checked call to
the pinned OpenOrbis `sceSysmoduleLoadModuleInternal` API with
`ORBIS_SYSMODULE_INTERNAL_NET`. Durable module markers precede Net init/pool/DNS.
All nonzero module codes skip Net and DNS; Java NativePRNG is still attempted.
There is no module unload or global NetTerm. Pool destruction remains a void
call, with its return observed rather than a fabricated status.

`build-reference.py` passed 21 actual host/JNI cases, using injected firmware
calls and controlled I/O for failure paths. Its unchanged Java JAR reproduces
byte-for-byte and the old binding is retained. The random helper is copied as
exact bytes. `test-receipt.py` passed 273 failure/grammar checks.
`build-session.py` replaces one native object plus version-only identity
sources. `audit-final.py` checks the actual final call sites and unchanged
imports/VM/image/Java fixture. These checks do not establish a hardware fix.

Completed recipes and reports remain immutable. Use a new revision for fixes.
See `docs/native-network-1.49-crash.md` and `docs/native-gpu-stb-1.50.md`.
