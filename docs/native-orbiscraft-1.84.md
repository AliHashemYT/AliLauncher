# OrbisCraft 1.84: mesh caching and chunk-streaming measurements

Candidate: PC verified; physical PS4 test pending. Last physical baseline:
1.83, base PS4, firmware 11.00. No PS4 speedup claimed for 1.84 yet.

## Preserved physical baseline

All available 1.83 sessions were inventoried. Only run1792706786181164 was
available. Files, kernel log, profile and world were archived separately with
SHA-256 receipts in artifacts/minecraft-c1-1.83-outcome-v1.json and
artifacts/minecraft-c1-1.83-preserved-v1.json.

| Measurement | Physical 1.83 | Physical 1.84 |
|---|---:|---:|
| Title first observed | 34.581 s | pending |
| World-entry start to world/player observed | 47.534 s | pending |
| Vanilla spawn preparation | 29.407 s | pending |
| Observed world/player interval | 236.647 s | pending |
| Weighted world-tagged frame windows | 28.54 FPS | pending |
| Last F7 600-frame average / 1% low | 34.0 / 9.6 FPS | pending |
| Process CPU during world windows | 4.39 core equivalents | pending |
| Observed GC delta during world windows | 6.410 s | pending |
| Minimum total direct free / largest span | 265.875 / 242 MiB | pending |
| Tracked native / Vulkan allocation failures | 0 / 0 | pending |
| Chunk request-to-draw p50/p95/p99 | unavailable in old observer | pending |

Frame windows can straddle entry. Last F7 window is not a whole-run 1% low.
These are reference observations, not a controlled exploration-route benchmark.
Latencies use monotonic clocks.

Actual HotSpot MaxHeapSize is2,147,483,648 bytes. Serial GC exposes
2,075,918,336 bytes through Runtime.maxMemory(). Preflight verified1,664MiB of
simultaneously live Java arrays in1,120ms, then recovered with a25ms collection.
Direct Java backing is2,064MiB, physically reserved up front; lower Xms does
not free this backing for graphics. Maximum observed Java used was1,724,078,456B.
Peak tracked physical direct allocation was4,356.0625MiB against a4,608MiB
pool; peaks and minima need not be simultaneous. GPU-accessible mapped arenas
total about1.6GB. The1GiB arena containing scanout is a subset, not additive or
an exact scanout-image total. Last Vulkan logical allocation was415,809,568B;
this different accounting layer is not an additive whole-GPU total.

This establishes one tested2GiB gameplay/save session, not unlimited stability
or headroom for2,560MiB. Heap maximum/initial stay2,048/1,024MiB. Four processors
remain reported within six allowed cores; compiler policy/affinities unchanged.
The log proves one world entry, all-dimension saving and normal exit. The user
separately reports reopening. A second entry and PC LAN peer join are absent in
this capture. Nonzero PCM without output errors is logged; audibility cannot
be independently certified from PCM alone. Earlier real audio/LAN milestones
remain the feature baseline.

## Measured target and implementation

The sampled1.83 interval contains approximately331.7 summed CPU-seconds of mesh
rebuild versus84.4 terrain-noise CPU-seconds. Outer mesh-task timing includes
rebuild; do not add them. Concurrent totals are not per-chunk latency or an
exclusive explanation of visible stalls.

Driver totals include157.6s in9,522 WSI completion waits,42.2s in GLFW swaps
and23.7s in upload API calls. They overlap work; some waits run on an asynchronous
present worker. They are not GPU busy time or grounds for a renderer rewrite.
Backend, scheduling, upload policy, presentation and audio remain unchanged.

Vanilla brightness/AO cache retains100 positions. 1.84 adds a worker-owned
32,768-slot L1 above it. Full packed BlockPos keys are verified; aliases miss
safely. Values are original integer light/raw float AO. Generation stamps clear
at the exact original vanilla clear boundary. No new lighting formula, block
model, culling or worldgen algorithm. Miss/disabled paths execute unchanged
original method bodies. Signed-class hashes/method-shape guards remain.

Primitive arrays cost688,128B (about672KiB) per worker, from the existing Java
heap. Allocation failure disables optimization. Counts publish at completed
mesh boundaries. Weak worker registry totals can decrease after worker GC.

Exact original/patched game methods on PC produced identical checksums for
46,656 queries. Light computations fell46,660→23,332, AO46,656→23,328 in that
workload. Negative coordinates, tile edges, aliases, clears/fresh light, raw float
bits and parallel-worker isolation passed. This is measured redundant-work
reduction in a PC fixture, not a PS4 FPS result.

## Streaming telemetry and limits

One quarter of columns sampled, bounded to1,024 columns,4,096 observed tasks/
uploads and2,048 rolling latency samples per metric. Records cover server status
demand/completion, generation/lighting, attributable region read/serialization,
server delivery, client receipt/decode, mesh queue/build, upload queue/body,
and first successful nonzero draw of the correlated buffer.

Original futures/task order are preserved. Weak task/world/buffer associations
avoid retaining cancelled work. Stale uploads cannot prove delivery of a new
decode round. Raw column snapshots include mesh/draw revisions because sections
can change independently. Queued/uploaded vertex/index payloads are measured.

Limits:

- Server status future is coalesced demand, not necessarily one player's first request.
- First draw means API submission, not pixels/HDMI visibility.
- Unattributable I/O remains coarse timing and is counted separately.
- Observed trace queues differ from actual builder queue snapshots.
- Payload byte counts are not physical GPU residency/allocation totals.
- Frame spikes do not prove a player stopped because terrain was missing.

Batched10s/phase reporting, no per-block disk writes. Hook overhead and previous
report cost logged. Older coarse upload CPU timer samples1/16 calls; correlated
chunk uploads still observed. Frame intervals supply average/1% lows and
>50/100/250ms counts, alongside route, GC, memory and existing present counters.
No save durability changes. Priority, cancellation, upload budgeting and worker
counts await measurements; this build's optimization is the light/AO L1.

## Profiles and controlled comparison

Original1.81 and progressed1.83 saves untouched. Two full-readback-verified
copies use the same preserved starting save that1.83 used, with latest1.83 options:

- /data/ps4java/chunk-streaming/v184/game (optimized)
- /data/ps4java/chunk-streaming/v184/vanilla-game (control)

Options copied unchanged: renderDistance10, simulationDistance5, Fancy,
fullscreen1920x1080, vsync and maxFps70. No distance reduction counted as a gain.
720p startup safety and F8 recovery remain.

/data/ps4java/orbiscraft-1.84-mesh.ini selects mode=tile (default) or mode=vanilla
on next launch. Selector only opens the prepared sibling; no copying/resetting/
deleting saves. Missing control fails explicitly. Future A/B needs no second
PKG. Each copy accumulates independent progress; a future baseline reset must
use another separate copy without overwriting progressed worlds.

## Verification and delivery

Final build: minecraft-c1-build-1.84-v7.json.
Consolidated proof: minecraft-c1-reference-1.84-v2.json.
Final component proofs: mesh-cache-reference-1.84-v5.json,
chunk-stream-verifier-1.84-v5.json, chunk-stream-reference-1.84-v4.json.
Actual1.20.1 PC saved-world load/save with observer active:
game-exact-target-reference-1.84-v2.json. Its cache configuration announcement
predates a final log-redirection-only change; cache computation has exact-final
proof. Pipeline/class patches are byte-identical to the real-world reference.

All18 transformed signed classes load under -Xverify:all; unknown hashes reject;
original light/AO bodies compare unchanged. Fixtures cover dimensions, nested
context, buffer identity, stale rounds, failed/unloaded futures and bounds.
Actual host server load emitted attributed columns with zero observer errors,
saved all dimensions and exited normally. Host-only agents excluded from target.

All568 VM archive members, GPU/display/WSI, audio and LAN native dependencies
retained; native import sets match1.83. All61input guards retained; isolated config
contract and launch JAR hash change. Only packaged runtime change is
runtime/ps4-real-minecraft-launch.jar. No global allocator hooks, larger heap,
terrain/save changes or thread-count changes.

Package checks: SELF/TLS, PKG crypto, full extraction comparison and full FTP
readback. Private development package; inherited historical whole-binary source
provenance remains partial. Licenses/consumed sources retained. No public-release
readiness or clean whole-project rebuild claim.

Physical test: copied world,3–5min unexplored terrain, lighting/transparency,
chunk stalls/F7, audio, actual PC LAN join, Save and Quit/reopen/Quit Game.
Preserve runs separately. Hardware latency/FPS gains and longer2GiB stability
remain pending real console evidence.
