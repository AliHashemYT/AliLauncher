# Real PS4 GPU1.63 outcome

Build `e2c2cd22-51e4-4103-9c19-0fc61c8d8b2b`, run `1729423`, package SHA256
`dc4fc1446e11f14858028855c362b82d4bfd216afaff44e0ee41d66475c2f1cc`.

The user confirms the new cursor was visible, the demo-world loading screen
showed0%, and they closed it through the PS4 system's Close Application.
They report a close-time crash. There is no saved final exit, native fault or
associated HotSpot fatal record that identifies its cause. That absence does
not establish a clean shutdown.

| Measurement | Actual recorded result |
| --- | --- |
| Java bridge to first-title poll bounds | 534.471–544.483seconds |
| Early responsive title | 2samples;7.5reportedFPS;137.45ms mean reported frame time |
| Prior1.62 responsive title | 5samples;7.4FPS;133.3418ms |
| World-button rendering gap | 130.529491seconds maximum completed-frame interval |
| Later loading | 710completedframes/352.871seconds:2.0121FPS;497.0014ms/frame |
| Loading GC delta | 1.629seconds/410.424seconds:0.397% |
| Peak sampled Java heap | 362,884,464bytes; not native/GPU memory |
| Native swap API wall time in loading interval | 1.285256ms/completedframe |
| New fsync wrapper total | 79calls;60.312ms aggregate |
| Worker affinity readback | 0x3f:six allowed bits; unchanged |

The Java-reported FPS stays at an old7 during the world-button callback while
native completed frames stop. It is excluded from the menu comparison. The
bridge and native telemetry clocks have different origins. Wrapped API times
can overlap and do not measure GPU-busy or complete Java CPU shares.

Successful submit-trace records fell from15,235 to99. Logging reduction is
confirmed, but a menu performance gain is not demonstrated. Startup bounds
improved across versions with several simultaneous changes, so no isolated
logging/interpreter speedup is claimed.

The last server-owned line was Generating keypair. Later client loading-frame
samples continued, but163 captured neither server stacks nor chunk counters.
Read-only FTP inspection after the close found `level.dat` plus four empty
region files: no persisted chunk payload. In-memory progress, RSA computation,
entropy waits or a deadlock cannot be distinguished from these records.

The1.64 control therefore prioritizes guarded processor sizing, targeted
raw-bit-call overhead, actual CPU/server/progress samples, and an isolated
pregenerated demo save. Its bounded diagnostic requests normal stop and records
deliberate recovery separately. The unchanged interactive mode remains untimed.

Evidence: `artifacts/minecraft-performance-1.63-phase-correct-v1.json` and
`native/performance-evidence-v164/README.md`; the1.64 package carries no claim of
PS4 world gameplay, useful FPS or HotSpot JIT. A 232-byte executable-code proof
is only a prerequisite: x86 HotSpot C1 still needs its own template interpreter,
code-cache policy, safepoint/deoptimization/GC correctness and hardware tests.
