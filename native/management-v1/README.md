# OpenJDK17 management integration

This component adds `java.management` to the native PS4 research runtime. It
retains Minecraft1.20.1/Fabric, Java17 Zero and base PS4 firmware11.00.

The module uses pinned BSD OpenJDK commit
`4393b4c31a406bdf46aea1c092c1828846a5b962`:330 Java sources produce479 classes;
all9 upstream management C units produce66 JNI methods plus the static library
initialization binding. Two three-module images match byte-for-byte, preserving
6443 resources from the previously source-built java.base/jdk.unsupported image.

`integrate.py` privately extends the accepted GPU1.25 VM registry to4340 entries.
It preserves503 VM archive members and8 management archive members. Only the
registry and the management initialization unit change. The latter compiles with
`-Djvm=ps4java_management_vm_state`, preventing collision with LWJGL's separate
global VM pointer. Source bodies stay unchanged; duplicate symbols are not
suppressed. The actual `JVM_GetManagement` implementation supplies the interface.

Build from the project root with the existing pinned local tools and retained
GPU1.25 prerequisites:

```powershell
python native/management-v1/build.py
python native/management-v1/integrate.py
python native/management-v1/test-native.py
python native/management-v1/test-integration.py
python native/management-v1/build-session.py
python native/management-v1/test-session.py
```

Completed candidate reports refuse replacement. Preserve existing reports and
use a new version for subsequent changes. Outputs live in fresh timestamped
directories under `D:/PS4-Java-Builds`; existing delivered files are unchanged.

PC checks cover real source management C bodies through66 registered native
methods against host JMM,17,782 production resolver checks,3 malformed image
cases, all4340 ELF table entries/8680 relocations, and4 real JNI session cases
(success, wrong result, exception and missing class). Host initialization occurs
before native rebinding; these results do not establish PS4 initialization,
thread/OS accounting or the new module image's execution on the console.

GPU1.26 runs19 automatic management assertions, observes the bounded JNI result
and sanitized exception class, then retains GPU/font/input/audio tests and JVM
destruction. The new image and probe JAR have size/SHA preflights. Its package
and receiver live in `native/gpu/window-delivery-v126`. No physical input
exercise is needed. Native Play stays locked pending actual game testing.

OpenJDK's GPLv2 license and per-file Classpath/Assembly exceptions remain
authoritative. Pinned upstream source notices are preserved. Whole-binary clean
source reproducibility remains unestablished because the existing runtime's
historical builder divergence is retained explicitly.
