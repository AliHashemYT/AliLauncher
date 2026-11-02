# GPU1.62 interactive delivery

Uploaded and fully readback-verified: `/data/pkg/PS4-Java-GPU-Probe-1.62.pkg` at 192.168.1.18:2121.

PKG 639369216 bytes; SHA256 `c245950dd74b04747d0c78fba74d786d974c4766681b4d7715f9db470d32d88e`; build `63fd4579-b9fa-4663-9c73-d175387d435e`.

The user image proves the original Minecraft Java1.20.1 Demo title on base PS4/FW11.00. It does not prove world loading or playable performance. Retrieved1.61 logs explain both short stays: stable title, launcher normal stop request and Minecraft `Stopping!` occur together at07:37:26/run1995265 and07:25:32/run2064942. Exit hooks are0; final JVM uptimes696.571/697.906s are below900s, with no watchdog timeout. The diagnostic observer requested shutdown after25 stable title observations. The raw acknowledgment counter0 remains recorded; no VideoOut acknowledgment is invented and the older strict reader remains unchanged.

1.62 sets interactive mode explicitly. Its title observer never requests automatic stop. Diagnostic mode retains its own bounded title test. Native recovery applies only before the original render loop, with900s elapsed plus120s of no progress; actual swaps/polls extend progressing startup. Entering the real render loop permanently disarms forced recovery. Later stalls are report-only so a world/save is not killed by a gameplay timer. A true hang requires manual system-close.

Existing4431 JNI registrations, exact510 VM members, module image, GPU/memory/socket/callback/file durability fixes and64 of65 runtime payloads remain. The bridge JAR changes, with three new policy/frame/telemetry objects and lifecycle integration. Prior411+19, Socket35, durability39 and48 game-file preflight gates remain before original signed Main. The existing official demo restrictions and certificate validation remain. No new controller/OBS/browser automation or system settings changes.

References:725 injected-clock/frame-policy checks; actual signed desktop title held open for at least15s with no launcher stop; explicit diagnostic and native-JNI title references;403 reader failure/schema checks and7 filename cases. These are PC/reference results, not1.62 hardware success. Frame completion FPS/intervals, owner-thread input counters and Java heap/FPS are sampled at10s intervals. Native telemetry is capped8640 records; no per-frame disk writes or performance rewrite. Frame-completion intervals are not GPU-only timings.

Manual next test: install1.62 and launch once. Startup previously took about12 minutes; this build should remain open after the title. Select Play Demo World using the connected keyboard/mouse. If it loads, try movement, mouse look and jumping. Escape → Save and Quit to Title, then Quit Game. Report title/input/world/movement/save/normal exit separately. Leave FTP enabled. A responsive game has no15-minute cutoff. Do not repeat standalone input drills. On a crash/hang, leave the logs without launching an older probe. World save/reload, sustained gameplay, performance, controller mods, Fabric and JIT remain unverified.

See [implementation and evidence](native-minecraft-interactive-1.62-build.md). Console receiver: `native/gpu/window-delivery-v162/record-v2.py`; raw telemetry is run-bound `v162-N-telemetry.jsonl`. Public binary redistribution and complete reproducibility remain unestablished.
