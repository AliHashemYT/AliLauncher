# GPU 1.63: phase-correct evidence

This is a read-only analysis of preserved console records. It does not certify world gameplay, a clean app close, JIT execution, or a performance improvement.

1.62 build `63fd4579-b9fa-4663-9c73-d175387d435e`, run `1709408`, package SHA256 `c245950dd74b04747d0c78fba74d786d974c4766681b4d7715f9db470d32d88e`.
1.63 build `e2c2cd22-51e4-4103-9c19-0fc61c8d8b2b`, run `1729423`, package SHA256 `dc4fc1446e11f14858028855c362b82d4bfd216afaff44e0ee41d66475c2f1cc`.

## Startup and menu

| Run | Bridge-to-title poll bounds | Valid early menu samples | Mean reported FPS | Mean reported frame time |
| --- | --- | --- | --- | --- |
| 1.62 | 586.377–597.263 s | 5 | 7.400 | 133.341800 ms |
| 1.63 | 534.471–544.483 s | 2 | 7.500 | 137.450000 ms |

1.63 retains only the two uncontaminated menu records at 544483 and 554493 ms. Later title flags are historical; during the click callback the reported FPS/frame value repeats while native completed frames stop. Treating those stale values as menu performance would be incorrect.
Startup bounds are elapsed from the Java bridge, not application launch. Observer intervals, image/settings and code differ. These data do not show a measured menu speedup or isolate an O3/logging effect.

## World entry and server evidence

The last server-thread log is `[17:14:15] [Server thread/INFO]: Generating keypair` (Minecraft log line 242). No chunk or server-ready log follows. The client later samples loading screen `eub` 42 times, from 704637 to 1115061 ms (410.424 s); the last log is at 17:21:20.
Native telemetry records 12 complete zero-frame intervals, then rendering resumes with a maximum completed-frame interval of 130.529491 s. This is a long synchronous world-entry gap, not proof of a deadlock. Later loading frames complete at approximately 2.0121 FPS.
During the sampled eub interval, GC collection count rises from 77 to 80; aggregate collection time rises from 4730 to 6359 ms (1629 ms, 0.397% of that elapsed interval). Peak sampled Java heap is 362884464 bytes, maximum committed heap 527106048 bytes, and heap maximum 1037959168 bytes. No captured OOM is established by these measurements. Native/GPU allocations and all pause durations are not measured by Java heap counters.
The observed render stack samples frequently contain DirectByteBuffer/Unsafe vertex writes and JOML/renderer methods. Sampling only the render thread cannot establish CPU shares or the integrated server’s progress. The last `Generating keypair` line warrants a targeted keypair/server-thread measurement, not a claim that RSA is already the confirmed bottleneck.

## Native call-wall profile in the loading phase

Native interval 756116→1108987 ms: 710 frames over 352.871 s, 497.001408 ms elapsed per completed frame. These are differences of cumulative counters at the same clock origin.

| Category | Calls | Call wall time / completed frame |
| --- | --- | --- |
| swap | 710 | 1.285256 ms |
| pollIncludingJavaCallbacks | 1420 | 0.003521 ms |
| drawApi | 4260 | 0.010482 ms |
| uploadApi | 3550 | 0.172158 ms |
| syncApi | 0 | 0.000000 ms |
| cursor | 710 | 0.136206 ms |
| trace | 4970 | 0.010354 ms |
| fsyncAllIncludingGameFiles | 0 | 0.000000 ms |

These API call-wall measurements can include waits and overlapping/nested work; they are not GPU busy time, CPU utilization, or additive percentages. In particular, a short draw-call wall time does not measure asynchronous GPU execution. The uninstrumented interval cannot be labelled entirely “Java time.”

## Logging, permission and shutdown evidence

Recorded successful `after-sceGnmAreSubmitsAllowed` rows fall from 15235 to 99. This demonstrates the reduced retained output; it is not a submit-count or speedup measurement. The 1.63 fsync wrapper records 79 calls and 60.312 ms aggregate call-wall time across the captured run. It is not valid to equate the earlier 15,235 trace rows with this new fsync counter or compute a saved time without the old timer.
The pregame probe reports successful RW→RX transition, queried protection 5, valid containment/canaries, restoration to RW and unmap. No generated code executed; this establishes a permission-query prerequisite, not a functional Java JIT. Affinity readback is 0x3f (six bits), CPU mode raw 2; affinity was not modified.
The user reported a crash when closing the app. The retrieved run contains no saved minecraft-exit record, an empty fault file and no hs_err file. Logs ending without a shutdown record cannot determine a clean exit, native crash, watchdog action, or the exact manual-close cause. Server thread states, thread CPU and chunk counters require the next observer.

## Preservation and reproduction

The JSON companion binds every raw receipt file, original receiver and delivery report by SHA256 and verifies both original package and FTP readback bytes. The analyzer rejects identity/counter inconsistencies and refuses to overwrite output. The untouched 1.63 pregame record describes a pregame snapshot; its pending flags are not interpreted as final game outcomes.

Run `python native/performance-evidence-v164/analyze.py --output <new.json> --markdown <new.md>`; defaults select the exact preserved runs above. No network or console interaction occurs. Run `python -m unittest discover -s native/performance-evidence-v164 -p test_analyze.py` for reader edge cases.
