# Minecraft C1 1.70: corrected AMD64 dispatch, meaningful game retry

Application **PS4 Java Minecraft JIT**, `PSJV00003`, version1.70. Build `c09fb762-91c2-4006-825c-735f75e1e9c5`. Package SHA-256 `f8aa156b471838195de38f7630bcb02a929d0e34fa375d946d704e191e466c20`, 685,899,776 bytes. Remote destination `/data/pkg/PS4-Java-Minecraft-JIT-1.70.pkg`. Consult the delivery receipt for completed full-file readback verification; local package validation alone is not delivery or console execution.

## Confirmed failure fixed

1.69crashed inside JNI_CreateJavaVM's Java module initialization after its reported13.415682seconds; Minecraft and the in-game validation suite had not started. Its archive contained both32-bit and64-bit variants of three generator units. A byte-identical relink proves that32-bit virtual/interface dispatch was selected. The emitted class load from RCX matches the fatal code, while AMD64's actual receiver is RSI and requires the compressed-class-pointer path. There was no watchdog expiry, controlled game exit or demonstrated GPU/world/OOM failure. Read `docs/native-minecraft-c1-1.69-crash.md` and `artifacts/minecraft-c1-1.69-crash-v1.json`.

The1.70archive removes the three unintended32-bit members. All568remaining members are byte-identical, preserving the native BSD divide-signal fix, compiler, GC, safepoint and1GiB heap code. Eight duplicate strong definitions are eliminated; the remaining archive has none. Its final link map selects `cpu-x86-vtableStubs_x86_64.o`. The full-core future builder in `native/hotspot-c1-orbis-v10` applies the architecture exclusion specified by upstream OpenJDK's `CompileJvm.gmk`. Ten wrong-width source files are filtered before future full builds; only three had successfully entered the original archive. No full-core recompilation is claimed or required for this byte-preserving fix.

## Bundled game validation

The exact seven-phase C1/GC/JNI/thread suite remains a prerequisite in the actual game VM. A new dispatch regression follows it: eight concrete receiver classes, actual C1 virtual/interface/hash call sites,16,392checks, HashSet operations, three null-receiver exceptions and checksum2,503,898,681,344. Native inspection requires installed/in-use level1C1 method status31 for all three tested call sites. A failure is recorded and stops before game launch; it is not faked as success or retried forever.

The original Minecraft1.20.1demo, external libraries/assets and separate pregenerated profile remain. The native AMD Mesa/Zink/RADV/GNM renderer, visible cursor, direct USB input, audio, filesystem, JNI and networking fixes are retained. The original signed game JAR is unchanged. The original working Zero builds, packages and save locations are preserved. No firmware/account/systemDNS/certificate-validation changes or PS4 remote control.

The game uses interactive mode, a1GiB maximum Java heap,64MiB code cache and the previously selected processor cap. Compilation is unrestricted beyond the intentionally interpreted paired-loop comparator; no C2 support or Minecraft speedup is claimed. No arbitrary title/world/gameplay deadline is installed. The existing startup recovery remains progress-aware and disarms forced startup termination once the actual render loop is observed; stalled gameplay is reported only.

Sparse native CPU/frame/memory/IO telemetry and Java heap/GC/world progress remain. Ten-second observations inspect actual `enn.f(boolean)` entry and OSR nmethods and code-cache/compiler counters. Accumulated compiler counters are approximate, not exclusive CPU profiles. Frame timestamps, game method compilation and world presence must be read independently of coarse user-visible observations. The standalone benchmark and PC timings cannot establish game performance.

## Checks and next action

Host interpreter and real C1 dispatch results/checks/checksum agree. The host compiler log confirms the three dispatch methods as C1. The unchanged seven-phase host suite passes with all15C1 methods and the comparator excluded. Host native target inspections remain explicitly skipped. The preserved startup/untimed-game policy executables and new strict receiver cases pass. Strict target linking, ELF/SELF/TLS structure, package cryptography and all588extracted payload comparisons pass. Console validation of this correction remains pending.

Manually install and launch1.70. If the title appears, choose Play Demo World, test movement/look/jump, Save and Quit to Title, reopen once, then Quit Game. If startup/loading shows no visible progress for three minutes, leave the application open and report the current screen; retrieve live FTP telemetry rather than waiting hours or closing it through the PS4 system. On crash, leave that error screen without launching another build.

Use `python native/minecraft-c1-v170/collect.py`. It binds the delivered package/build/run and preserves partial or changing evidence. Actual game C1 proof also requires the new dispatch record, empty native fault data and no associated JVM fatal error. A world/player observation alone cannot certify input usability, saving, reload or playable FPS. Identify the first real blocker or compare phase-specific PS4 timings before another package.

Artifacts: `minecraft-c1-build-1.70-v1.json`, `minecraft-c1-reference-1.70-v1.json`, `minecraft-c1-package-1.70-v1.json`, `minecraft-c1-delivery-1.70-v1.json` and final `minecraft-c1-handoff-1.70-v1.json`. Earlier failed local attempts and all previous evidence remain preserved. The private historical source-provenance qualifications remain; no public release or whole-binary reproducibility is claimed.
