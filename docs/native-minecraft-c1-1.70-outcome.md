# Minecraft C1 1.70: 100% spawn preparation, confirmed Java handoff failure

Evidence: [outcome receipt](../artifacts/minecraft-c1-console-1.70-outcome-v1.json), backed by the stable double-read FTP collection at `D:/PS4-Java-Builds/minecraft-c1-console-1.70/run-20261022T051332088372Z/receipt.json`. Run `2087468`, build `c09fb762-91c2-4006-825c-735f75e1e9c5`, package SHA256 `f8aa156b471838195de38f7630bcb02a929d0e34fa375d946d704e191e466c20`. The user independently reported substantially better FPS and a 100% loading screen, but no playable world.

## Exact exit

Minecraft's original crash report says `Description: Load world`. The root exception is `java.lang.UnsatisfiedLinkError: 'void java.net.NetworkInterface.init()'`. It poisons `NetworkInterface` and Netty `NetUtil`/`DefaultChannelId` initialization. When Minecraft binds its integrated server's original `LocalServerChannel`, `NoClassDefFoundError: Could not initialize class io.netty.channel.DefaultChannelId` propagates through the real demo-button callback.

Minecraft then invokes the actual VM exit hook with code **-1**, recorded in `v170-2087468-minecraft-exit.json` and the final `shell-exit-request` trace. The native fault file is empty and no associated fatal JVM log exists. Automatic title exit and gameplay deadlines are both disabled. This is a Java crash report followed by the game's error exit, rather than evidence of a watchdog or native crash. No client world/player was observed.

The sparse read-only spawn listener reaches **529/529 full chunks, 100%**, at Java observer elapsed `217214 ms`; this establishes progress, not gameplay. The original game log records integrated-server start at `04:57:53`, start-region preparation at `04:58:25`, spawn preparation `Time elapsed: 37510 ms` at `04:59:02`, and the client crash report at `04:59:05`.

## Measured performance and CPU

Native completed-frame intervals in the steady menu measured **58.923, 59.996 and 58.076 FPS**. The worst observed completed-frame interval was **14057.222 ms** during a transition. These measurements include actual presentation and are not GPU busy-time measurements or world FPS. The Java observer first detects the actual title at **83.739 s**; the native session records first frame **81.455 s** and stable title **99.999 s**. Those counters retain their respective observer origins and sampling/stability rules; they are not interchangeable timestamps.

The guarded native affinity query observes mask **0x3f**, six allowed bits on the queried worker/thread. No affinity was changed. Java reports **3 processors**, set by `-XX:ActiveProcessorCount=3`; two `Worker-Main` threads and one `C1 CompilerThread0` are visible. This limits pool sizing, not hard pinning of the whole process to three cores. Process CPU sampling peaks around two core-equivalents during loading. ThreadMXBean CPU times are unsupported; the native thread-name scan is truncated and not PID-certified, so exact render/server/compiler CPU shares cannot be assigned from it.

The actual original game method **`enn.f(Z)V`** is installed/in-use C1 code (status31). The last code-cache sample reports **9075 compilations, 9742 nmethods, 247 OSR compilations**, zero bailouts/compiler stops, and approximately **6517 ms accumulated compiler time**. The seven-phase exception/GC/thread/JNI suite and compiled virtual/interface/HashSet/null regression also pass in the actual game VM. This verifies C1 for the observed game work; it does not establish the percentage of all time spent interpreted or compiled.

## RAM and GC

| Resource | Observed/configured 1.70 value | Limit of evidence |
| --- | --- | --- |
| Java heap | `-Xms8m -Xmx1024m`; usable maximum/peak committed 1037959168 bytes (989.875 MiB) | Commitment is not live Java usage |
| Live Java heap | Peak sparse world-observer sample 806647432 bytes, about **769.3 MiB** | Not an allocation high-water measurement |
| GC | Last sample 92 collections, **22638 ms** accumulated | GC contributes stalls; no OOM was logged |
| Physical direct backing tracked by heap adapter | 1090519040 bytes held/peak | Does not enumerate all GPU/native allocations; cumulative zeroed bytes are not resident memory |
| C1 code cache | 64 MiB maximum; 16121856 bytes committed at last sample | Contains compiled methods and supporting code |
| Metaspace / thread stacks | Limits configured, separate actual totals missing in 1.70 | New 1.71 telemetry measures these |
| RSS | Kernel raw maximum 1914736 | Units not independently verified; do not convert to GiB |
| Flexible/direct free pools, GPU/native attribution | No complete 1.70 accounting | Safe maximum process heap is **not established** |

A larger heap is not a repair for the confirmed missing JNI method. Keep 1 GiB for the bundled retry and collect memory headroom. Consider 1.5/2 GiB only after checking the direct-heap reservation policy, native/GPU headroom and actual GC behavior; changing `-Xmx` alone is insufficient for this port.

## Highest-impact confirmed performance defect

1.70 records **87887 fsync calls / 87.300 seconds accumulated call wall time**, including game saves and diagnostics; Java callbacks inside polling accumulate **86.387 seconds**. These times overlap and include waits: they are not exclusive CPU-time categories, and subtracting 87 seconds from startup would be invalid.

The phase limiter recognizes `Zero VM phase ` but the C1 runtime emits `C1 VM phase `, bypassing that limiter. Replay through the fixed filter retains **2153 of 127907 records**, including **all 1440 functional records**. The corrected sampler retains the first four and power-of-two repeats of internal phases. It does **not** skip or weaken Minecraft save fsync. The record reduction is proven on host; time saved awaits the next actual PS4 run.

## Bundled next candidate

1.71 adds twelve native `NetworkInterface` JNI entrypoints and a real original-Netty local client/server roundtrip before Minecraft. Public BSD interface enumeration is used when available; unavailable/invalid native queries raise `SocketException`, allowing Netty's own fallback. No synthetic console interface/MAC/address is manufactured. Native MTU queries remain explicitly unsupported and throw rather than inventing a value.

It also repairs C1 phase sampling, uses a guarded maximum-four-processor pool-sizing experiment within the observed affinity, runs a bounded checksum-verified fixed-work Java-thread experiment at 3/4/5/6 workers when allowed, adds read-only direct/flexible-pool snapshots, Java-thread stack reservation totals, metaspace usage/commitment/reservation, and change-triggered read-only chunk progress. The explicit-thread microbenchmark is **not** an ActiveProcessorCount matrix or a Minecraft performance benchmark.

Existing AMD GPU code, cursor, input, audio, signed game files, 1 GiB heap, C1 archive, untimed interactive mode and isolated pregenerated profile remain. The next target is an actual playable world, then save/reload. The original signed client is unmodified. No new gameplay/performance claim is made until console evidence arrives.

Separate known issue: original online-service requests still report an empty trust-anchor store. The local TLS prerequisite passes, but this does not verify those service requests. Certificate verification has not been bypassed.
