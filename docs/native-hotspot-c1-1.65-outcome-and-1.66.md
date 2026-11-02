# HotSpot C1: measured 1.65 outcome and bounded 1.66 correction

The user reports that PS4 Java C1 Test 1.65 returned home. Its actual run is
1694309, build `4b1bd6d3-66b5-4987-93f5-b3ec75a58012`, package SHA256
`ab589c742c9389cf9dd12fff8ecf583ebefdd343be1e5bb52699f6bba87d5377`.
Evidence is in `artifacts/c1-console-1.65-policy-refusal-v1.json`, with double
full-read stable raw records under
`D:/PS4-Java-Builds/c1-console-1.65/run-20261022T013750080422Z/`.

## What actually happened

The 16 MiB isolated code-cache policy check succeeded. Both endpoint queries
returned mode 7 (read/write/execute), its output canaries and address containment
passed, and restoring read/write protection and releasing the mapping returned
zero. That check did not execute generated Java instructions.

The VM then reached runtime gates 1 and 2. `JNI_CreateJavaVM` returned `JNI_ERR`
(-1), with no VM or JNI environment. No validation record, Java execution or C1
timing exists. The worker joined, and the shell-exit request carries error -1.
The fault file is empty. This is a controlled refusal, not evidence of a working
C1 VM or a recorded native crash.

The exact bootstrap requests `-Xmx64m`. The linked primitives inherited the
Minecraft policy requiring exactly 1024 MiB, alongside explicit 2048 MiB MaxRAM,
16 MiB compressed class space, 128 MiB metaspace and the existing SerialGC and
signal options. At gate 2 the 64 MiB heap fails that predicate. The old/new
predicate test executes the actual extracted expressions: the old policy rejects
the intended settings; the new policy accepts them. Other required settings
remain enforced. The inherited direct-memory audit also accepts only 1 GiB and
would be inappropriate for this small isolated VM.

## Correction in 1.66

This separate C1 test uses an explicit 64 MiB anonymous heap policy and performs
the real anonymous reserve/commit/guard/reset/release audit at that size. The
Minecraft allocator routes reservations below 256 MiB to this anonymous backend.
The 1 GiB-only direct-memory audit is not run or claimed by the standalone test.
The original Minecraft runtime, its direct-memory audit, game files and saves
are unchanged.

Every C1 archive member was checked: 570 remain byte-for-byte identical; only
`zero-hotspot-primitives.o` changes. The new ELF strictly links. A bounded JNI
`vfprintf` hook captures actual VM startup output in a run-specific file, capped
at 256 KiB, with truncation/contention counters and output error reporting. This
hook does not replace global stdout/stderr. Startup policy values and explicit
flag status are now included in the bootstrap record.

The code-cache gate, real x86 interpreter/C1 compiler, kernel's 144 edge cases,
checksum and actual installed, in-use level-1 C1 nmethod inspection remain. A
successful native permission check or successful shell exit cannot satisfy the
compiled-method result. Correctness requires result 7, native status 31, checksum
-42015391744 and a positive bounded measurement. The 180-second standalone
deadline remains; this package opens no Minecraft world.

Host verification includes 19 exact policy checks, 8 output-hook checks,
242 strict success-predicate cases, 14 phase-analysis tests and the preserved
19 JNI error/cleanup cases. These do not establish target VM startup, C1
execution, compiled-frame GC, safepoints, full Java compatibility or gameplay
performance.

## Delivery and next step

Package: `/data/pkg/PS4-Java-C1-Test-1.66.pkg`, title **PS4 Java C1 Test**.
Build: `844744df-ec64-4317-97fd-05a10fdc9c86`.
SHA256: `0271a7253aaa8506329b8f7a0d20bba8bfb60ff4e0a1ebd6c805dadab3046d07`.
The delivery receipt, once present, records complete FTP readback verification.
This remains a private development package; whole-binary historical provenance
and public redistribution qualifications have not changed.

The user manually installs and launches it once, allowing up to three minutes.
No typing or mouse exercise is required. Never remotely control the PS4.
After the reported result, run `python native/c1-session-v166/collect-v2.py`.
Use one FTP connection to `192.168.1.18:2121`. The dedicated codecache,
c1-bootstrap, c1-validation and vm-output records are authoritative. Inherited
GPU/game summary counters describe unrun tests.

If startup fails, preserve and inspect its real VM output and last phase before
another build. If compiled Java succeeds, the next gates are wider arithmetic,
objects, compiled/native transitions, exceptions, safepoints and GC before game
integration. The real world remains unverified. Existing native execution
progress counters from the previous turn remain implemented but unpublished;
they are not included in this standalone C1 package.

No account, firmware, system DNS or certificate-validation changes were made.
