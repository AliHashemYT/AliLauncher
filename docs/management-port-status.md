# Management port status

GPU1.25 run2104232 remains the accepted combined GPU/input/font/audio console
baseline. Native Play stays locked for Minecraft1.20.1/Fabric.

The `native/management-v1` module and library work produced479 source-built
Java classes,67 native bindings, matching three-module images, real host JNI/JMM
checks and strict native linking. Those results were correctly scoped as PC
component checks. They did not establish that the existing PS4 JVM supplies JMM.

Final target disassembly exposed the blocker: `Management::get_jmm_interface`
unconditionally returns NULL. The VM compiler profile defines
`INCLUDE_MANAGEMENT=0` and `INCLUDE_SERVICES=0`. The new module image also needs
its exact size integrated into the VM's existing image gate, in addition to the
outer bootstrap SHA/size preflight. A consistent new VM is required.

GPU1.26's structurally valid package is retained as a held development artifact.
The upload/readback operation was interrupted and its own remote package was
renamed to `PS4-Java-GPU-Probe-1.26.pkg.held`; no console test is requested and no
accepted delivery receipt exists. See the separate held and withdrawal records.
Its staging entry point now refuses delivery while that hold exists.

`native/management-v2/build-services.py` compiled14/15 real service units. The
remaining upstream registration referred to `NMTDCmd` while native memory
tracking was disabled. `native/management-v3/build-services.py` applies a private
`#if INCLUDE_NMT` guard to that one diagnostic-command registration, preserving
the pinned source checkout. All15 service units now compile with management and
services enabled. Disassembly shows the version-conditioned return of the real
JMM interface, replacing the old unconditional NULL implementation in this
component experiment.

The subsequent V6 build recompiled all 509 VM members under one enabled
management/services profile. GPU 1.27 used that real JMM implementation and
passed build/link checks, but its console run stopped in `System.initPhase2`.
The [rejected console record](native-management-1.27-failure.md) is retained;
GPU 1.25 remains the accepted combined hardware baseline.

The expanded image had retained a base-only `ModuleLoaderMap`, which assigned
`java.management` to the application loader. A PC startup test now reproduces
the prohibited `java.lang.management` package error with those exact generated
classes. The corrected source-built map assigns all three selected modules to
the bootstrap loader; startup and the unchanged 19-check management probe pass
on PC. Two independent images match, 6,919 other resources are preserved, and
all 479 management classes remain unchanged. See
[`java-management-image-v2.json`](../artifacts/java-management-image-v2.json).

V8 binds that image to the existing enabled VM by recompiling only its exact
image-size gate; the other 508 enabled objects remain unchanged. GPU 1.28 is
being prepared from these inputs. The matching PC failure is strong evidence
for the cause of 1.27, but the exact console exception was not captured.
Native startup, management accounting, GPU/input/audio and destruction must
still pass on the PS4 before this module is called console verified.
