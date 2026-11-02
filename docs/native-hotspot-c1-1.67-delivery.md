# Expanded HotSpot C1 validation 1.67

## Confirmed milestone and remaining limit

The actual 1.66 PS4 run verified an installed, active level-1 C1 Java integer
method, a correct post-warmup checksum and successful VM destruction/exit.
See `docs/native-hotspot-c1-1.66-outcome.md` and
`artifacts/c1-console-1.66-success-v1.json`. Its 32.199964 ms timing includes
interpreted outer-loop overhead and is not a Minecraft performance result.

1.67 broadens that proof before any game integration. The same C1 VM archive,
64 MiB anonymous-heap policy, 16 MiB code-cache gate and AVX/FMA exclusions are
preserved. Only the standalone validation harness, explicit run identity and
native wall-clock observations change. The working Minecraft package, original
Zero VM, GPU/input adapters and saves remain preserved.

## Bundled tests

Seven durable phases record their beginnings and results separately:

1. Integer edge cases repeated after native C1 inspection.
2. Long, float and double arithmetic/conversions, NaNs, infinities and signed zero.
3. Warmed compiled divide-by-zero, null and array-bounds exceptions, followed by recovery.
4. Compiled object allocation, field/reference stores and Java/native transitions.
5. Actual weak/strong-reference GC checks, plus a confirmed old owner storing a
   confirmed young referent and retaining it through a measured young collection.
   Full-collection counts must remain unchanged during that bounded pressure test.
6. Two compiled Java workers with local-only roots and FP values across a real
   collection; heartbeat progress, synchronization, JNI identity coherence and
   bounded release/join are checked. The waiting loops contain no native calls,
   allocations or yields, so workers remain in compiled Java during the GC request.
7. Five alternating rounds of identical loop bytecode, one method confirmed C1
   and the other confirmed interpreted in the same x86/C1 VM. Both must match an
   independent checksum; sums and min/max timings are recorded.

Fifteen methods must each have an installed, active level-1 C1 nmethod before
their post-compilation cases and afterward. The reference loop must have status
1 (resolved with no installed compiled method). Native callbacks compare the JNI
environment's JavaThread with compiler and pthread TLS; any mismatch fails.
Native bootstrap timing also covers VM creation, validation and destruction.

The young-GC pressure is capped at 32 MiB cumulative temporary allocations.
The whole standalone test retains a 180-second recovery bound. A failed phase
stops the suite and preserves the error/last durable phase; incomplete output
cannot qualify as success. This test creates no Minecraft world.

## Verification and scope

Completed reference/harness source is bound by
`artifacts/hotspot-c1-validation-v8.json`. PC verification uses the project's
actual Java module image, interpreter and real desktop C1 execution, compilation
logs for all fifteen methods, identical loop bytecode, and cross-compilation of
the target JNI session and metadata inspector. Host mode explicitly skips native
target inspections and cannot produce a PS4 pass.

Final build: `artifacts/c1-standalone-build-1.67-v2.json`.
Build ID: `22a5dccf-fe89-4c29-8f76-de84fb40f23e`.
Package: `artifacts/c1-standalone-package-1.67-v2.json`.
SHA256: `9bab73e12e2f473bd127df6edbe4c37a5a987074cc8f104f6e620c04fdfbc3be`.
The undelivered earlier v7-linked candidate is preserved as build v1; only
the v8-linked v2 candidate is selected for delivery.

Additional synthetic JNI failure and malformed-receipt checks are recorded
separately: 228 JNI/cleanup/durability cases and 13 reader tests containing
3,352 evaluations passed. These are tests of the harness/receiver, never console
results. A delivery receipt records full FTP readback once the transfer completes.
All package payloads were extracted and checked, with SELF/ELF lifecycle/TLS and
package cryptographic validation. Historical whole-binary source-provenance
qualifications remain explicit; this is a private development package.

No full-game speedup, playable world, broad JIT stability or completed signal
fault-handler coverage is claimed. A same-VM interpreted/C1 microbenchmark is
not a Zero comparison or a prediction of Minecraft FPS. Successful GC with
compiled workers tests coordination and roots; it does not by itself count the
exact native polling-handler branch executions.

## Manual test and continuation

After the verified upload, manually install
`/data/pkg/PS4-Java-C1-Test-1.67.pkg`, launch **PS4 Java C1 Test** once and let
it finish for up to three minutes. No Minecraft loading, typing or mouse exercise
is needed. Report returned home, crash or black beyond the bound. Keep FTP
enabled at `192.168.1.18:2121`. Do not remotely control the PS4.

After the user's result, retrieve with
`python native/c1-session-v167/collect-v3.py`. This additive receiver requires
the final v8 records, exact package/build/run identity, stable raw bytes, code-cache
proof, ordered seven phases, actual method/GC/worker evidence and successful
creation/destruction/join/exit. Legacy GPU summary fields describe unrun tests.
Retain partial output and the first real blocker on failure. Preserve completed
sources/artifacts; corrections use new revisions. Do not repeat the earlier long
Minecraft loading test merely to inspect a C1 initialization problem.

Once the bundle passes on hardware, use its measured result to plan gradual
C1 integration and additional compatibility gates. Do not promote the whole game
to the new VM solely from an integer kernel or this bounded suite. Firmware,
accounts, system DNS and HTTPS certificate validation remain unchanged.
