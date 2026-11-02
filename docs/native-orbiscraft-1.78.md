# OrbisCraft 1.77 evidence and focused 1.78 candidate — 2026-10-22

The physical baseline is now **1.77**, build `8ddce3de-d627-495e-9f75-a592f7c8de13`.
It preserves the user-confirmed 1.75 LAN hosting/Windows joining, audio, C1 and
hardware rendering milestone. Do not redeploy the failed 1.76 allocator build.

## Physical console evidence

`artifacts/minecraft-c1-1.77-outcome-v1.json` binds two separately collected,
stable, package-bound sessions and their raw logs. Save/config/crash/screenshot
backup: `artifacts/minecraft-c1-1.77-preserved-v1.json` (70 files, 54,841,114 bytes).
Original console files were read only. This is not an atomic filesystem snapshot.

| Real PS4 measurement | 1.77 baseline | 1.78 |
|---|---:|---|
| First title observed | 29.560 / 29.751 s | Pending physical test |
| Loading screen to client world/player | 51.516 / 45.621 / 53.840 s | Pending physical test |
| Original spawn-preparation log | 35.915 / 29.369 / 35.386 s | Pending physical test |
| GC time increase within sampled loading windows | 14.291 / 9.064 / 13.924 s | Pending physical test |
| Window covered by those GC samples | 41.503 / 41.611 / 43.357 s | Pending physical test |
| Configured maximum Java heap | 1536 MiB | 1536 MiB; unchanged |
| Initial Java heap | 128 MiB | 768 MiB candidate |
| Cores allowed by actual affinity | 6 | No affinity change |
| VM processor count / C1 compiler threads | 4 / 1 | Unchanged |

These entries open the existing `Demo_World`; they are not fresh-world generation
benchmarks. World/player polling has approximately two-second resolution; it is
not an exact first-controllable-frame timestamp. These numbers supersede older
95.5 s spawn observations, which were different runs, not matched controls.

### Exact F2 link failure

Session `1792680833909234`:

* 15:03:07: original Minecraft logs screenshot `2026-10-22_15.03.06.png` saved.
* 15:03:13–15:03:19: integrated server stops and saves all three dimensions.
* 15:03:20: Minecraft reports `mouseClicked event handler`, caused by
  `java.lang.Error: Orbis is not a supported OS platform.`
* Stack: `ProcessImpl$Platform.get` → `ProcessImpl.<clinit>` →
  `ProcessBuilder.start` → `Runtime.exec` → original Minecraft `ac$b.c` →
  original screen/file-click handler. Native fault file is empty. The Java
  error causes the game's error exit; there is no evidence of a GPU fault.

The archived PNG has a valid signature and **1920×1080 IHDR**, 1,346,124 bytes,
SHA256 `0b5804350153c0f6b8a55d584d327d79c2ec2446e3ff73ba9dfd4809c593e5e1`.
The crash report `crash-2026-10-22_15.03.20-client.txt` is preserved separately.
Session `1792681455802069` later enters the world, saves every dimension and
quits normally; it must not be conflated with the F2 failure.

### Native 1080p evidence and performance limits

The screenshot is produced by the original game's screenshot path. It establishes
a 1920×1080 captured framebuffer. Native telemetry independently reports 1920×1080
registered scanout, pitch 1920, four buffers and increasing acknowledged flips;
the physical HDMI output is 1920×1080. For example, session 1792681455802069 at
60,492 ms records 1,556 submissions / 1,532 acknowledgments after switching.
This is stronger evidence than an HDMI mode string or a successful EGL call.

For complete independent cross-checking, 1.78 adds actual game render-target
texture/viewport fields, GLFW framebuffer dimensions, EGL queried surface extent,
GL viewport and draw/read FBO identifiers. These new fields are console-pending.
It retains the working VideoOut lease ownership repair, F8 recovery and failed
higher-mode persistent 720p fallback. The marker remains named
`/data/ps4java/orbiscraft-1.76-display.pending` because that adapter is unchanged.

Unmatched world intervals in the first session averaged 45.43 FPS at 720p (four
intervals) and 30.32 FPS at 1080p (27 intervals). The second run's 15 world
intervals at 1080p averaged 26.14 FPS. Different views, interaction and workloads
make these **unsuitable as a controlled resolution comparison**. Render distance
16, simulation distance 12, vsync false and cap 70 were found in the backed-up
options; that is an end-of-run settings snapshot, not proof of every interval.

In the second run, world process CPU averages 4.29 core-equivalents across the
observed six cores. WSI completion waits average 17.03 ms per presented frame;
swap CPU wall time 3.87 ms, uploads 4.37 ms, event polling including Java callbacks
1.44 ms. These timings overlap and may occur on different threads; do not add
them or interpret WSI waits as GPU busy percent. No hardware GPU timestamp or
per-Java-thread CPU measurement is available. Evidence supports investigating
both CPU/GC and completion/pacing costs, not declaring the GPU idle or replacing
the renderer. Logical Vulkan pipeline construction was a small cumulative cost.

### Memory admission

Actual queried direct capacity is 4.5 GiB; it is not total free PS4 RAM. Minimum
largest free direct spans: 1009.23 / 896 MiB. Minimum flexible spans are recorded
per run in the bound outcome. Logical Vulkan allocation peaks: approximately
440.42 / 634.73 MiB; tracked allocation failures: zero in both runs. No unknown
frees/tracking overflow were observed. This does not measure all native resident
memory or prove the absence of leaks. Java heap, actual C1 cache/metaspace and
stack-reservation samples remain in each raw session; values are not all the
same instant and must not be blindly added to driver allocations.

No safe 2 GiB console heap has been established. Reserving another 512 MiB could
leave insufficient graphics/native contiguous headroom at 1080p. 1.78 keeps Xmx
1536m, no new allocator interposition, no 3/4 GiB option. Existing guarded 2048
config admission remains an unverified developer experiment; it is not the
deployed setting. Initial heap 768m is below the already observed committed heap
and does not increase the maximum reservation. If admission falls back to 1 GiB,
768m still fits. Actual console memory/GC effects must be measured after launch.

## Implemented 1.78 changes

1. A small `java.base` patch JAR builds `ProcessBuilder` from pinned public
   OpenJDK source commit `4393b4c31a406bdf46aea1c092c1828846a5b962`, with its
   original license header/notices. On Orbis only, unsupported subprocesses fail
   with checked `IOException` **before** `ProcessImpl` initializes. Minecraft's
   existing handler catches that error safely. The original saved-screenshot
   chat message/file remains. No viewer is pretended to exist, process success
   is not faked, and signed Minecraft bytes are unchanged. Desktop OS behavior
   is preserved. The JAR hash is checked before VM creation and in game preflight.
2. Xms 768m targets measured SerialGC churn during world loading. Xmx, SerialGC,
   CPU4, six allowed affinity bits, one background C1 compiler, original saves,
   spawn preparation and durability semantics remain unchanged. Config permits
   initialHeapMiB 128/512/768/1024 for a controlled comparison without another
   package. This is a real allocation-policy change, not a speedup claim.
3. Low-volume GC pause/cause logs are separate per run (`v178-<run>-gc.log`).
   No per-frame logging or heavyweight startup suites are enabled.
4. Independent render dimensions are sampled on the render thread once a second
   and published in the existing ten-second JSON. Queries do not read pixels,
   force completion, change GL state or run from the log thread.
5. F7 frame statistics reset when the framebuffer extent changes, so its average
   and 1% lows do not mix old and new resolutions. Normal gameplay stalls remain
   in the statistics; they are not discarded to make FPS look better.

All 568 native VM archive members, the working OpenAL archive, native networking,
WSI/display adapters and original game/assets are retained. The observer JAR has
only read-only render-target measurement added. There is no gameplay timeout,
automatic world click, benchmark shutdown, renderer rewrite or Fabric change.

## Verification, build and next console comparison

Canonical new helpers: `native/minecraft-c1-v178/`. Build report uses **1.78-v2**;
v1 is an unpublished local candidate superseded before delivery because its
source config path still named 1.75. The PC check now asserts the actual compiled
config path is `/data/ps4java/orbiscraft-1.78.ini`. Do not deploy a v1 package.

Commands, from the project root:

```
python native/minecraft-c1-v178/build_v2.py
python native/minecraft-c1-v178/verify.py
python native/minecraft-c1-v178/package-with-runtime.py
python native/minecraft-c1-v178/stage.py
python native/minecraft-c1-v178/finalize.py
```

Builders require fresh output reports; do not overwrite preserved artifacts.
Process patch build/reference: `artifacts/process-compat-1.78-v1.json`.
Paired PC saved-world control: `artifacts/minecraft-heap-host-1.78-v1.json`.
PC references cover checked failures/repeated attempts/pipelines, file preservation,
normal desktop process startup, all five original signed Minecraft OS openers,
native session callbacks, 78 worker lifecycle checks, malformed evidence rejection,
strict config ranges/duplicates, actual ELF allocator graph and render/FPS sampling.
The original allocator-deadlock negative fixture is retained; no global wrappers.

Two PC saved-world runs opened and saved separate copies of the archived PS4
world. At Xms128/768m, pause count was 62/28, full-GC count 6/4, total GC pause
5.841/4.448 s; spawn preparation 8.552/7.502 s. This single ordered pair uses
Windows C1, a prior host controller/bridge and desktop rendering. It validates
compatibility, **not** a statistically controlled speedup or PS4 performance.

Next meaningful physical test: install only the validated 1.78 package, open the
existing world without resetting it, test F2 and click its saved-image link,
check audio/LAN, save/reload and Quit Game. For resolution comparison, remain at
the same location/view/settings, wait for loading to settle, and spend at least
30 seconds at 720p, 900p and 1080p; use F7, F8 if recovery is needed. No repeated
typing exercise is required. Do not force a 2 GiB setting during this comparison.

User installs and controls the PS4. One FTP connection at a time at
192.168.1.18:2121; kernel port 3232 is read-only. Collect every v178 run with
`collect-all-v3.py`, then kernel logs and current saves/screenshots. Preserve all
raw sessions before another launch. No remote control, firmware/account/system
DNS changes, certificate-validation bypass or public Minecraft redistribution.
Actual console F2 safety, speedup, matched-resolution FPS/1% lows and sustained
stability remain pending; forced Close Application safety is still unproven.
