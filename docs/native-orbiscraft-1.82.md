# OrbisCraft1.82 — actual2GiB heap experiment

Target: base PS4 firmware11.00, original Minecraft Java1.20.1 demo, C1/SerialGC, Fancy, hardware Mesa/Zink/RADV, USB input and AudioOut. This is a controlled development candidate, not a claim that2GiB is already safe on hardware.2560MiB follows only after the real2GiB results pass and headroom supports it. No GPU cap is introduced.

## Preserved physical1.81 evidence

`artifacts/minecraft-c1-1.81-outcome-v1.json` binds the separate run1792702108133918, available kernel ring, all raw files and the81-file/67,329,431-byte read-only profile backup. Collection had no errors or changing-file detections. The run reached native1080p, actual C1 render-body execution, error-free nonzero PCM and a normal saved exit. Audibility/LAN joining must not be inferred solely from PCM/network initialization.

Observed world entry was46.650s, vanilla spawn preparation29.287s. Earlier1.80 entries were52.558/53.307s; these are evolving saves/sessions, not a controlled speedup proof. The cache recorded322,384hits/554misses and zero cache observer errors. After entry, mesh rebuilding consumed approximately119.7summed CPU-seconds across2042calls, terrain noise30.2s/92calls, surface13.1s/90calls and biomes9.0s/100calls. These inclusive worker timings overlap; `mesh.task` contains `mesh.rebuild` and must not be added to it. This interval includes exploration, saved-data work and simulation rather than only newly generated chunks.

Memory evidence:

| Physical1.81 measurement | Observed |
|---|---:|
| Direct pool capacity |4608MiB |
| Largest direct span before VM |2926MiB |
| Minimum sampled largest direct span during run |976MiB |
| Actual direct backing retained for Java reservation |1552MiB |
| Java `Runtime.maxMemory()` at configured Xmx1536 |1484MiB |
| Logical tracked Vulkan allocation peak |325,632,032bytes, about310.5MiB |
| Vulkan allocation failures |0 |
| Physical scanout / EGL / GLFW / viewport |1920×1080, successful flips |

The Vulkan value is **not the complete physical GPU footprint**. Driver arenas, internal allocations and VideoOut backing can differ substantially from logical Vulkan allocation sizes. The4608MiB capacity is not free Java memory. The old logs cannot establish a precise all-in graphics total.

## Confirmed barriers fixed

1. The old admission policy silently reduced a requested2048MiB heap if the largest span was below3072MiB. Its1GiB margin was an admission margin, not a GPU allocation cap, but it prevented a genuine test on the observed2926MiB starting span.1.82 selects the requested heap exactly or reports admission failure before Minecraft opens a world. It never labels a1536MiB fallback as a2GiB result.
2. The old direct adapter rejected reservations above2052MiB. HotSpot needs alignment padding beyond Xmx; the observed1536MiB configuration physically retains1552MiB. The adapter now accepts padded reservations through2112MiB, with the same2112MiB Java-only backing budget. It is not a limit imposed on Mesa or graphics.
3. Failed HotSpot virtual-address hints previously allocated, mapped and zeroed gigabytes before discovering that the kernel chose another address.1.81 recorded19,377,684,480bytes zeroed across12reservations.1.82 checks a valid private mapping against the requested address before zeroing a rejected mapping, then unmaps/releases it. No fixed-address overwrite is used. Accepted mappings are still zeroed, Java pages remain non-executable, and the existing ownership/card-table safeguards remain.

These changes do not claim to solve general GPU arena fragmentation. Failed-hint zero avoidance is separately counted; its real startup-time effect must be measured on PS4.

## Concrete2GiB policy and capacity proof

Default experimental settings are **`-Xmx2048m -Xms1024m`**, four reported processors, unchanged six-core affinity, one C1 compiler,64MiB code cache and existing metaspace/stack settings.2560/4096MiB configs are rejected in this build.

Admission requires a valid pool query, at least96MiB flexible availability, and a largest direct span of requested Xmx +64MiB reservation allowance +398MiB observed erosion beyond the old Java backing +256MiB uncertainty. At2048MiB that is2766MiB. The398MiB is an empirical contiguous-span change, not a measurement of GPU residency. This gate admits the observed2926MiB starting situation while retaining headroom; it does not guarantee later allocations. It is **not a graphics cap**.

The current adapter physically backs its complete reservation up front. A conservative Xms limits logical initial heap commitment/GC sizing; it does not make uncommitted direct backing available to graphics. Logs distinguish physical backing, logical commitment, Runtime maximum, HotSpot `MaxHeapSize` and `InitialHeapSize`.

A targeted capacity check holds1664MiB of live16MiB Java arrays, writes/checks every4KiB page and array tail, then drops the references and performs GC before normal Minecraft startup. This exceeds the former heap. On failure it records the last successfully held size and propagates the real error; it does not continue as a successful test. This one experiment replaces neither gameplay stability nor GPU headroom validation. Heavy legacy suites remain disabled and there is no gameplay timer.

`Runtime.maxMemory()` can be lower than Xmx because SerialGC includes heap geometry/survivor reservations. The PC Xmx2048 run reported1,980MiB Runtime maximum, verified1,664MiB simultaneously live, and recovered afterward. The real PS4 flag and Runtime values must both be reported; a smaller Runtime value is not concealed or mistaken for an automatic1536MiB fallback.

## Measuring memory beneath Vulkan

The experiment adds a fixed-storage observer at the **existing** kernel direct allocation/release/map/unmap call boundaries. Native return codes, arguments and errno are preserved. No malloc/calloc/realloc/free/memalign hooks are restored: the known static-libc reentrancy failure remains guarded. Tracking never denies a GPU allocation; overflow is reported.

Measurements include actual tracked physical live/peak/allocated/released bytes, mappings created with GPU permission bits, deduplicated physical backing containing registered VideoOut addresses, and a bounded16-entry raw allocation/mapping failure ring with byte counts/caller addresses. Partial releases/unmaps and address reuse are handled; a release race must not erase a new allocation reusing the same offset. VideoOut forwarding and lifecycle are preserved; only a bookkeeping notification is added after successful registration/close.

A guarded read-only traversal queries up to128free direct spans, reporting free bytes, largest span, query count, raw errors, canaries and whether traversal completed. It is a multi-call, **non-atomic** pool view. If truncated or invalid it is not reported as a complete total. Mapped GPU and scanout backing are subsets; they must not be added to each other or to logical Vulkan allocations. GPU classification uses mapping-creation permissions, not a live page-permission audit.

Calls performed wholly inside system modules can bypass static link wrappers. Pool use not accounted for by tracked allocations remains **unattributed**, including native/system allocations; it must not be labeled zero or automatically assigned to graphics. This observer provides a lower-level physical accounting and a complete-traversal pool view when available, not a falsely exact per-resource total for every opaque module. Physical free capacity/headroom can still be evaluated without pretending that every used byte is GPU memory.

The renderer, WSI, OpenAL and LAN archives are unchanged. The kernel import set is identical to1.81; no unneeded new firmware import is forced into startup. C1's568-member VM archive remains byte-identical. Original signed game, assets, codecs/terrain math, save format/durability, screenshots, F7, F8 and the Fancy graphics guard remain.

## Isolated save and fallback

`artifacts/heap2048-profile-1.82-v1.json` binds74fully readback-verified files in `/data/ps4java/heap-experiments/heap2048-v182`. They are copied from the preserved1.81 save/options, retaining Fancy, render distance16 and native1080fullscreen settings. Assets/libraries are shared read-only. The working profile is not overwritten. Progress in the experimental copy is not automatically copied back.

The baseline1.81 PKG remains available at `/data/pkg/PS4-Java-Minecraft-JIT-1.81.pkg`. A lower-heap config is always explicit and does not count as a2GiB pass. F8 still requests safe720p recovery. No accounts, firmware or system DNS are changed; no remote controller operation is used.

## PC verification and delivery

Current build recipe: `native/minecraft-c1-v182/build_memory_final_v6.py`, artifact `minecraft-c1-build-1.82-v6.json`. `heap2048-final-equivalence-1.82-v1.json` binds the final candidate to the exact tested Java bytes and confirms the same kernel imports and retained archives. Historical intermediate build recipes/failed PC outputs remain separate; do not overwrite completed receipts.

`heap2048-reference-1.82-v2.json` executes the actual new core against real Windows pages through2064MiB, initial zero/pattern/reset/trim/readback,800concurrent small cycles, allocation/map/protection/free/quarantine failures and rejected-address cleanup without zeroing. Native census tests cover free spans, canaries, invalid outputs, aliases, scanout, partial and failed releases, reused-offset races and errno. Admission tests require exact2048or failure, support explicit1536, and reject2560. Windows Java verifies the1664MiB live set; the1536MiB negative case cannot pass.

`heap2048-cardtable-reuse-1.82-v1.json` reproduces the old guard-commit rejection and confirms the new code still permits valid anonymous/direct reuse of trimmed pages. Exact target Java classes also pass verifier, real-codec/policy and a real Windows Xmx2048 saved-world/normal-save/exit reference. This is PC verification, not native PS4 execution.

`minecraft-c1-reference-1.82-v4.json` retains real RegisterNatives/lifecycle checks, malformed/wrong-run/heap-proof reader tests, config rejection, native exports, unchanged libc call graphs and renderer/FPS guards. `package-with-runtime.py` supplies existing OpenOrbis/.NET environment, `package.py` converts/validates SELF and PKG crypto and compares every extracted payload. `compare.py` audits runtime deltas; `stage.py` uploads a unique PKG and verifies full-file FTP readback plus exact2048config. `finalize.py` freezes the source/output/evidence handoff. Whole historical source provenance remains partial, not claimed a clean complete public rebuild.

An additive correction, `pc-reference-log-isolation-correction-1.82-v1.json`, identifies one historical1.81PC GC-log binding changed by an old host command before freezing. Physical PS4 files/saves were unaffected.1.82 host controls relocate both slash spellings into fresh outputs; stale historical GC hashes are not reused as a new comparison.

## Meaningful real PS4 test

Manually install1.82 and allow the finite capacity check plus startup. Play/explore the **experimental copy** for about5minutes at the copied Fancy/1080settings, check sound and PC LAN joining, Save and Quit, reopen once, then Quit Game normally. No separate input exercise or resolution stress is required. Keep FTP enabled. On a freeze/crash/unexpected return home, preserve that state for all-session collection.

The collector separately reports the actual2GiB HotSpot flag, verified live set beyond1536MiB, native/direct/GPU errors, largest/free spans, commitment, GC, native1080presentation and normal exit. None alone certifies sustained safety. Only after these real results pass should2560MiB be prepared; its extra512MiB may require further measured headroom/fragmentation work. No2GiB physical result, performance gain or complete opaque-module graphics total is claimed before that test.
