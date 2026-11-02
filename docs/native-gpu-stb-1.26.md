# GPU1.26 management integration candidate

The accepted GPU1.25 run2104232 combines actual Java GPU rendering, USB polling,
font/image presentation, audio submissions and clean shutdown.1.26 preserves
those component hashes and adds java.management before the Java window tests.

The module is compiled from pinned BSD OpenJDK17 commit
4393b4c31a406bdf46aea1c092c1828846a5b962. Two independently linked images match;
6443 existing resources are preserved and479 management classes are audited.
All9 management C translation units compile for Orbis. A private symbol name
separates its VM pointer from LWJGL; duplicate symbols are never suppressed.

PC validation executes the real management native bodies against host JMM,
performs17,782 registry checks, rejects3 malformed image/class configurations,
and inspects all4340 linked JNI entries/8680 relative pointers. The console probe
will execute19 automatic checks and record JNI outcome/exception class only.
Existing shader/texture/depth/font, polling, OpenAL and cleanup tests remain.

Initial management initialization, OS counters and the new image are not yet
console verified. No Minecraft/gameplay/Fabric/performance/JIT/shader-pack claim
follows from these candidates. No physical keyboard/mouse exercise is needed.
