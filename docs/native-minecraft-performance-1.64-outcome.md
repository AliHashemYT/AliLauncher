# GPU 1.64: measured CPU bottleneck and C1 development

This report records the real base-PS4 firmware11.00 run, not confirmed world gameplay. The visible menu and input remain established from earlier hardware tests; no world/player was observed in1.64.

Build `5d69b3be-f47b-4aae-b16a-825d25f768ce`, run`1909161`, package SHA256 `9a8705590f67f60f3d1a803450c545633ac4d26fd4ac0f02c5407c65efe4a71b`.

Raw double-read FTP receipt: `D:/PS4-Java-Builds/minecraft-console-1.64/run-20261021T222249136418Z/console-receipt.json`. Phase-specific analysis and hashes: `artifacts/minecraft-performance-1.64-outcome-v1.json`. Post-run save inspection: `D:/PS4-Java-Builds/world164-postrun/run-20261021T223014414810Z/report.json`.

## What the server was doing

At Java observer elapsed642.986s the server is RUNNABLE inside BigInteger Montgomery arithmetic/Miller-Rabin, generating its RSA keypair. It subsequently leaves that stage. At seven samples from673.090s through853.395s it is WAITING on `CompletableFuture.join`, through obfuscated`aht.a` and`ahr.<init>`. The official mappings identify these as `ChunkTaskPriorityQueueSorter.getProcessor` and `ChunkMap` construction.

At those same seven observations, Worker-Main-4 and Worker-Main-5 are RUNNABLE in changing Perlin/Simplex/normal-noise, density-function and biome-selection stacks. Official mappings identify `dwf`, `dwi`, `dwk`, `dwh`, `dhe`, `cnx` and `cno`. This is actual sampled computation while the server waits for asynchronous work. It is not evidence that the server is permanently deadlocked, nor proof that a particular chunk completed.

The original loading listener reports0full spawn chunks,0status entries and529target chunks throughout21samples from653.005s to853.395s. These are real listener values. Since level construction has not finished,0% is not a measurement of noise computation or chunk-file throughput. No server-ready, spawn-preparation, world/player or completed-save event is established.

1.64 deliberately ends with isolated diagnostic recovery: reason1, exit124. It requested a normal stop after180seconds of loading; that request did not complete within the grace interval. Native recovery occurs after the first title plus360seconds. This is neither a clean game quit nor a recorded native crash. The fault file is empty; no associated fatal error was retrieved. Interactive gameplay mode retains its separate untimed policy.

## Saved-world verification

The exact delivered config still selects `/data/ps4java/performance-worlds/pregen-20261021t173123966252z/game`. All source/config/options and save files were read twice without writes by the collector.22of24delivered files remain byte-identical; `level.dat` and `level.dat_old` changed. Decoding the original/current NBT shows only `LastPlayed` changed in the main data. A new3-byte`session.lock` exists, and an empty datapacks directory was created. The main world version remains1.20.1/DataVersion3465, seed−343522682, time80, spawn(−48,69,64), player(−37.5,76,66.5), with529full/lit terrain chunks and complete spawn/player3×3coverage.

The world metadata rewrite and lock creation establish that the intended profile was found and accessed by Minecraft. All terrain region bytes are still intact. They do not establish that the server read every chunk into memory or reached a usable world. No lock/permission error appears in the captured game log. The FTP collector did not test write permissions, remove a lock, change permissions, or overwrite any save. A lock file remaining after process termination is not proof of an active file lock.

## Measurements and comparison

| Measurement | 1.63 | 1.64 |
| --- | --- | --- |
| First-title metric poll bounds, Java bridge origin |534.471–544.483s |502.796–512.811s |
| Valid steady menu samples |2;7.5FPS/137.45ms mean |None: diagnostic click queued immediately after stable title |
| Coherent native loading interval |2.012FPS/497.001ms |1.944FPS/514.345ms |
| JVM-reported processors |1 |3 |
| Loading process CPU |Not captured |2.966core equivalents over valid sampled intervals |
| Loading aggregate GC time |1629ms over410.424s |93ms over200.390s |

The loading intervals differ in phase/duration, profile and concurrent work. There is no measured loading-FPS improvement. The earlier title poll bounds are encouraging, but multiple changes and sparse observations prevent causal attribution. The startup figures start at the Java bridge, not application launch. Native first-title timestamp500.796s has a different origin and is not subtracted from the Java clock.

The native frame window is705.963–837.121s,255completed frames over131.158s. Its SELF-process CPU samples cover141.250s because the first sample includes the preceding native sampling interval. They total418.927447CPU seconds, approximately2.966CPU cores, with affinity mask0x3f(six bits) and unchanged affinity. This measures the complete process, not individual Java threads. Native thread-name scans are incomplete and not PID-certified; their per-thread figures are not used to assign CPU shares.

Java GC is only0.0464% of the sampled loading interval. Peak sampled Java heap is350,637,936bytes(~334MiB) below the1GiBmaximum. This does not measure native/GPU memory or prove every allocation has headroom. There is no captured OOM.

Native API call-wall deltas per completed loading frame: swap1.2884ms, poll including callbacks0.0737ms, draw calls0.0108ms, uploads0.1732ms, software cursor0.1389ms, trace0.0104ms; no fsync call in this window. These categories may overlap, include waits, and omit asynchronous GPU execution. They cannot be summed into exclusive CPU/GPU percentages or used to label every remaining millisecond as Java interpretation. Together with actual worker stacks and process CPU they justify prioritizing Java execution, without rewriting the already active Zink/RADV/GNM renderer.

The exact raw-bit A/B succeeds in the same console VM:96checks in each arm, checksum9516446150656in both. Raw-bit loop8,614,790→2,274,304ns(3.788×); direct-buffer float loop84,920,080→78,156,748ns(1.087×). Fixed arm order, synthetic workload and shared process mean this is not a whole-game speedup claim.

## Executable code and C1 implementation

The console executes all232bytes of the bounded generated-code test as intended:100checks,121normal executions, correct checksums, RX protection5, valid canaries/containment, and successful signal/mask restoration, RW restoration and unmap. No Java objects are touched. This proves executable native code in this environment; it does not prove C1, compiled Java frames, GC, safepoints or deoptimization.

Development now includes a separate x86/template-interpreter/C1 build from the same pinned OpenJDK source. The working Zero archive remains unchanged. `artifacts/hotspot-c1-orbis-link-v7.json` records a strict successful link with real upstream C1 compiler/backend, shared VM recompiled for x86 layout, SerialGC C1 barriers, amd64 assembly and Orbis context adapter. No unresolved-symbol suppression or successful placeholder implementation is used. The context adapter has97host checks; hardware signal redirection/compiled-frame behavior still needs validation. Failed earlier compiler/link attempts remain preserved.

`artifacts/hotspot-c1-validation-v6.json` supplies a minimal Java integer method and a target inspector that requires an installed, in-use level1C1nmethod.144edge-case checks plus an independent arithmetic checksum and bounded timing run are required. Desktop C1 XML confirms actual C1 compilation of the method; the desktop host-reference result is explicitly3, not target success7.19injected JNI failure/cleanup cases check the actual target session harness.8injected code-cache cases check denial, query bounds/canaries, permission restoration and release.

The remaining hardware gates are concrete: a16MiBC1code-cache permission policy, first x86 JVM startup, actual compiled Java result7/native nmethod status31, then compiled-frame GC/safepoint/exception/JNI stress. The existing Java data heap remains non-executable. A failed permission check stops before creating the experimental VM; no kernel permission change or certificate bypass is attempted. If stock RWX code-cache policy is rejected, verified write/execute aliases or explicit code-cache publication/patching changes are required before this C1 implementation can run.

## Progress observer implementation

`native/execution-progress-v1` adds cumulative4096-backward-branch batches and last sampled class/method/BCI for registered threads in this process. Its bounded, lock-free native snapshot does not require rendering or the Java observer. It was tested with16concurrent writers,20concurrent snapshots, capacity/overflow cases and fullJSON parsing, then cross-compiled and strictly linked into a new unpublished derivative.508of510VMmembers remain byte-identical; existing bitcast fixes and static JNI rows remain retained. This candidate is not packaged or console-verified. Negative-branch execution also counts a spinning loop: it must never be called completed chunks or used alone to declare forward progress.

## Next console test

The standalone1.65C1test is limited to180seconds and opens no Minecraft world. It checks code-cache policy, starts the separate x86 VM, compiles only the small arithmetic kernel, inspects its real nmethod, and records correctness/timing/cleanup. It is the next meaningful performance gate, not another loading-FPS adjustment. The package is separately validated and recorded under `artifacts/c1-standalone-package-1.65-v1.json`; delivery and console results must be consulted independently. Until its actual console results pass, faster game startup, playable worlds and C1 game performance remain unverified.

The known real-game truststore (`trustAnchors` empty), OpenAL game-library load and narrator limitations remain recorded. Existing TLS certificate checks are not bypassed. They are not misclassified as this run's observed CPU/world-entry state.
