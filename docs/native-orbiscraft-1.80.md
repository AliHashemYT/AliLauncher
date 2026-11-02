# OrbisCraft 1.80: loading profile and conservative GC candidate

## Physical baseline and evidence

The available 1.79 console run is `1792694190138204`, build
`9b462be3-4725-49ba-91fc-fd425727fc25`, installed package SHA-256
`761011fe2f4253f528ecc97194a44147d8b87cfa71c5ba40c1d17c1cb3bcc383`.
All per-run files were stable across two FTP reads. Only one 1.79 run was available;
two world entries occurred within it. Do not describe them as two cold process launches.

The run proves title startup, client world/player presence, saving, reopening and
original-game shutdown. The screenshot was written at 18:43:12, and seven
unsupported screenshot-link clicks produced checked IOExceptions; the game
continued and saved normally at 18:44:22 before `Stopping!` at 18:44:23.
The native fault file is empty. New physical audibility and a new PC peer join
cannot be inferred from these logs. Previous human-confirmed audio and LAN
milestones remain recorded; the current native GPU/audio components are retained.

| Physical measurement | 1.77 | 1.79 | 1.80 |
|---|---:|---:|---:|
| First title observed | 29.56–29.75 s | 29.961 s | Not tested |
| Loading screen → client world/player | 51.516 / 45.621 / 53.840 s | 48.242 / 46.796 s | Not tested |
| Vanilla spawn preparation | 35.915 / 29.369 / 35.386 s | 31.983 / 30.486 s | Not tested |
| GC pause-time increase in narrower sampled loading windows | 9.064–14.291 s | 12.188 / 11.021 s | Not tested |
| Initial / maximum heap request | 128 / 1536 MiB | 768 / 1536 MiB | 1024 / 1536 MiB candidate |

Observer phase detection has approximately two-second granularity. GC windows
are shorter than the complete loads. These are different player positions and
process/cache histories, not controlled speedup measurements. The 768 MiB
starting heap did **not** demonstrate a major reduction in physical loading time.
GC messages are in `vm-output.log`; the separate 1.79 `gc.log` is empty.
The two largest Full GC pauses were allocation failures of 4528.298 and
4436.717 ms. They were not `System.gc()` requests; explicit-GC disabling is not
justified by that evidence.

The read-only snapshots contain the same demo seed `-343522682`. Both 1.77 and
1.79 saves contain all 529 chunks in the 23×23 spawn square marked full and lit.
The 1.79 save has 2481 full overworld chunks, compared with 2271 in the earlier
snapshot. This proves persisted data exists; it does not prove the runtime reads
every chunk correctly or never repeats work. Current-player chunks and spawn
chunks can be in different areas.

## Changes in this candidate

1. Add coarse loading instrumentation at 20 exact original 1.20.1 methods:
   world initialization, spawn preparation, structure starts/references, biome
   work, noise work, surface work, carving, features, lighting batches and
   futures, chunk serialization/deserialization, region reads/writes/force,
   and load versus generation status dispatch.
2. Test `-Xms1024m` with the existing `-Xmx1536m`, Serial GC, one C1 compiler
   and four reported processors. The existing version-specific settings also
   permit 768 MiB initial heap and five processors for later controlled runs.
   Do not change several factors together and attribute a speedup to one.
3. Add the missing, genuine `java.net.DatagramPacket.init()` JNI body from
   pinned public OpenJDK source. In 1.79 TCP listeners started on 57235 and
   62165, but `LanServerPinger` failed at this initializer. This repairs a
   multicast advertisement dependency; new physical discovery and peer joining
   still require testing. It does not establish a DNS fault or TCP regression.
4. Retain the 1.79 checked-directory bootstrap repair, F2 checked-failure
   behavior, actual framebuffer measurements, normal gameplay startup and
   existing controls/display recovery. Heavy legacy suites remain disabled.

No terrain algorithm, random seed, chunk status ordering, lighting result,
save format, fsync behavior, spawn requirement, render distance, game rule or
worker scheduling algorithm is replaced. The candidate does not skip spawn
preparation or start the client against a partially initialized server.

## Instrumentation contract

`ChunkProfileLoader` is selected by the explicit
`-Dps4java.chunk.profile=true` candidate option. With it disabled, a normal
URLClassLoader is used. The original game JAR and assets remain unchanged on
disk. The custom loader verifies the original JAR entry through JarVerifier,
requires each class's exact SHA-256, and retains its original certificate set
and CodeSource. Timing wrappers are added in memory; do not describe the
executed class bytes as unmodified or the transformed bytes as signed by Mojang.

Original method instruction bodies are retained in private implementation
methods. The public/original method retains its signature, monitor behavior,
return value/reference, future identity and exception object. Wrappers observe
entry, return and exceptional return. Async completions are observed without
replacing or waiting on the original future. Metrics never substitute successful
game results. No renderer or authentication shim is added.

Counters are enabled during world initialization/loading and stop collecting
normal chunk work after entry. The existing independent observer aggregates
them every ten seconds and at phase boundaries. It does not write a line per
chunk, sample, block or GPU submit. The first host prototype wrapped 176,235
empty lighting polls; that prototype is superseded. The delivered hook wraps
the actual `aii.f()` lighting work batch instead.

`CHUNK_PROFILE` counters are **method calls**, not unique chunk coordinates.
Full/partial deserialization counts classify returned persisted chunk status;
status load dispatch is reported separately from actual biome/noise/etc. work.
CPU and elapsed times are inclusive and nested, and overlap across workers.
Do not add them as exclusive parts of world-entry time. Async future latency
includes queueing and work elsewhere; it is not direct CPU or wait measurement.
Exact first controllable input is still a human check; client world/player
presence and first presentation are narrower machine observations.

The native thread clock uses the public BSD `getrusage(RUSAGE_THREAD=1)` through
the linked toolchain. Its buffer is 512 bytes with guards, unchanged-tail and
timeval/overflow checks. It preserves errno and disables further queries after
an unsupported result or malformed ABI output. Unavailable CPU is `-1`, never
wall time reported as CPU. This thread-clock path is **not yet PS4 verified**.
Independent, already working process CPU, GC, pool, C1, thread-stack and GPU
telemetry remains available even if thread CPU is unsupported.

## PC verification and measurements

All numbers in this section are Windows C1/Serial-GC controls, not PS4 results.
They use the same copied 1.79 save/settings. The controller and desktop-native
boundary are the retained host harness, with the exact production timing
wrappers exercised through a host-only instrumentation agent. Additional
tests execute the actual production custom classloader with signature and
CodeSource checks in both profiling modes under `-Xverify:all`.

| Sequential host saved-world control | Spawn preparation | Whole-run GC pause sum |
|---|---:|---:|
| Xms768, 4 processors, unprofiled | 7.822 s | 5.515 s |
| Xms1024, 4 processors, unprofiled | 7.793 s | 4.613 s |
| Xms1024, 5 processors, unprofiled | 8.429 s | 5.020 s |
| Final loading hooks, Xms1024, 4 processors | 8.105 s | 5.082 s |
| Repeat open after saving, same final hooks | 8.056 s | 4.886 s |
| Fresh generation, no hooks | 50.392 s | 4.750 s |
| Fresh generation, final hooks | 50.683 s | 5.063 s |

These are small sequential samples; OS caches were not purged. They establish
working controls and no demonstrated five-processor advantage on this PC, not
a statistical speedup or the best PS4 worker policy. The starting-heap change
needs physical GC and entry-time measurements before it can be kept as an
optimization. Final saved-load hook cost was 65.730 ms in that run, reduced
from the superseded empty-poll prototype's 197.632 ms. This does not predict
native syscall cost on PS4.

The host saved-world CPU ranking is deserialization first (about 2.797 s of
thread CPU), then lighting batches and region reads (about 0.625 s each).
No actual biome/noise work was observed in its spawn-load window. The fresh
world is different: noise 47.250 core-seconds, biomes 15.141, surface 14.656,
features 7.266 and structure starts 6.250. Parallel/nested core-seconds are
not wall seconds and cannot be summed into a critical path. A physical PS4
stage ranking is still pending; host rankings must not be relabeled as console
measurements or used to justify changing terrain math.

Save/reload and fresh generation passed. The fresh seed comparison matches
529 full chunks' biome and structure data, but **not all saved block states
or heightmaps** after independent gameplay intervals. A palette-aware follow-up
also found 75,686 real block-state differences, including features and leaf-distance
states. A second unprofiled fresh baseline also differs from the first by 60,567
block states across the same529 chunks; this control therefore does not establish
strict deterministic output even without profiling. All mismatches are preserved;
this is not a passed strict terrain-determinism test. No terrain optimization is shipped on the basis
of that incomplete comparison. A tick-synchronous deterministic test is a gate
before future terrain/feature algorithm changes.

Native tests execute the actual DatagramPacket body at six valid field lookups
and each failed lookup; target class declarations are checked against the
source-built image. Clock tests cover success, EINVAL, damaged tail and invalid
microseconds. Wrapper tests cover wide local slots, primitive/reference returns,
the same exception object, synchronized ownership, unchanged future identity
and malformed-class hash rejection. Existing lifecycle, JNI registration failure,
render/FPS/resolution boundary, config rejection, malformed run evidence and
allocator-reentrancy checks still pass. The old global allocator hooks remain
absent; do not reintroduce their confirmed static-libc deadlock.

## Memory, GPU and retained limits

The physical 1.79 pool query reports 4,831,838,208 bytes direct capacity and
six allowed cores. Four processors were selected. The largest available direct
span fell to 65,011,712 bytes; flexible availability reached 267,386,880 bytes.
These are separate snapshots/pools, not a measured sum of unused application RAM.
Logical Vulkan allocation peak was 551,239,872 bytes, with zero recorded
allocation failures, unknown frees or tracking overflow. It is not total GPU
resident memory. Native libc resident allocation accounting is unavailable.

The existing direct-heap backend allocates/maps/zeros its maximum reservation
up front, then changes page protection for Java commitment. Increasing Xms at
the same Xmx does not request a larger Java direct reservation through that
backend. Other native/card-table/GC commitments can still change. This is not
evidence that a 2–4 GiB heap is safe. Maximum heap, existing admission gates,
code cache, metaspace, stacks, renderer and allocator policy remain unchanged.

1.79 records actual Minecraft 1920×1080 texture and viewport dimensions, plus
1920×1080 scanout/output/pane, pitch1920, four buffers and 13,383 acknowledged
flips. Its moving 1080p world intervals range 22.4–39.1 FPS, with median
32.4 FPS, and process CPU varies about 3.47–5.17 core-equivalents. These are not
matched scenes versus 720p. GPU-completion call waits and Java/API wall timings
overlap; no reliable hardware busy percentage is available. Do not reinterpret
the old F3 GPU percentage or these waits as a direct utilization counter.

## Reproduction, delivery and next console test

The active build is `artifacts/minecraft-c1-build-1.80-v3.json`; v1/v2 are
superseded local candidates, not separate packages to install. Run:

```
python native/minecraft-c1-v180/build_v3.py
python native/minecraft-c1-v180/verify.py
python native/minecraft-c1-v180/reference_extra_v2.py
python native/minecraft-c1-v180/reference_static.py
python native/minecraft-c1-v180/package-with-runtime.py
python native/minecraft-c1-v180/compare.py
python native/minecraft-c1-v180/stage.py
python native/minecraft-c1-v180/finalize.py
```

Scripts intentionally refuse to overwrite completed receipts. Use new revision
paths for a rerun. Historical source/object receipts remain a partial provenance
chain, not a claim that the entire native VM is reproducible from a clean checkout.
Public tools are OpenOrbis/LLVM and the pinned OpenJDK sources; no Sony SDK is
introduced. The private development package contains legitimately obtained local
Minecraft files and is not a public redistribution artifact.

Install only `/data/pkg/PS4-Java-Minecraft-JIT-1.80.pkg`. Enter the existing demo
world without resetting it, play briefly, Save and Quit, reopen once, and check
Open to LAN/audio and original Quit Game. There is no timed gameplay termination
or keyboard exercise. Leave FTP enabled on failure/freeze. No resolution stress
or fresh world reset is required for the first candidate run. F7/F8 and the
working resolution recovery remain available.

Collect all runs with `collect-all-v3.py`, not only the newest. The per-version
run ID/build/package SHA predicates and stable-double-read checks remain.
Preservation and outcome receipts under `artifacts/` bind the original 1.79
logs and all75 save/screenshot/options files before this candidate. No existing
world file is uploaded or overwritten by staging. Only the validated package
and a new `orbiscraft-1.80.ini` are uploaded; PS4 operation remains manual.

Before claiming an improvement: compare target stage deltas and complete
entry intervals at fixed settings, report GC pause/count deltas, hook overhead,
clock availability, C1 compiler/cache snapshots and memory/allocation failures.
Then use an archived save snapshot for a controlled 4-versus5 CPU comparison
without changing JVM heap or game settings. Do not overwrite the player's save
or disable correct saving to make the benchmark faster. Earlier playable entry
and terrain/JIT hotspot changes remain future work requiring those measurements.
