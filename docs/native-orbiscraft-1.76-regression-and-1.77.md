# 1.76 startup hang and 1.77 recovery

1.75 FINAL remains the physical gameplay/audio/LAN baseline. Do not deploy 1.76
again: it has a confirmed startup regression, before Java or rendering. Its
black screen is **not evidence about 1080p support**.

## Exact evidence and cause

Both available 1.76 attempts were separately collected over FTP and bound to
build `08c8203f-078b-49c4-a1fa-43f2db652616`, package SHA256
`cd1e13adc0fccea7694844745d4ec8f6b6bf6098d0a85890eaaa90394500c2d7`:

| Run ID | Last trace event, UTC |
| --- | --- |
| 1792679629176030 | VideoOut module initialized, 2026-10-22 14:33:49 |
| 1792679848708159 | VideoOut module initialized, 2026-10-22 14:37:28 |

Each has only the trace/header and driver/header. Neither reached fault-capture
installation, the JVM worker, input initialization, a VideoOut window, the game
preflight or a world. The next code block sets runtime environment variables.
See `artifacts/minecraft-c1-1.76-outcome-v1.json` for raw receipts and the separately
captured kernel ring. Historical kernel events must not be assigned to either
run without matching its identity/timing.

Disassembly of the **actual linked 1.76 executable**, not an assumed host libc,
shows this path:

```text
setenv -> __putenv -> __wrap_realloc
                         takes the nonrecursive accounting spin lock
                     -> OpenOrbis static-libc realloc
                     -> __wrap_malloc
                         attempts the same lock: deadlock
```

OpenOrbis realloc(NULL,n) tail-calls malloc, and its move/grow paths also call
malloc. Linker `--wrap` redirected those internal calls into the new tracker.
The earlier Windows CRT endpoint did not exercise that composition. Its passing
allocation/concurrency checks therefore did not establish correctness with the
linked static libc. F8 cannot help before input exists, and no resolution
fallback had an opportunity to run. The failed starts did not open/write a world.

## Repair

1.77 removes **all global malloc/calloc/realloc/free/memalign interposition** from
the gameplay link. It does not attempt another locking scheme in the allocator.
The old tracker object is not linked. A small JSON-only status implementation
reports `enabled:false` and `measurementsAvailable:false`; this is not reported
as zero native memory usage or zero failed allocations.

The actual linked allocator call graphs for setenv, __putenv, malloc, calloc,
realloc, free and memalign are compared against physical working 1.75. No
`__wrap_malloc`/calloc/realloc/free/memalign symbol may remain. A new negative
fixture compiles the actual old tracker and supplies the target's reentrant
realloc-to-malloc composition. It reproduces the deadlock, is stopped after two
seconds **on PC only**, and records the expected timeout explicitly. The
corresponding no-interposition target graph matches working 1.75.

Two sparse startup trace markers bracket the environment block to distinguish
future startup failures. All 568 C1 JVM archive members, OpenAL, LAN JNI, original
game/bridge/assets, heap1536MiB, CPU4 and world saves remain unchanged. Passive
direct/flexible pool snapshots, logical Vulkan allocation counters, WSI timing,
code-cache/thread budgets, and the repaired Java heap/GC/C1 observer remain.
Total native libc resident/usable memory is still unmeasured. No 2GiB safety or
new performance claim is made.

The 1.76 VideoOut lease repair, flip confirmation, F8/720p recovery, persistent
display marker, timestamping, and missing terminationSignal JNI repair are
retained byte-for-byte. They were not exercised by the failed console startup.
Their physical console validation is still pending. The retained display
component uses `/data/ps4java/orbiscraft-1.76-display.pending` as its recovery
marker; the new runtime configuration is separately versioned:
`/data/ps4java/orbiscraft-1.77.ini`.

1.77's first launch requests **1280x720**, not 1080p. This avoids combining boot
recovery with an unverified higher-resolution path. Live 900p/1080p changes can
be tested in the same installed package once normal startup/gameplay is restored.
The older 1.76 configuration is preserved and ignored by 1.77. No save reset,
system DNS, firmware, account, or remote controller operation is involved.

## Canonical continuation

From `H:\JAVA PS4`:

```powershell
python native/minecraft-c1-v177/build.py
python native/minecraft-c1-v177/verify.py
python native/minecraft-c1-v177/package-with-runtime.py
python native/minecraft-c1-v177/stage.py
python native/minecraft-c1-v177/finalize.py
```

Reports build/reference/package/delivery/handoff all use `1.77-v1`. These scripts
refuse overwriting completed reports. The retained graphics component reports
are `wsi-native-1.76-v2.json` and `display-native-1.76-v3.json`. Do not use the old
allocation reference as evidence that the target allocator hook is safe.

After the user's manual test, collect serially:

```powershell
python native/minecraft-c1-v177/collect-all-v3.py
python native/minecraft-c1-v177/collect-klog.py
```

FTP remains 192.168.1.18:2121 and read-only kernel-log capture port3232. No remote
controller/browser automation. Preserve all runs separately, including incomplete
startup runs. Do not promote missing JVM/game metrics to passes. If the menu is
still absent after approximately three minutes, retain the open app and collect
its current trace. The fixed build remains **PC-verified and console-pending**
until actual hardware results arrive. Existing 1.75 milestone and all immutable
receipts/artifacts stay preserved. Source provenance/public redistribution
limitations from the prior handoff still apply.
