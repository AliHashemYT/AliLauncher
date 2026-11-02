# GPU 1.48 network prerequisite delivery

GPU 1.48 is uploaded to `/data/pkg/PS4-Java-GPU-Probe-1.48.pkg` on
`192.168.1.18:2121`. Its complete 586,874,880-byte FTP readback matches the
built and frozen package:

`d01ed728507a9ff249b53e65a1e38985d41fd881147a3d18ee6635d4d0a1b8e7`

The build ID is `70c05614-60cf-42b3-bdbf-2a0ab9b6ebdd`; title ID remains
`PSJV00003`. The [delivery receipt](../artifacts/gpu-window-delivery-1.48.json)
and [progress record](../artifacts/launcher-progress-entry-1.48-delivered.json)
describe validated delivery, not console execution. No 1.48 console result is
accepted yet.

The accepted baseline remains [1.47, run 2134494](native-minecraft-entry-1.47-console.md).
It passes the real official client's required-argument rejection, all eight
entry checks and the previous 304 selected Java assertions, plus 19 management
checks and graphics/font/input/PCM/cleanup. It does not reach an authenticated
Minecraft menu or world. Its 128 MiB Zero VM and bounded mapping audit also
pass on the console.

The new fixture keeps that VM, image, 4424-entry native registry, input, GPU and
audio code. It adds one source-target Java JAR and one native object. The Java
checks resolve `piston-meta.mojang.com` and explicitly request SUN
`NativePRNGNonBlocking`. A separate native observation opens `/dev/urandom`
nonblocking, reads at most 64 bytes within a bounded attempt budget, checks
guards and closes it. Only statuses, counts and sanitized exception class
names are recorded. No random samples, addresses or credentials are logged.
Failure does not select a default or weaker random source. Eight DNS and
twelve Java random-source assertions are pending; output smoke checks do not
certify cryptographic entropy strength or TLS.

PC validation passed the 14 native/JNI reference cases, five actual entropy-
method logic/wiping cases with a host-only deterministic SPI, 181 component
receipt rejection cases, 1203 retained session-schema checks, compiled native
link/registry checks and the existing input/audio/TLS-ABI checks. Here TLS-ABI
means thread-local storage, not HTTPS. Supplied component cases are not full
hardware success records. Structural validation checks 468 payload files,
23,011 package inputs and 21,407 session source inputs. The final preservation
index contains 26,447 files, with 25,357 existing copies independently rehashed
and reused. Its SHA-256 is
`8554011f9771d616755b2740891817235133ff031f71e7a72d9a634b5b3beb3c`.

The next action is one manual installation and launch of **PS4 Java GPU Probe**.
Let the automatic test finish and report return home, crash or black beyond
130 seconds. No typing, clicking or mouse movement exercise is required. Keep
FTP enabled so the matching build/run logs can be retrieved. If it crashes,
leave the error screen without opening an older probe. The receiver requires
the complete prior workload, all new groups, ordered trace, joined worker,
VM destruction and clean application exit before accepting the combined run.

The independent [security layout review](native-security-layout-1.48-review.md)
and [source EC provider preparation](native-ec-source-v1.md) were completed
after this package was built. The EC module passes source-patched Windows
host checks, but is outside 1.48's package/image/freeze and has no PS4 result.
HTTPS still needs the chosen crypto provider, reviewed entropy/trust roots,
certificate/hostname/time validation and actual network/error checks.

The recorded historical source-builder divergence remains unresolved; this
delivery does not establish a reproducible clean source rebuild. Dependency
license qualifications and private-fixture/public-redistribution restrictions
remain unchanged. Native Play, authentication, world loading, Fabric, JIT,
game performance and shader-pack compatibility remain unverified.
