# GPU 1.49 network setup candidate delivered

GPU 1.49 is uploaded to `/data/pkg/PS4-Java-GPU-Probe-1.49.pkg` on
`192.168.1.18:2121`. The complete 589,037,568-byte readback matches the built
and preserved package:

`60eab65748544ed7164e3454ae3ef2d9a87a64b8f53345812dffad6a2488c4e6`

Build ID: `d923219b-f74f-4e38-987b-bc1a5de4325b`; title ID: `PSJV00003`.
The [delivery receipt](../artifacts/gpu-window-delivery-1.49.json) and
[derived progress record](../artifacts/launcher-progress-entry-1.49-delivered.json)
confirm delivery only. No 1.49 console result is accepted yet.

The [1.48 crash](native-network-1.48-crash.md) stops inside the Java DNS call
with no completed summary. Static inspection found that this resolver uses
SceNet without an application call to initialize it. This candidate adds
checked `sceNetInit` and a 256 KiB pool before DNS. Setup failure skips DNS and
retains its native code; the independent Java random-source observation still
runs. The owned pool is released after DNS returns. The pinned SDK declares
the destroy call void, so logs record its return without inventing a cleanup
status. No global NetTerm is called. Durable native random/init/pool/release
markers retain more evidence if a further fault occurs. The crash's failing
instruction and root cause remain unconfirmed; this is a repair candidate.

The VM, seven-module image, 4424-entry JNI registry and all 59 existing compiled
Java runtime payloads are preserved from 1.48. The accepted complete console
baseline remains [1.47/2134494](native-minecraft-entry-1.47-console.md). The
unchanged eight DNS and twelve NativePRNG assertions still require actual
console evidence. Successful random output would establish an operational
source, not certify entropy strength for authentication.

Nineteen host/JNI cases, 248 component-receiver failure cases, 1203 retained
session-schema checks and the compiled registry/dispatch/input/audio/startup/
thread-local-storage checks passed. Final ELF inspection adds exactly the
three public network setup/pool imports and retains their call sites. Delivery
validation checked 468 payload files, 23,092 package inputs and 21,480 session
source inputs. The final preservation index has 26,547 files, including 25,437
independently rehashed ancestor copies; its SHA-256 is
`6c4b603934e6e1a61da0b54ef5fc4ba45c7f887e5f287c0486852b1a88d60eb8`.

Next: manually install and launch **PS4 Java GPU Probe** once and let the
automatic test finish. Report returned home, crashed or black beyond 130
seconds. No typing, clicking or mouse exercise is needed. Keep FTP enabled;
if it crashes, leave the error screen without opening an older probe. The
exact-build receiver must verify the complete prior workload, native setup,
ordered DNS/random results, joined worker, VM destruction and clean exit
before accepting a full pass.

Separate PC preparation produced an [eight-module EC image](native-ec-image-v1.md)
with exact resource/mapping audits and a [source certificate candidate](native-trust-source-v1.md).
Both are outside 1.49. The latter records six expired entries and is explicitly
unapproved for authentication pending trust-policy/source review. Neither has
console TLS, entropy-security or authentication evidence.

The historical source-builder divergence and dependency-license qualifications
remain explicit. This delivery does not establish a reproducible clean source
rebuild or public binary redistribution readiness. Native Play, authenticated
Minecraft startup, worlds, Fabric, JIT, game performance and shader packs remain
unverified.
