# GPU 1.45 entry probe

New package/staging/receipt tools preserve all accepted GPU 1.44 components and
add an eight-check isolated invocation of official Minecraft 1.20.1 Main. The
unchanged client is an external hash-verified private input, outside the PKG.
Only `--help` is passed. Acceptance requires the precise missing-required-options
exception for accessToken/version, then URL-loader close and normal VM cleanup.
This is an entry compatibility check, not authenticated Minecraft or a world.

Build: native/minecraft-entry-diagnostics-v145/build-session.py. Compile/JNI host
checks: native/minecraft-entry-probe-v1. No game input exercise or remote control.
All actual source/payload additions are checked against the unchanged historical
1.44 package; previous Java/native workloads must still pass in the new run.
