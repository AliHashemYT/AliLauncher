# Static legacy bytecode verifier

GPU1.30 reached all eight Minecraft dependency groups and returned normally,
but JOML failed with `java.lang.VerifyError`. Seven groups passed37 assertions;
the four JOML assertions were not reached. This is a partial result. The target
exception message was not captured.

The original JOML1.10.5 `Matrix4f` class has classfile major46. Pinned OpenJDK17
routes classes below major50 through its inference verifier in `libverify`.
The existing static runtime did not supply that library through its Orbis PRX
loader. Upstream reports `VerifyError` when the library cannot be linked.
This explains a likely missing dependency; confirmation needs a target run.

`build.py` compiles the unchanged upstream `check_code.c` for Orbis and builds
a host JNI library from the same source. Real host JNI tests verify four
original JOML classes and a valid major46 fixture, and reject wrong return type,
an invalid branch target and operand-stack overflow. The malformed host tests
use an isolated host process with its own automatic verification disabled so
the real C engine can inspect invalid classes. This flag never enters the PS4
bootstrap. No original library JAR is rewritten.

`build-vm.py` changes only HotSpot's inference-verifier symbol resolver to refer
directly to the real static engine. Its remaining source text is preserved.
The modern verifier,4347 JNI bindings, module image and all508 other existing
VM objects remain. The archive grows from509 to510 members. The new C member
uses real JVM metadata functions; no acceptance stub or verification bypass is
provided. The global PRX loader policy stays unchanged.

`build-session.py` creates GPU1.31 from1.30 with the new VM and fresh version/run
identity. It retains the same15 dependency JARs,41 assertions, management19 and
the original later GPU/input/font/audio/destruction paths. `test-link.py`
checks the actual final ELF's direct engine call, nonweak JVM metadata entry
points, retained modern verifier and unchanged existing objects.

Run the builders in that order with Python3 from the workspace root. Successful
canonical artifact reports are immutable: each builder refuses replacement.
The new delivery/check scripts live in `native/gpu/window-delivery-v131`, with
matching audio/STB/ELF checks. They must complete before a manual console test.
The new collector permits65536 typed lines within the unchanged2MiB bound;
the original1.30 collector and its trace-length rejection remain preserved.

The C engine retains GPLv2 with Classpath exception; the HotSpot source retains
GPLv2. Both use OpenJDK BSD commit4393b4c31a406bdf46aea1c092c1828846a5b962.
No proprietary SDK dependency is introduced. This component has PC execution
and Orbis build evidence only until a separate console receipt passes.
Minecraft gameplay, JIT, performance and full runtime compatibility remain open.
