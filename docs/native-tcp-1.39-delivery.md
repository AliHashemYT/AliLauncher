# GPU 1.39 verified delivery

GPU 1.39 is uploaded and the complete readback matches the checked PKG.
Its PS4 TCP result is pending. GPU 1.38 run1882680 remains the accepted
combined console baseline: selector40 plus prior127 library/NIO/XML checks,
management19, GPU/input/PCM/VM cleanup and user-confirmed normal return.

## Exact candidate

- Remote: /data/pkg/PS4-Java-GPU-Probe-1.39.pkg
- Size: 543490048 bytes
- SHA256: e1d7ca795cb132f8a7c423253289fc719d00f89f920bb1cc997f773ce65b6e99
- Build UUID: 83a7f87a-df3f-48c4-a026-740e6cbad76c
- Receipt: artifacts/gpu-window-delivery-1.39.json
- Progress: artifacts/launcher-progress-tcp-1.39-delivered.json
- Package build: artifacts/gpu-java-package-1.39.json
- Output: D:/PS4-Java-Builds/gpu-window-delivery-1.39/run-20261019T051309890897Z
- Index SHA256: 8e94b77462e90c9acc5b1c7d01e0cbdee1c7a03e13821644de80ab719ec85338

The full stage verifies22,320 package inputs,20,717 current-session source
inputs,476 payload entries (475 exact byte matches and one SFO-field match),
54 explicit runtime payloads, SELF/OELF/TLS/imports/lifecycle and all source
preservation gates. The negative-only receiver schema passes987 checks.
It freezes23,678 inputs and reuses22,495 older copies only after rehashing each
one against the verified1.38 ancestor. Full-file FTP readback is543490048 bytes
with the same SHA256. No helper remains active.

Both metadata preflights pass separately. They compare recorded bindings and
are explicitly not full closure verification. Their cache is not supplied to
the fresh full stage/upload. Completed sources, reports, copies and receipts
remain immutable.

## What changes

The exact1.38 VM, image, old Java fixtures and GPU/input/audio/selector code are
preserved. Seventeen actual pinned transport/dispatcher JNI entries extend the
registry to4415 entries. Two exact queue/pipe objects are reused; the old
selector archive is replaced by one expanded37-entry archive, avoiding duplicate
Net definitions. A new32-check Java IPv4 loopback fixture runs after selector40,
before JVM destruction.

PC evidence includes280 actual-body/JNI assertions,32 host loopback checks,
four JNI-wrapper cases,72441 actual compiled-link assertions,4415 mappings/
8830 relocations,32 real legacy-verifier metadata APIs and the seven retained
audio/input/lifecycle checks. These do not establish target TCP execution.
See docs/native-tcp-1.39-source.md for exact source, ABI, patches and limits.

## One manual run

The user installs the remote PKG and launches PS4 Java GPU Probe once, with
existing keyboard/mouse connected. Let it finish automatically; no typing,
clicking or controller exercise. Report return home/crash/black over130s.
Leave FTP enabled at192.168.1.18:2121. No remote console control.

On the reply, preserve stable complete bytes first:

    python native/tcp-evidence-v139/capture.py

Then validate the actual native run ID. Only add the clean-exit flag after a
new user confirmation for this build:

    python native/gpu/window-delivery-v139/record.py --host 192.168.1.18 --port 2121 --run ACTUAL_RUN_ID --normal-exit-confirmed

Use one FTP connection at a time. If it crashes, preserve its records and
per-build/per-run VM log before launching older probes. Every old success gate
plus javaTcp code0/result32, balanced frames and exact selector/TCP/destroy
order must pass. Do not manufacture a full positive hardware receipt.

Native Play remains locked. DNS/TLS/secure entropy, actual Minecraft entry/
world/save/reload/Fabric, JIT, game performance, full OpenGL conformance and
complete source/license/release provenance remain unverified or incomplete.
No GitHub publication is done. For existing shared services versus native
integration work, read docs/launcher-integration-map-1.39.md.
