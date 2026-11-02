# JNI integration

`python scripts/build-jni-ps4.py` verifies the OpenJDK source files against the
pinned Git commit, generates native headers from the actual Java ZIP classes,
and cross-compiles Deflater, Inflater, CRC32 and Adler32 for Orbis LP64. The
archive is a class-library component, not a complete `libzip` or JVM. Its JNU
exception helpers still require class-library integration.

`jvm_runner.c` calls a real `JNI_CreateJavaVM`, checks Java 17, invokes the requested
main class with strictly decoded UTF-8 arguments, and destroys the VM after main
returns. The caller must save launcher state and hold the profile lock for the
entire call. Destruction waits for remaining non-daemon Java threads.

The PRX adapter resolves `JNI_CreateJavaVM` through native module APIs rather than
the SDK's incomplete `dladdr` path. A library remains loaded after any VM creation
attempt, including failed initialization: HotSpot can retain signal and TLS state.
The Orbis request must supply a nonreturning `exit_hook` that saves state, flushes
logs and requests PS4 shell exit. It handles Java `System.exit`; returning from
this hook would enter the JVM's ordinary process-exit path.

Arguments and Java exception messages are excluded from reports. Failure codes
cover lookup and execution errors; `MAIN_NOT_FOUND` also covers failed main-class
initialization/linkage. This layer does not make Java available on the PS4.

`python scripts/test-jvm-runner.py` runs six isolated processes against the real
desktop Java 17 runtime: compatibility/JNI tests, Unicode arguments, missing
class, thrown exception, invalid UTF-8, and a nonreturning Java exit hook.
`artifacts/jvm-runner-host-reference.json` records desktop evidence only.
