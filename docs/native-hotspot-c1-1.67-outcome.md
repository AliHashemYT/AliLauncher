# Expanded C1 1.67: arithmetic passed, first compiled exception failed

The user reports a crash from **PS4 Java C1 Test 1.67**. The saved evidence
identifies run **1825369**, build
`22a5dccf-fe89-4c29-8f76-de84fb40f23e`, package SHA256
`9bab73e12e2f473bd127df6edbe4c37a5a987074cc8f104f6e620c04fdfbc3be`.
The independently checked outcome is
`artifacts/c1-console-1.67-crash-v1.json`. Its ten raw records were retrieved
with stable double full reads under
`D:/PS4-Java-Builds/c1-console-1.67/run-20261022T030521086384Z/`.
Every raw hash, the delivered package and readback, the target ELF and the
exact validation sources/JAR/native objects were checked again.

## What actually passed

The separate 16 MiB code-cache permission/query/restoration/release gate passed.
All ten runtime gates and VM creation were reached, then the durable expanded
validation records show these completed phases:

| Phase | Actual checks | After native C1 inspection | Installed active C1 methods |
|---|---:|---:|---|
| baseline | 288 | 144 | `compiledInt(int,int)` |
| numbers | 496 | 496 | `compiledLong(long,long)`, `compiledFloat(float,float)`, `compiledDouble(double,double)`, `compiledConvert(double)` |

Each listed method has status **31**: resolved Method, installed nmethod,
compilation level 1, compiled by C1, and in use. The number phase covers long
arithmetic, floating arithmetic and conversions, including NaNs, infinities,
signed zero and conversion saturation. Both result records report code zero,
no pending Java exception and zero observed JNI thread-identity errors.

These are **784 phase checks**, including **640 performed after native C1
inspection**. They extend the first integer-method milestone from 1.66.
They do not establish full JIT compatibility or Minecraft performance.

## Precise first failure

The next durable record is `exceptions`, index 2, event `begin`. There is no
exception-phase result. HotSpot's fatal log reports:

- Signal **SIGFPE (8)** at `0x000000020a31d17a`.
- C1 compilation 24, `C1Validation.compiledDiv(II)I`, called by
  `C1Validation.exceptions()I+109`.
- Faulting bytes **`f7 ff`**, the x86 signed instruction **`idiv edi`**.
- Registers **RDX = 0, RAX = 19, RDI = 0**.
- VM elapsed time **1.480206 seconds** when the fatal error was reported.

The exact validation source first calls `compiledDiv(19,0)` inside a Java
`try`/`catch(ArithmeticException)`. The instruction and operands establish a
signed integer divide by zero. The expected behavior is a caught Java
`ArithmeticException` followed by the rest of the exception checks. Instead,
HotSpot reports an unhandled SIGFPE and terminates.

The fatal log records native `si_code` **2**, rendered as `FPE_INTOVF` by the
headers used to build its diagnostic printer. That rendered name is **not**
proof that the native PS4 event was integer overflow: the actual instruction
has a zero divisor. The platform signal-code classification and implicit
exception continuation are the next source-level investigation. This report
does not predeclare their implementation fix.

The fatal log's class-load filename contains this exact build ID and run ID;
its command line also records the intended `compiled*` compile-only filter.
The standalone native fault file is empty because that capture was restored
before VM startup; the nonempty HotSpot fatal report is the crash evidence.

## What did not run

No `objects`, `gc`, `threads` or `benchmark` begin record exists. There is no
successful validation finish, DestroyJavaVM, worker join or shell-exit marker.
The final bootstrap and summary files are missing, consistent with the fatal
termination before the code that writes them. The collector's long list of
missing completion evidence must not be described as many independently
observed failures: the first confirmed blocker is the compiled divide-by-zero
exception route.

No matched interpreter/C1 timing was produced. GC roots, reference barriers,
compiled worker safepoints, later JNI transitions and gameplay remain unverified.
The 1.480206-second fatal timestamp is neither completed-suite duration nor a
Minecraft startup/performance measurement.

Preserve the completed 1.67 sources, package and raw evidence. Correct the
confirmed exception-routing defect in a new revision, then retain the same
bundled tests so the next actual result can advance beyond this phase. Do not
remove the exception or manufacture a pass by skipping it. No console settings,
accounts, game files, saves or HTTPS validation were changed for this audit.
