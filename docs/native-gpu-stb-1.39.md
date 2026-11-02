# GPU1.39 build and manual-test handoff

GPU1.38 run1882680 is the accepted combined console baseline. GPU1.39 retains
it and adds a32-check IPv4 loopback SocketChannel fixture after selector40.
See docs/native-tcp-1.39-source.md for exact native source and PC scope.
PS4 TCP execution requires a new console receipt.

Selected tools:

- native/tcp-diagnostics-v139/build-session.py
- native/tcp-diagnostics-v139/delivery-gate.py
- native/gpu/window-delivery-v139/package.py
- native/gpu/window-delivery-v139/stage-tcp-v5.py
- native/gpu/window-delivery-v139/stb_gates_tcp_v4.py
- native/gpu/window-delivery-v139/record.py

The copied older stage/stb-gate files and XML README in the new folder retain
historical wording; they are not the selected TCP stage/gate. Nine new TCP
metadata fields preserve all existing selector/XML/NIO fields. The older
runtimeLayout.runtimeFileCount52 is a historical base-layout field; the
explicit1.39 payload inventory and extraction gate require54 runtime files.

## Validation

Run actual compiled checks before delivery:

    python native/gpu/stb-runtime-v139/test-session-link-v3.py
    python native/tcp-link-checks-v139/test-verifier-link.py
    python native/gpu/audio-v139/test-link.py
    python native/gpu/audio-v139/test-input-link.py
    python native/gpu/audio-v139/test-dispatch-link.py
    python native/gpu/audio-v139/test-startup-link.py
    python native/gpu/audio-v139/test-tls.py
    python native/gpu/audio-v139/test-scoped-link.py
    python native/gpu/audio-v139/test-shutdown.py
    python native/gpu/window-delivery-v139/schema-reference.py
    python native/gpu/window-delivery-v139/test-freeze.py
    python native/gpu/window-delivery-v139/package.py
    python native/gpu/window-delivery-v139/stage-tcp-v5.py --upload

These are dependency recipes, not permission to overwrite completed canonical
reports. Finished sources/reports/copies remain immutable; corrections need a
new revision. The stage checks the whole recorded source closure, actual
SELF/OELF/TLS/imports, extracted payloads, old source/fixtures, the exact TCP
delta and negative schema. It freezes inputs and performs full-file FTP
readback. New reuse selects verified1.38 and hashes every reused copy.
No preflight cache is supplied to delivery. No PS4 control is performed.

Actual compiled inspection passes72441 checks,4415 mappings and8830 pointer
relocations. Management/library/support/window/STB/audio/NIO/XML/selector/TCP
calls precede JVM destruction on the complete path. Error paths retain failures
and independent late observations. Receiver schema passes987 negative checks,
including50 new TCP cases. These are PC results, not console success.

## Manual run and collection

Only artifacts/gpu-window-delivery-1.39.json with transferVerified=true
establishes upload. Intended remote:/data/pkg/PS4-Java-GPU-Probe-1.39.pkg.
The user installs and launches once with existing keyboard/mouse connected,
then lets it finish. No typing/clicking/controller exercise. Report return
home/crash/black over130s and leave FTP at192.168.1.18:2121 enabled.

First preserve stable raw bytes:

    python native/tcp-evidence-v139/capture.py

Then use the actual run ID and only a user-confirmed clean exit:

    python native/gpu/window-delivery-v139/record.py --host 192.168.1.18 --port 2121 --run ACTUAL_RUN_ID --normal-exit-confirmed

One FTP connection at a time. Preserve failures and per-build/per-run VM logs
before opening older probes. TCP code0/result32, balanced frames, exact order
and every old GPU/input/audio/XML/selector gate are mandatory.

Native Play stays locked. DNS/TLS/entropy/Minecraft/JIT/performance and complete
source/license/release provenance remain outstanding. No publication is done.
