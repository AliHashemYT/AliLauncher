# Minecraft C1 integration 1.69: delivered, console measurements pending

The expanded C1 1.68 suite is verified on the base PS4, firmware 11.00. This package moves that runtime into the actual original Minecraft Java 1.20.1 demo. It is not another standalone compiler probe.

- Remote package: `/data/pkg/PS4-Java-Minecraft-JIT-1.69.pkg`
- Application: **PS4 Java Minecraft JIT**, title ID `PSJV00003`, version `1.69`
- Build ID: `31b3c382-b769-4556-a36e-18d8d1810167`
- Package SHA-256: `3b704a49e223e7e6c3f2c4dd051bb8462be78c84af20d0c25b084a07e13793ab`
- Size: 685,899,776 bytes. Complete FTP readback matches the local file.

The final v3 executable keeps the working Mesa/Zink/RADV/GNM hardware path, software cursor, direct USB input, native libraries, filesystem, JNI and networking/TLS checks. Original signed game files, demo restrictions, original assets and external isolated pregenerated save profile remain unchanged. No account, firmware, system DNS or certificate-validation changes were made. No remote PS4 control was used.

The real x86/C1 VM archive differs from the console-tested 1.68 archive in exactly one of 571 members: the original 1 GiB game heap policy replaces the isolated test's 64 MiB policy. The native BSD integer-FPE correction is unchanged. The game uses a separately checked 64 MiB code cache, C1 threshold 1000 and synchronous compilation for this first integration. The previous compile-only filter is removed. Only the paired benchmark's interpreted-reference methods are excluded. No C2 support is claimed.

The exact seven-phase Java/JNI suite gates the actual game VM before its original pre-game compatibility checks. The obsolete Zero-specific A/B benchmark and the separate timed-world recovery object are removed. The original Zero packages and every intermediate candidate are retained. The v1/v2 candidates were not uploaded; final v3 adds actual entry and OSR metadata for the original client's private render method `enn.f(boolean)` / `(Z)V`. The method descriptor was checked against the byte-identical signed client JAR. Native inspection neither rewrites nor replaces game code. Sparse compiler counters are approximate snapshots, not exclusive CPU timings.

Interactive mode has no title-detection exit or arbitrary gameplay deadline. The original progress-aware startup watchdog remains; once the actual render loop is observed it permanently disarms forced startup termination. Stalled gameplay is reported only. The existing native frame/CPU/heap/GC/world observations remain sparse; C1 metadata is sampled with the ten-second Java observer. Shutdown evidence distinguishes the game's original exit hook from VM destruction and launcher recovery.

Host checks passed the seven-phase semantic reference with unrestricted C1, 1 GiB heap, all 15 actual C1 method records and an excluded interpreted comparator. Host native method/GC identity inspection is explicitly skipped and cannot replace PS4 proof. Strict linking, ELF/SELF/TLS structure, package cryptography and all 589 extracted payload comparisons passed. The preserved strict reader's 13 tests and five new game-evidence tests passed; the preserved startup/untimed-game policy executables passed. These checks do not certify Minecraft C1 execution or FPS on PS4.

## Next hardware evidence

Manually install and launch. Check the real title screen, choose Play Demo World, move/look/jump, Save and Quit to Title, reopen the save, then Quit Game. Record coarse visible times and usability; actual frame and timing counters are collected independently. If loading appears static for three minutes, leave the app open and retrieve live telemetry instead of inferring deadlock or waiting hours. On crash, keep that screen and FTP enabled.

Run `python native/minecraft-c1-v169/collect.py` after the report. Its receipt binds the delivered package hash, build and run, preserves partial/changing records and checks the actual game method's C1/OSR metadata. Missing or changing records suppress final success claims. World/player presence alone does not certify controls, saves, reload or playable FPS. The 1.68 loop ratio and desktop timings must never be substituted for Minecraft speedup.

Use `artifacts/minecraft-c1-handoff-1.69-v1.json` for the final generated-output preservation index and exact build/package/delivery receipts. The original upload script produced a duplicated word in its receipt filename; the canonical `artifacts/minecraft-c1-delivery-1.69-v1.json` explicitly binds that unchanged original receipt. `stage-v2.py` corrects only this local naming error and was not rerun against the already delivered package. Historical private source-provenance qualifications remain; this is not yet a public release or a whole-binary reproducibility claim.
