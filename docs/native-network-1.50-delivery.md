# GPU 1.50 delivered; console result pending

GPU 1.50 is uploaded to `/data/pkg/PS4-Java-GPU-Probe-1.50.pkg` on
`192.168.1.18:2121`. The complete 591,069,184-byte readback matches the built
package SHA-256:

`7b3d5aeb89218a71c0323345dd0d0e9bb0512d3d538886a06ae0550fa1a5fb0f`

Build ID: `4e67a318-7bd2-46ba-9ab3-d1507dbea069`; title ID: `PSJV00003`.
The [delivery receipt](../artifacts/gpu-window-delivery-1.50.json) and
[derived progress record](../artifacts/launcher-progress-entry-1.50-delivered.json)
establish verified delivery. The console repair has not been tested yet.

Both [1.49 crash traces](native-network-1.49-crash.md) stop inside Net
initialization before it returns. The formal receiver rejected run 2093266;
`artifacts/gpu-window-console-1.49-partial.json` retains that result. Its
native random scalar marker succeeded, but there was no complete session or
Java NativePRNG result. GPU 1.47 / run 2134494 remains the accepted baseline.

[1.50](native-gpu-stb-1.50.md) adds the missing explicit public network-module
load before checked initialization, pool creation and DNS. All nonzero module
codes skip Net/DNS while retaining the independent random-source observation.
This repairs a concrete source gap; the faulting instruction and hardware
outcome remain unconfirmed. No resolver, VM, image or Java payload changed.

Twenty-one host/JNI cases, 273 component parser cases, 1203 session-schema
cases, five preservation cases and the compiled JNI/audio/input/startup/
thread-local-storage checks passed. Final inspection records no new undefined
imports and retains the actual module-load call plus Net init/pool calls.
The numeric final audit is correct; its copied scope sentence about adding
three imports describes 1.49, not this revision. That completed report is
preserved without alteration. The module-load API was already imported.

Delivery validation checked 23,170 package inputs, 21,553 session inputs and
468 payload files. The final index preserves 26,644 files, including 25,538
independently rehashed ancestor copies; index SHA-256:
`8c44b1f70b4a79792ffe1778d94bb72e2ec2665cc1e8979a24287eebf71d3653`.
The seven-module image, 128 MiB Zero VM, 4424 JNI bindings and all 59 compiled
Java payloads are unchanged. No NetTerm or module unload is added; the void
pool-destroy call yields a return observation, not a cleanup status.

Next: manually install and launch **PS4 Java GPU Probe** once and let the
automatic test finish. Report returned home, crashed, or black beyond 130
seconds. No typing or mouse exercise is needed. Keep FTP enabled; if it
crashes, leave the error screen there without launching an older probe.
Use the exact-build/run receiver before accepting any result; returning home
alone does not prove that the workload passed.

The independent EC image and unapproved trust-store candidate remain outside
this package. Historical source-builder divergence and license qualifications
remain. No reproducible whole-source rebuild, public binary redistribution,
secure entropy, TLS, account authentication, game/world, Fabric, JIT,
performance or shader-pack success is claimed.
