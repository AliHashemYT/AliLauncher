# First verified HotSpot C1 Java method on the PS4

PS4 Java C1 Test **1.66** passed its bounded integer-method test on the user's
real base PS4 running firmware 11.00. The user reports that it returned home.
The run is **1716308**, build `844744df-ec64-4317-97fd-05a10fdc9c86`, package
SHA256 `0271a7253aaa8506329b8f7a0d20bba8bfb60ff4e0a1ebd6c805dadab3046d07`.

The independently checked evidence is in
`artifacts/c1-console-1.66-success-v1.json`. Stable raw console records are
preserved under
`D:/PS4-Java-Builds/c1-console-1.66/run-20261022T015945389039Z/`.

## What passed

- The separate 16 MiB code-cache permission gate returned zero. Both endpoint
  queries reported read/write/execute protection, canaries and address
  containment passed, and restoring read/write protection and releasing the
  mapping succeeded. This permission gate alone did not execute Java code.
- All ten runtime gates completed. `JNI_CreateJavaVM` returned zero with an
  actual VM and JNI environment. The explicit heap was 64 MiB and the
  configured limits check passed.
- The native inspector resolved the real `C1Validation.kernel(int,int)` method
  and inspected its installed HotSpot `nmethod` under `CodeCache_lock` while in
  VM state. Status **31** records all five properties: method resolved,
  installed nmethod, level 1, compiled by C1, and currently in use.
- The Java validation returned **7**, with no pending exception. Its **144**
  arithmetic edge-vector checks passed. After warmup and the successful native
  method inspection, the 131,072-iteration, two-repetition loop produced the
  expected checksum **-42015391744**.
- `DestroyJavaVM` returned zero. The worker joined and the final shell-exit
  request carried zero. The fault record is empty. This is a successful
  standalone test and controlled application exit, not merely a return-home
  observation.

This is the first verified C1 Java-method milestone for this project on the
PS4. It is stronger evidence than the earlier generated native-code execution
test or a successful cross-link.

## What the timing means

The measured loop elapsed **32,199,964 ns**, or **32.199964 ms**, for 262,144
kernel calls. The exact VM option and captured VM output restrict compilation
to `org/ps4java/perf/C1Validation.kernel`. The surrounding `run()` method,
timing loops and reference computation remain interpreted. This measurement
includes interpreted loop and call overhead; it is not the isolated machine
code's execution time.

The 144 edge-vector checks occur before warmup and the native nmethod-status
inspection. They passed, but this run does not prove that every one of those
144 calls used compiled code. The subsequent benchmark's checksum is verified
after C1 is installed and in use. Expanded tests should exercise edge cases
again after compilation and explicitly inspect each required method.

There is no same-workload, same-configuration Zero comparison in this run.
Do not derive a speedup from the older 1.64 kernels, which used different
workloads and iteration counts. No Minecraft startup time, menu FPS, world
generation rate or gameplay performance was measured by this package.

## Diagnostic fields and remaining scope

`pollingBadProtectCode: 0` is not a failed negative-permission test. In the
bound safepoint source, `bad_page` means the deliberately inaccessible polling
page. That field records a successful `protect_memory(..., MEM_PROT_NONE)`;
the adjacent `good_page` was successfully made read-only. These successful
calls do not by themselves prove that a compiled safepoint fault is delivered
and redirected correctly.

GC stress, compiled object-reference liveness, write barriers, exceptions,
compiled/native transitions, multithreading, safepoint coordination and
deoptimization remain unverified on PS4. The standalone test did not launch
Minecraft or open a world. Inherited GPU/game summary fields describe unrun
tests and must not be interpreted as a regression or new pass.

The next gate is a short combined correctness and performance suite with
post-compilation edge cases, objects and arrays, exceptions, actual GC and
thread/safepoint checks, plus a controlled interpreted/compiled comparison.
Only after these checks should the C1 runtime replace the preserved Zero
runtime in the Minecraft application. The known working menu, GPU rendering,
mouse/input implementation, game files and saves remain preserved.
