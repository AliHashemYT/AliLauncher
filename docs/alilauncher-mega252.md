# AliLauncher Mega Dev 2.52 — physical C2 failure repair

AliLauncher — created and maintained by AliHashemYT.

## Physical result on November 20, 2026

The isolated Java 17 C2 and Parallel GC suite passed on the base PS4.
Installed app metadata identified PSJV00004 version 2.52. Run
`c2-252-1155386` passed divide-by-zero recovery before and after warmup,
object and array checks, and the four-worker calculation. The VM logged C2
compilation of all three exception-test methods. The Java workload took
1.645 seconds. The collector beans reported six young collections totaling
18 ms and one full collection taking 9 ms. Both the VM shutdown and worker
returned zero. The tester observed the launcher return.

The previous crash is archived separately under run `c2-251-1183862`.
Minecraft still uses C1. A matched Minecraft workload is needed to measure
the effect on chunk delivery and frame times.

## Build and test procedure

2.51's separate C2 test **failed on the physical PS4**. The launcher started
the native module, all runtime hashes passed, JNI_CreateJavaVM returned zero,
two C2 compiler threads ran, Parallel GC was selected and actual compilation
entries were recorded. The Java correctness suite did not complete.

At JVM uptime9.473s, an integer division in the interpreter raised SIGFPE with
native `si_code=2`. The instruction bytes were `f7 f9` (signed IDIV). The libc
header incorrectly labels1 as FPE_INTDIV for this native BSD kernel. The existing
handler checked1 and therefore missed Java's implicit ArithmeticException.
The fatal report later hit a secondary SIGBUS and its120s reporting deadline;
that secondary failure is not the first cause. No successful shutdown occurred.

The repaired signal handler recognizes native code2 only at signed IDIV, with
an optional AMD64 REX prefix, while retaining the existing Java-thread/state
guard and HotSpot implicit-exception continuation. Other arithmetic faults are
not hidden. The original floating-divide branch remains. Only this one
layout-identical C2 archive member changes. The same divide-by-zero test remains,
expanded with interpreted/warmed int and long divide/remainder, signed overflow,
object/array correctness and GC/worker tests. C2 and Parallel GC remain disabled
for Minecraft until correctness and shutdown pass on PS4.

The251 run also produced8MiB of synchronous native tracing. 2.52 disables that
verbose trace after module setup, retaining driver stage markers, bounded
JIT/GC logs, Java assertions and the fatal-error report. No PS4 speedup is claimed.

This PKG retains all Mega251 frontend/file-manager/runtime-download features,
the working C1 gameplay path, Java25 policy repair and all15/70 launch-contract
inputs byte-for-byte. The launcher footer still identifies the retained2.51
frontend; package version and the isolated C2 test logs identify2.52. New test
logs use `c2-252-<run>`; prior evidence is preserved.

USB detection is still **failed**, not passed: the251 storage service loaded,
resolved and initialized successfully, but device enumeration returned count0
and no content-bearing mount. PS4Xplorer visibility has not yet been reconciled
with this app's namespace. Java21/25 activation and actual26.3 title/gameplay
remain unverified. No additional gameplay performance claim is made.

Test manually: install2.52 as an upgrade; Settings → Java runtime status →
C2 + Parallel GC → Run separate C2 test. Allow3minutes. Report return to
launcher, PS4 error/Home or a persistent black screen; keep FTP enabled.
A return alone is not a pass: inspect compiled methods, Java correctness,
Parallel GC and DestroyJavaVM logs. Do not launch another build after failure.
Worlds, accounts and instances are not opened by this isolated test.

Upstream OpenJDK/Cyrene notices and GPL source provenance are retained from251.
The precise additional adaptation is in `native/runtime-next252/build.py` and
`orbis_fpe.h`; no upstream source ownership is claimed by AliHashemYT.
