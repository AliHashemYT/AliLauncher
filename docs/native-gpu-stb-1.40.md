# GPU 1.40 build and manual-test handoff

GPU1.39 run2039454 is the accepted combined console baseline. The new candidate
adds41 unconnected IPv4 socket-option/validation/cleanup assertions after the
unchanged TCP32, selector40 and previous127 library/NIO/XML checks.
See docs/native-socket-options-1.40-source.md for exact source, ABI and PC scope.
No PS4 option result is established until a new complete console receipt passes.

Selected sources/tools:

- native/options-diagnostics-v140/build-session.py and delivery-gate.py
- native/gpu/window-delivery-v140/package.py
- native/gpu/window-delivery-v140/stage-options-v6.py
- native/gpu/window-delivery-v140/stb_gates_options_v5.py
- native/gpu/window-delivery-v140/record.py

The initial scaffold is created by prepare-tools.py; reviewed final files and
subsequent gate/README changes are the actual recipe. Older copied stage/gate
files remain historical scaffolds. The source overlay records the final inputs.
The explicit runtime inventory is55; the inherited base-layout field remains52.

The actual compiled inspection passes72449 checks with4417 JNI mappings and
8834 pointer relocations. The complete call path retains management, libraries,
support, window, STB, audio, NIO, XML, selector and TCP, then adds options before
JVM destruction. Existing error paths and independent late observations remain.
All seven audio/input/startup/TLS/lifecycle checks and32 legacy-verifier APIs pass.
Receiver schema passes1037 negative-only checks, including50 option mutations.

Build order after completed component recipes:

    python native/options-diagnostics-v140/build-session.py
    python native/gpu/stb-runtime-v140/test-session-link-v3.py
    python native/options-link-checks-v140/test-verifier-link.py
    python native/gpu/audio-v140/test-link.py
    python native/gpu/audio-v140/test-input-link.py
    python native/gpu/audio-v140/test-dispatch-link.py
    python native/gpu/audio-v140/test-startup-link.py
    python native/gpu/audio-v140/test-tls.py
    python native/gpu/audio-v140/test-scoped-link.py
    python native/gpu/audio-v140/test-shutdown.py
    python native/gpu/window-delivery-v140/schema-reference.py
    python native/gpu/window-delivery-v140/test-freeze.py
    python native/gpu/window-delivery-v140/package.py
    python native/gpu/window-delivery-v140/stage-options-v6.py --upload

Do not overwrite completed canonical reports; later fixes need a separate
revision. Metadata preflights do not hash the entire closure and provide no
cache to the separate fresh full stage/upload. Full staging checks all inputs,
actual SELF/OELF/TLS/imports/lifecycle, payload extraction, exact source/table/
archive delta, preserved old gates and negative schema. The freezer reuses only
independently rehashed copies from verified1.39. Upload requires full readback.

Only a completed artifacts/gpu-window-delivery-1.40.json with transferVerified
true establishes delivery. Intended remote:/data/pkg/PS4-Java-GPU-Probe-1.40.pkg.
The user manually installs and launches once with existing devices connected,
then lets it finish automatically. No physical input exercise or remote control.
Leave FTP192.168.1.18:2121 enabled, one connection at a time.

On the actual result:

    python native/options-evidence-v140/capture.py

Then validate the actual run ID, adding normal exit only after user confirmation:

    python native/gpu/window-delivery-v140/record.py --host 192.168.1.18 --port 2121 --run ACTUAL_RUN_ID --normal-exit-confirmed

If it crashes, preserve raw records and the per-build/per-run VM log before
opening older apps. Require every old gate plus javaOptions code0/result41,
balanced frames and TCP-end/options/destroy order. Never fabricate full hardware
success. Native Play, DNS/TLS/entropy, actual game/Fabric/JIT/performance and
complete source/license/release provenance remain separate outstanding gates.
