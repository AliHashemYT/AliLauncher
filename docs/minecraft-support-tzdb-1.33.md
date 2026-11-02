# GPU1.33: timezone runtime resource repair

Target remains native PS4 firmware11.00, Java17Zero, Minecraft1.20.1/Fabric.
GPU1.31 is the accepted combined hardware baseline. GPU1.32 returned home but
did not pass its complete test; preserve that distinction and its raw records.

## Evidence and diagnosis

GPU1.32 run1809930 retained22,357 typed trace records, an empty fault file,
driver log and summary. Original libraries pass255/41; support reports55/31
with only compression group3 failing as `java.lang.NoClassDefFoundError`.
The worker joins and JVM destruction returns0. Later Java window/font/audio
sessions skip. User observed initial native patterns,30–40 seconds black and
normal return home. No new audible-tone or full-success claim follows from this.

See `artifacts/gpu-window-console-1.32-partial.json`, its linked immutable formal
rejection and `artifacts/launcher-progress-minecraft-support-1.32-partial.json`.
The formal collector's exact rejection reason is retained, not rewritten to
match a later diagnosis. Both preflight-captured runs1686280 and1809930 show
the same support55/31 result.

The underlying Java class is present. Its initialization fails earlier:
Log4j calendar setup initializes `sun.util.calendar.ZoneInfoFile`, which opens
`java.home/lib/tzdb.dat`. The1.32 runtime omits that file. Log4j catches the
initial failure; later CommonsCompress ZIP construction calls Calendar and sees
the already erroneous class as NoClassDefFoundError. The two initial GZIP
assertions pass before that ZIP constructor, explaining31 rather than35 checks.

`artifacts/minecraft-support-tzdb-reference-v1.json` reproduces this exact chain
on host with the original probe JARs, classpath, four-module limit,32MiB heap
and source logging/loader patches. Identical fixture homes vary only TZDB:
missing data gives255/41+55/31; source data gives255/41+63/35. All76 assertions
pass in the repaired host fixture. Host native/base implementation remains an
explicit limitation; this is not a PS4 repair result.

## Component and change

`native/tzdb-v1/build.py` mirrors the pinned OpenJDK17 BSD source build recipe,
including its interim tool package rewriting. Original compiler/data sources
come from commit4393b4c31a406bdf46aea1c092c1828846a5b962 and TZDB2026b. No host
timezone database is copied. Independent A/B builds match at102956 bytes:

`5906b44e25a8a730131d7ba1beb5d15af27043f6536f1a169ca8a5d8b8bed8f8`

The database has604 region IDs,345 unique encoded rules and251 aliases. Actual
Java17 legacy/modern timezone consumers pass3102 assertions per build, including
UTC and2026 Rome/NewYork transitions; missing-data controls fail as expected.
Original source notices and legal files are preserved. See
`artifacts/java-tzdb-build-v1.json` and `native/tzdb-v1/README.md`.

GPU1.33 adds `/app0/runtime/lib/tzdb.dat` plus an exact size/SHA256 preflight.
It retains all28 official JARs,76 assertions, Java probe objects, four-module
image,510-member VM,4347 JNI registry and native GPU/input/audio paths. No
timezone property override or success stub is added. Source patch checks allow
only this preflight and the new version/build-log identity. Runtime inventory
is now exactly47 files.

## Continuation

Completed canonical source builds must not be overwritten. Use a new revision
for changes. The construction sequence is:

```powershell
python native/tzdb-v1/build.py
python native/minecraft-support-tzdb-v1/build-reference.py
python native/tzdb-integration-v133/build-session.py
```

The1.33 delivery helpers live under `native/gpu/window-delivery-v133`; matching
ELF/STB/audio inspection helpers use suffixv133. Retain every old cleanup,
import, linker, source, fixture, schema and collector gate. After successful
component and final-ELF checks:

```powershell
python native/gpu/window-delivery-v133/package.py
python native/gpu/window-delivery-v133/stage.py --upload --host 192.168.1.18 --port 2121
```

Delivery exists only when `artifacts/gpu-window-delivery-1.33.json` records a
successful full-file FTP readback. Intended remote file:
`/data/pkg/PS4-Java-GPU-Probe-1.33.pkg`, titlePSJV00003. User installs and runs
manually once; no remote control or repeated physical input exercise.

Discover the new v133 run ID through project FTP and collect it with:

```powershell
python native/gpu/window-delivery-v133/record.py --host 192.168.1.18 --port 2121 --run RUN_ID --normal-exit-confirmed
```

Only use a human-confirmation switch consistent with what the user reported.
A full success needs original255/41, support63/35 with empty failure types,
all retained GPU/font/input/audio ownership checks and clean VM destruction.
Returning home alone remains insufficient. Keep the old rejected receipt and
raw files immutable even if a newer package passes.

Native Play remains locked. Game entry, worlds/save-reload, Fabric, native
launcher services, authenticated installation, networking and performance need
their own implementation/evidence. Java is interpreted; no JIT/performance or
shader-pack promise. Private fixture license uncertainty and historical source
divergence still prevent a cleared/reproducible whole-stack public binary claim.
