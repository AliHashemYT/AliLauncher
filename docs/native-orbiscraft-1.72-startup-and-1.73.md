# OrbisCraft 1.72 startup regression and 1.73 correction

1.72 did not start Java or Minecraft. This is a confirmed startup orchestration regression, separate from the 1.71 native-thread exhaustion and gameplay freezes. 1.73 fixes that regression and retains the bundled normal-startup, resource and audio changes from 1.72. Their console behavior remains unverified until a new run reaches them.

## Actual console evidence

- Firmware: base PS4, 11.00. FTP: 192.168.1.18:2121.
- 1.72 build: `7096f77b-de55-467f-8c33-de7d860a8bdb`.
- Package SHA256: `f1f1c9e4e428e6a88e622a24516edc87fd12a9397f0d18972fe9c0f6e0444354`.
- Run: `2007281`; collected UTC 2026-10-22 09:43:46.
- Receipt: `D:/PS4-Java-Builds/minecraft-c1-console-1.72/run-20261022T094346491791Z/receipt.json`.
- Analysis: `artifacts/minecraft-c1-1.72-outcome-v1.json`.

All five raw records were read twice and stable. GNM resolution and worker creation succeeded. The worker queried its actual 8 MiB stack successfully. The last operations are:

```json
{"operation":"worker-stack-query","stage":0,"code":0}
{"operation":"worker-joined","stage":0,"code":85}
{"operation":"shell-exit-request","stage":0,"code":85}
```

The summary confirms a joined worker, code85 and no rendering/Java startup. The fault file is empty. There is no VM output, code-cache result, Minecraft log or JVM-exit record for this run. This is an explicit shell return, not evidence of a native crash, a Java exception, a watchdog timeout or a world failure. The trace lacks per-operation timestamps; the process-clock run ID must not be presented as elapsed startup time.

## Exact source cause and correction

`worker_code` starts at `ECANCELED` (85 on the target) to represent not started. Before 1.72, the native diagnostic suite always assigned it. The new gameplay branch skips that suite but failed to replace the sentinel. Every subsequent `if(!worker_code)` was therefore false, including fault restoration, the C1 code-cache gate and Java bootstrap. The worker completed and main explicitly requested shell exit with85.

1.73 sets orchestration status to zero **after successful worker-stack validation**, before selecting the optional developer workload. This marks entry into startup; it does not manufacture a successful probe result. Developer-suite failures still propagate, and normal mode still executes essential signal restoration and executable-code checks before Java. New trace records mark mode selection, the code-cache result and entry into Java bootstrap. Actual game and probe outcomes remain separate.

## Preserved code and behavior

All568 VM archive members are byte-identical to 1.72. The actual Java bridge JAR and all Minecraft launch payloads are also identical. Version-bearing native harness units are rebuilt with a new build UUID and version-specific evidence paths.

The following 1.72 changes remain candidate behavior, not newly proven console results:

- Normal gameplay skips heavy compatibility suites; developer mode retains them. Essential hashes, native registration, mapping/signal and executable-code safety gates remain.
- Persistent actual-game OpenAL provider; asynchronous native PCM path and output counters.
- Java stacks2 MiB, requested native internal thread-object pool4 MiB, raw pthread failure counters and checked lifecycle handling.
- Guarded default `-Xmx1536m`, `-Xms128m`, one background C1 compiler, CPU4 within queried allowed cores. Heap admission may fall back to1 GiB. No3/4 GiB heap support or safe-enlarged-heap claim.
- C1 JIT, AMD Zink/RADV/GNM path, USB input and visible cursor, existing signed game data and demo profile.
- Sparse memory/GPU/frame counters and cooperative SIGTERM observation. Forced OS kills cannot guarantee saving or cleanup.
- No gameplay timer, no world reset, no changes to world-saving fsync.

Optional config is now `/data/ps4java/orbiscraft-1.73.ini`; absence uses the same defaults. No config or save is uploaded by this correction. Existing saves and old packages remain untouched.

## Verification and handoff

`native/minecraft-c1-v173/verify_v2.py` compiles the **actual extracted worker body** with deterministic platform replies. It first reproduces the original 1.72 failure, then verifies26 cases/78 checks against the corrected body: both modes, valid launch, stack failures, invalid GPU identification, developer failures, fault restoration, code-cache failures and Java-bootstrap errors. Required failures stop launch; disabled developer faults do not block gameplay. This is host control-flow evidence, not firmware execution.

Retained C1 arithmetic/exception/object/GC/thread semantics run with both batch and background compilation. Direct-heap guard/error cases and real host1.5/2 GiB page tests, raw-thread return-code preservation, config validation, actual OpenAL mixer/provider lifetime and interactive recovery tests pass again. No host timings are projected onto PS4. Three malformed-output/identity/skip-vs-pass reader tests also pass.

`artifacts/minecraft-c1-reference-1.73-v2.json` is the final reference receipt. The earlier v1 check run used colliding log filenames for config cases; it is retained for history and is not the final evidence source. v2 uses separate logs and all receipt hashes are checked at handoff.

Build/package/delivery/handoff: `artifacts/minecraft-c1-{build,package,delivery,handoff}-1.73-v1.json`. Packaging validates ELF/SELF lifecycle and TLS, package cryptography and every extracted payload; delivery verifies full-file FTP readback. These establish package integrity, not successful console gameplay. Published-source reproducibility limitations inherited from older builders remain recorded; this private package contains legitimate local game/test files and is not a public redistributable release.

1.73 build UUID: `9e0c4f0e-c0bf-454b-b95a-d95e0629fd8c`. Package SHA256: `6bf3e96deb8df15bc327d3e62bcb7fb1ba207eb3dfe6192bca30838b3b39e723`. Title ID remains `PSJV00003`, title OrbisCraft Minecraft JIT. All608 packaged payloads were checked against their extracted bytes.

Next manual test: install `/data/pkg/PS4-Java-Minecraft-JIT-1.73.pkg`, launch OrbisCraft Minecraft JIT, select Play Demo World without resetting the save, move/look and check sound, save/quit to title, reopen, then Quit Game. On a freeze leave the app open for live FTP inspection. Collect using `python native/minecraft-c1-v173/collect.py`. Do not interpret return home alone as successful game exit. No remote controller use, firmware/account/system-DNS changes or HTTPS bypass.
