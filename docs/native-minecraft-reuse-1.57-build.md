# Minecraft startup:156 crash and157 repair

GPU156 was manually launched and crashed. Its exact run is2115413,
build ae429f3d-abe7-4dc2-8026-819f4322e478. The raw trace, driver log,
empty class-load/fault files and version-level VM fatal report are preserved.
The formal correction receipt is artifacts/minecraft-console-1.56-crash.json.
No Java classes, Minecraft Main, title screen or world ran in this attempt.
GPU154 remains the accepted411-assertion baseline, plus19 management checks.

## Exact observed failure

Native GPU/presentation prechecks returned successfully. The trace passed
all ten runtime gates, including the separate1GB direct-memory audit; success
of that audit is inferred from the hash-bound control flow into gate4, not
from a detailed audit snapshot. Actual heap initialization later stopped at
phase818, before the GC card-table initialization returned. The VM fatal log
states: native memory allocation failed to map16384 bytes, detail
"card table last card". It records the1024MB heap and the exact156 build/run
class-load filename. It is not evidence that Minecraft exhausted1GB of heap.

The original156 log reader incorrectly escaped dots in filename expressions
and looked for classes.log rather than the actual class-load.log. Its initial
empty capture is retained. record-v2.py retrieves the actual files and records
a trace-only incomplete startup instead of requiring a summary after a fatal
abort. The157 reader adds real filename fixtures, memory logs and associated
version-level fatal reports. No completed source/report was overwritten.

## Reproduced ownership defect

The scoped allocator kept the original reservation extent after HotSpot
trimmed alignment padding. Its lookup treated a fully released virtual hole
as a bad live overlap. A later anonymous card-table mapping could reuse that
space and have a valid16KB commit rejected before the OS adapter was called.
The target fatal log does not contain the guard address, so this exact target
address reuse remains an inference, supported by the deterministic regression.

The actual old production core and glue reproduce errno22 for a card-table
page in reused padding, with zero anonymous protect calls. Corrected bodies
commit/protect/read back/reset/release the same real host pages successfully.
A second direct mapping can also reuse fully freed pages. Operations spanning
conflicting live owners still fail. Physical allocations remain tracked until
their last live mapping is released. Unknown/released virtual space delegates
to the established OS backend; no arbitrary fixed mapping is introduced.

The repaired core passes103 checks across13 cases, including previous failure,
canary, zero/reset, partial release and concurrency cases. Production glue
passes29 checks. The old/new reuse regression passes27 checks. These are
Windows page tests with injected public kernel interfaces, not proof that the
console issue is fixed.

## Bundled157 candidate

157 retains the complete original Minecraft1.20.1 built-in demo launch from156:
all63 Java runtime payloads, signed client,43 libraries,3575 asset objects,
launch arguments and48 immutable preflight hashes. No input exercise is needed.
The eight-module Java image and all510 VM archive members are unchanged from156;
only the two scoped allocator objects, version identities, and a narrow
observer change. Mesa/LWJGL/input/audio/network code and411 existing assertions
are retained. No authentication or certificate validation bypass is added.

The observer wraps only five project JVM-memory functions. It preserves return
values, flags and errno, emits the first four operations of each kind and all
failures, and writes serialized per-run memory JSONL. It does not interpose
on global mmap or malloc. It passes26 checks and200000 concurrent wrapper calls
on host. A durable heap snapshot is now written before/after the1GB audit,
so a pre-Java failure can preserve the allocator state without a final summary.
The157 reader passes284 typed/schema/filename/rejection checks.

Final ELF disassembly checks confirm all actual observer call routes and the
unchanged VM/archive/image. The real signed game has reached its actual title
screen in the Windows reference, including the production JNI exit adapter.
This remains a reference result; no PS4 title, world, JIT, shader compatibility,
controller-mod gameplay or usable performance result is accepted.

## Run and continuation

Once delivery is verified, install PS4-Java-GPU-Probe-1.57.pkg and launch once.
The automatic run retains900 seconds total and780 seconds for title observation.
Leave keyboard/mouse connected but do not repeat an input exercise. Report the
actual Minecraft title or the crash/return outcome, and leave FTP enabled.
No remote control, system DNS, firmware, account or existing game-option change.

Use native/gpu/window-delivery-v157/record.py after this run. It preserves
v157-N-memory.jsonl, trace/driver/game/class-load logs and an associated
hs_err_gpu1.57.log. A return home is never accepted as a title result alone.
All completed sources/builds/reports are immutable; new fixes use new revisions.
Public redistribution/reproducibility qualifications remain unchanged. Original
game files/assets remain external to the PKG and no GitHub publication occurs.
