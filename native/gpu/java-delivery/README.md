# Java GPU1.10 delivery

This separate `PS4 Java GPU Probe` package retains the genuine native Orbis
Zink/EGL backend that passed GPU1.09, and adds the embedded OpenJDK17 Zero VM
and the previously verified LWJGL3.3.1 Java GL session. It runs offscreen and
requests return home automatically. It does not launch Minecraft or present
frames through VideoOut.

The seven runtime files are copied byte-for-byte from the verified1.34 fixture
layout and checked against the runner's compiled sizes and SHA256 values. The
Java GL helper includes its joined worker and TLS cleanup. Native and Java
worker stacks are8MiB. A120-second native deadline bounds waiting for completion.
JVM signal initialization owns fatal handling; the separate reserved fault file
is intentionally empty. A JVM fatal log, if produced, is at
`/data/ps4java/gpu-probe/hs_err_gpu1.10.log`; this shared path by itself does not
attest which run produced it.

`package.py` retains the public SDK package cryptographic/extraction algorithms,
checks actual SELF/OELF/TLS lifecycle layout, all178 converted imports and seven
firmware providers,4,050 real JNI entries and602 real native GPU implementations.
Pinned public JVM/LWJGL/libffi/zlib source bundles, private source overlays,
licenses and the native Mesa source bundle accompany the binary. Historical
builder provenance qualifications remain explicit; a reproducible clean source
rebuild is not established by this delivery.

`stage.py` verifies package inputs and all extracted payloads, freezes them in a
new local directory and permits a single upload of the checked package to
`/data/pkg/PS4-Java-GPU-Probe-1.10.pkg`. Successful listings and absence checks
precede upload; the entire uploaded package is retrieved and hashed. It does
not install, launch, delete or remotely control the console.

`record.py` reads only the exact new `v110-N-*` records after upload. Success
requires both native GPU scenes, correct changing pixel samples, canaries,
cleanup and real GNM submissions within those scenes, plus actual Java GL511
execution, its own GPU submissions, local-frame cleanup, VM destruction and
shell-exit request. A reported return home is recorded separately. Raw rejected
or incomplete evidence is retained. Neither a normal exit nor a static build
can substitute for these runtime results.

The receiver has182 negative checks; the actual JNI adapter has102 PC ownership,
failure and bounded-lookup checks using typed fake EGL/JNI responses. Those PC
responses do not prove console rendering. Native Play remains locked until the
actual game/runtime gates pass. Full GL conformance, game performance and shader
pack support remain unverified.

```powershell
python native/gpu/java-delivery/stage.py --validate-only
python native/gpu/java-delivery/stage.py --upload --host 192.168.1.18 --port 2121
python native/gpu/java-delivery/record.py --host 192.168.1.18 --run N --normal-exit-confirmed
```

Install and launch this package manually once. It performs no keyboard or mouse
exercise. Report return home, a crash, or black longer than130 seconds, and keep
FTP enabled for the exact run's evidence.
