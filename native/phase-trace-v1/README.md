# Bounded sampling of repeated VM phase diagnostics

GPU1.53/run2093572 hit its unchanged120-second worker deadline during the
existing official-client entry rejection check, before the network/EC/TLS
fixtures. The user saw a return home; that is not a successful TLS result.
Accepted1.52 completed at about106 seconds. The observer wrote and fsynced
every detailed VM phase, producing38099 and37178 Java-stage events respectively.

`phase_trace.c` samples only exact canonical `Zero VM phase N` diagnostics for
N0..4095. It keeps the first four occurrences and subsequent powers of two.
Every functional, runtime-gate, exception-wrapper, TLS, lifecycle, unknown and
noncanonical message remains durable through the original observer. Counters
are atomic and bounded to32KiB; saturation becomes visible rather than wrapping.
The VM, Java tests, payloads, strict receipt checks and120-second deadline do
not change. The observer is not part of Java or cryptographic computation.

Actual C tests passed1001229 edge/saturation assertions and eight-thread atomic
accounting over80000 calls. Replay of both real traces preserved every non-phase
checkpoint in exact order:38099→791 and37178→758 Java-stage messages. This
predicts fewer synchronous diagnostic writes; no target speedup is measured yet.
Exact source/tool/trace bindings are in `artifacts/phase-trace-reference-v1.json`.

`build-session.py` adds this object and its single call in the native stage
observer. Bootstrap/fault sources change identity only. The same VM/image,
4424 JNI entries,61 runtime payloads and TLS fixture remain in the new1.54
candidate. Do not promote a deadline return to success or remove mandatory
checkpoints. Completed sources/proofs are immutable; corrections use revisions.
