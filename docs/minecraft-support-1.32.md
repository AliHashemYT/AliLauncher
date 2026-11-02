# Minecraft support-library handoff: GPU1.32

Target remains native base PS4 firmware11.00, Minecraft Java1.20.1 and Fabric.
This is a dependency probe, not a game launcher or a playable Minecraft build.
GPU1.31 run1753927 is the accepted combined console baseline. Its original
collector rejection remains preserved; the corrected bound-only replay passes
the same unchanged raw evidence and rejects seven mutations.

## New scope

GPU1.32 retains the original15 official dependency JARs and41 assertions and
adds13 official JARs and35 assertions. All28 libraries use official artifact
size/SHA1 and recorded SHA256 bindings; no Minecraft game JAR is included.

| Group | Assertions | Actual bounded operations |
| --- | ---: | --- |
| DataFixerUpper | 5 | JsonOps immutable update, bounded integer codec rejection, list codec |
| ICU | 5 | NFC/NFD, Arabic digit, US integer format, UTF8 round trip |
| Authlib | 7 | Fixed dummy profile UUID/name/properties, completeness and equality |
| Commons Compress | 6 | In-memory GZIP/ZIP round trips, invalid GZIP rejection |
| Netty | 7 | Embedded UTF8 decoder/encoder, reference release and channel cleanup |
| Utilities | 5 | jopt options, Commons Lang, URIBuilder and ContentType |

No Microsoft login, account ownership, HTTP request, DNS/socket, filesystem
archive extraction or game execution is covered. In particular, Authlib value
objects do not prove authentication and an EmbeddedChannel does not prove
Netty network transport. Hardware success must be determined from raw records,
not merely from the app returning home.

## Sources and successful PC evidence

`native/minecraft-support-v1/MinecraftSupportProbe.java` contains the actual
Java assertions. `CombinedReference.java` executes old and new probes together.
`session.cpp` is the host-tested JNI body compiled unchanged for Orbis.

* `artifacts/minecraft-support-reference-v1.json`: actual combined41+35 host
  assertions, plus missing-ICU and missing-codec failures. Host uses the four
  source-built module/loader/logging limits, with host OS/native implementation.
* `artifacts/minecraft-support-session-reference-v1.json`: ten real host JNI
  cases, including wrong mask/count, malformed results, sanitized exception
  type, missing class and local-frame cleanup/repeat rejection.
* `artifacts/minecraft-support-orbis-object-v1.json`: actual C++17 target object
  compiled using the established Orbis recipe. This does not execute target code.
* `artifacts/gpu-java-window-build-1.32.json`: strict native link with the
  unchanged510-member VM,4347 JNI bindings, module image and actual GPU backend.
* `artifacts/gpu-stb-session-link-reference-1.32-v2.json`: actual final-ELF
  table/relocation checks and control-flow inspection. Session order is
  management, original libraries, support, Java window, STB, audio, VM destruction.
* `artifacts/gpu-window-schema-reference-1.32.json`:837 negative/bound checks.
  No full synthetic successful console receipt is manufactured.

Builders refuse to overwrite canonical completed artifacts. Successful sources,
reports and preserved copies are immutable; create a new revision for fixes.

## Build, package and retrieve

Run from `H:\JAVA PS4` with Python and the existing pinned public toolchain:

```powershell
python native/minecraft-support-v1/build-reference.py
python native/minecraft-support-v1/test-session.py
python native/minecraft-support-v1/build-object.py
python native/minecraft-support-v1/build-session.py
python native/minecraft-support-v1/build-notices.py
```

These commands describe the completed construction sequence; do not rerun them
over existing successful canonical outputs. The versioned packaging/check
helpers are under `native/gpu/window-delivery-v132`, `audio-v132`,
`stb-runtime-v132` and `elf-fast-v132`. Final-ELF legacy routing is checked by
`native/minecraft-support-v1/test-verifier-link.py`.

After all component/link/schema checks:

```powershell
python native/gpu/window-delivery-v132/package.py
python native/gpu/window-delivery-v132/stage.py --upload --host 192.168.1.18 --port 2121
```

An upload is delivered only when `artifacts/gpu-window-delivery-1.32.json`
records `transferVerified:true` and full-file readback. The intended remote
file is `/data/pkg/PS4-Java-GPU-Probe-1.32.pkg`, app PSJV00003. The user manually
installs and runs it once; no remote control or repeated physical input exercise.
The automatic worker has a120-second bound.

After discovering the new v132 run ID through the project FTP log directory:

```powershell
python native/gpu/window-delivery-v132/record.py --host 192.168.1.18 --port 2121 --run RUN_ID --normal-exit-confirmed
```

Use `--crash-confirmed` instead only when the user reported a crash. The collector
is read-only; raw records, package/build/run identities and full success gates
are retained. A `minecraftSupport` result needs mask63,35 checks, six empty
failure types and proper JNI frame/call order in addition to all prior gates.
The STB leaf now uses its independently tested corrected65536-line bound,
matching outer framing; the2MiB byte cap is unchanged.

## Limits and next work

Java remains Zero; no JIT or performance promise. Heap remains32MiB for this
diagnostic; Netty Unsafe/direct preference are explicitly disabled. This is
not a proposed Minecraft heap/performance configuration. Native Play stays locked.
Remaining native dependencies and networking, actual game entry, authenticated
installation, native launcher services, worlds/save-reload, Fabric, controller
mods and performance need separate evidence.

`minecraft-support-notices-v1.json` preserves embedded notices and publisher
POM metadata; Authlib4.0.43 and DataFixerUpper6.0.8 have unresolved declarations
in the observed artifacts. Original Mojang logging1.1.1 uncertainty also remains.
Private fixture packaging does not establish public binary redistribution
clearance. Public release should fetch authorized official dependencies rather
than commit these JARs. Historical source divergence still prevents claiming a
clean reproducible whole-stack rebuild.
