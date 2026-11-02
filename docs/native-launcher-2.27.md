# OrbisCraft Launcher 2.27 — integrated-server stalls and Save/Quit

Native base PS4, firmware11.00. Focus: the physically failing **Minecraft1.8.9Controller / Forge + genuine OptiFine M5 + Joypad0.21** route. This is not a new graphics/JVM port or a claim that every version's world generation is solved.

## Physical2.26 evidence

Two read-only collections preserve run1793473811411319:

- `G:/OrbisCraft-Builds/native-launcher-console-2.26/all-20261031T192352849867Z/receipt.json`
- `G:/OrbisCraft-Builds/native-launcher-console-2.26/all-20261031T193105212091Z/receipt.json`

There are two world entries. The first server stop/save completed; the later Save/Quit remains pending in the capture. No requested JVM exit or native fault is recorded. This differs from2.25's Java exception/exit-1.

The client waits in `FutureTask.get -> LegacyForgeShutdown.await -> IntegratedServer.func_71263_m`. The server is **RUNNABLE in38 of39 coarse stack samples**, doing terrain/biome decoration, lighting/fluid updates and scheduled-tick serialization. The last uninterrupted sequence of client wait samples spans at least603.485seconds. This is evidence of server work starving a queued shutdown request; it is not proof of a deadlock.

Tick-backlog warnings:69.084,35.062,26.579,23.451,22.640,36.109,46.661 and3.305seconds. Coarse server samples:17generation/decoration,16save/serialization,4lighting/other chunk tick,1fluid tick,1sleep. These sample categories are not CPU-time percentages or per-chunk latencies.

GC:158pauses,24.989seconds total,2.534seconds maximum in this capture. Tracked fsync:55calls/83.768ms total; this does not measure every disk read/write. GPU allocation failures:0; fault file empty. Process CPU averaged about2.93core equivalents during the selected gameplay window and1.21during the selected quit-wait window, on six allowed cores. Per-Java-thread CPU counters were unavailable; do not treat-1 as zero CPU. Evidence: `artifacts/native-launcher-2.26-outcome-v1.json`.

## Implemented fixes

**Cooperative original shutdown.** The client marks the original pending Future. At complete server-owned work boundaries—between active-chunk iterations and before a new lighting column—the server may execute that exact Future on its own thread. It never moves world work to the client thread, aborts a thread, skips world saving or weakens file durability. If stopping interrupts a lighting validation pass, the original incomplete-lighting flag remains false so it is retried correctly on reopening; the game is never told that unfinished lighting is complete. Original exception/interrupt behavior and terminated-owner orphan recovery remain intact.

The request holds the server weakly so it cannot retain an old world after returning to title/reopening. The original completed FutureTask releases its callable. Existing server-owned stop calls remain valid.

**Indexed scheduled-tick save queries.** The sampled `WorldServer.func_175712_a` scans the complete ordered scheduled-tick set for every chunk save. A `TreeSet` subtype now maintains a spatial index for those queries. Minecraft's original bounds filter, comparator order, pending-active list, scheduled time/priority, removal and save serialization are retained. Mutating operations update the index. Mutable/subclass block positions are always included in the original-style filter instead of being lost in a stale spatial bucket. Large-range queries fall back to the full iterator. No ticks are dropped, and terrain/noise/structures/seed algorithms are unchanged.

**Useful bounded telemetry.** Added cumulative count/wall/max counters for world ticks, terrain generation, biome decoration, lighting columns, chunk loads, chunk saves, scheduled-tick queries and density noise. Nested totals overlap and do not establish critical-path CPU percentages. Progress sampling now reads the actual Forge SRG world/player/screen/distance fields instead of failing immediately on Vanilla-only names. No per-block or per-chunk disk log flushes were added.

## PC checks versus hardware results

| Check | Before | Candidate | Scope |
|---|---:|---:|---|
| Single-player tick backlog | up to69.084s | unmeasured | Physical PS4 |
| Last sampled continuous Save/Quit wait | at least603.485s | unmeasured | Physical PS4 |
|300save-region queries,120,000scheduled entries | 2706.009ms | 2.823ms | Synthetic Windows C1 test; **not a PS4 speedup** |
| Original world query contents/order | original full scan | equal across49queries | Genuine Forge world on Windows |
| Quit queued inside a busy world tick | starved until old work returns | original task completed at server checkpoint; save/reopen/quit pass | Host-only test barrier, exact final compiled helpers |

The final proof is `launcher-joypad-integration-2.27-v8.json`, bound to build revisionv8 and its exact sparse-image-compiled helpers. It requires real title, genuine Joypad calibration/attack/use/release/dual/unplug checks, two actual world entries, original owner-thread stop, the busy-world pending-quit checkpoint, Save/Quit twice, save reopening and normal JVM exit0. Actual ordered world query results are compared with the original scan. Test-only `BoundaryAgent` delays a server tick until the actual original quit Future is queued; it is never packaged in the launch JAR. Its source/build recipe is included in the reference directory. Host GPU and null OpenAL do not establish physical PS4 rendering, audio or controller acceptance.

`launcher-server-work-reference-2.27-v8.json` binds indexed-query ordering/removal, negative boundaries, mutable-position fallback, addAll/clone/poll and fail-fast tests. `launcher-forge-stop-reference-2.27-v8.json` verifies original task execution only by its owner or after owner termination, interruptions/failures, and the weak server reference. Modern FO49/Controlify/auth/input/graphics references, Vanilla/standalone-M5 transform comparisons, package crypto, all extracted payloads, keystone and preservation checks remain required.

No new PS4 throughput, mob-response, FPS or world-generation improvement is claimed yet. The indexed query is a real optimization of a sampled bottleneck; the remaining terrain/lighting cost needs the new console counters. **Standalone Vanilla/OptiFine world algorithms and the modern1.20.1engine remain unchanged.**

## Preservation and build inputs

Controller instance path: `/data/ps4java/launcher/v1/instances/i-legacy189-controller/game/`; heap1536MiB/Xms768MiB/processors4 unchanged. Modern defaulti-bench204-fo/FO49/Controlify/2GiB, native GPU/C1/audio/LAN/login, original saves/configs and rescue are preserved. All game payloads other than the launch-adapter JAR are byte-identical to2.26. Native archives and controller bridge payloads are byte-identical. See `launcher-focused-delta-2.27-v8.json` and package preservation receipt.

Only revisionv8 is intended for delivery. Earlier unshipped candidate/fixture failures remain archived. v4 rejected an incorrect constructor-shape assumption; an early test incorrectly armed a tick barrier after its server was deliberately stopped and was terminated. Neither counts as a pass. A later strict busy-world acceptance check caught passing the weak-reference wrapper instead of the server into the checkpoint; this was corrected and the unit regression now invokes the exact world-checkpoint route. The rejected run remains archived and does not count as a checkpoint pass. The mutable-position test also caught a fixture state mismatch, repaired before final acceptance. No earlier2.27PKG is delivered.

Build: validate retained policies with `python -X utf8 native/launcher-v227/prepare_repair.py`; run `build.py v8`, exact-candidate reference/regression checks, `package.py`, keystone/preservation/repair checks, then `deliver.py`. Dependencies remain hash-bound historical toolchain/artifact inputs; a complete clean-machine rebuild of the entire historical engine is not claimed. Private decompiled game analysis stays outside the repository and package. No original Minecraft/OptiFine/Joypad JARs or credentials are bundled.

Expected package: `/data/pkg/OrbisCraft-Launcher-2.27.pkg`. **Only native-launcher-delivery-2.27-v8.json establishes full-file FTP SHA-256 verification.** No installation, launch or PS4 remote control is performed by the tools.

## Next meaningful PS4 test

Install only2.27. Open the existing Minecraft1.8.9Controller test world with unchanged resolution/distance/settings. Briefly check mobs responding to hits and block updates in a settled area; explore new terrain for2–3minutes, then Save and Quit. If it completes, reopen once and Quit Game. Report server/mob responsiveness, terrain delay and save time. If Save/Quit shows no progress for60seconds, leave the app open with FTP enabled for live collection. No new world/reset, benchmark copy, modern-world import or multiplayer retest is required.
