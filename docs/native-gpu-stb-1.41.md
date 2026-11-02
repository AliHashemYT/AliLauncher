# GPU 1.41 build and manual-test handoff

The accepted console baseline is GPU 1.40 run 1692973: socket options41 plus
the previous199 selected Java assertions, management19 and complete GPU/font/
input/PCM/worker/VM cleanup. See native-socket-options-1.40-console.md.

GPU1.41 adds32 AudioFormat metadata assertions after socket options and before
VM destruction. Its source-built image adds AudioFormat/Encoding, preserves
9357 other resources and retains the same6 loader modules. The VM changes only
the exact image-size constant in1 of510 members. It remains Zero interpreter.
Source/image/PC details: java-audio-format-image-1.41.md.

Selected recipes:

- native/audio-format-subset-v1/build-v2.py and test-session.py
- native/audio-format-image-v1/build-v2.py and build-vm-v2.py
- native/audio-format-diagnostics-v141/build-session-v2.py
- native/audio-format-link-checks-v141/test-verifier-link-v2.py
- native/gpu/stb-runtime-v141/test-session-link-v3.py
- native/gpu/window-delivery-v141/package.py
- native/gpu/window-delivery-v141/stage-audio-format-v8.py
- native/gpu/window-delivery-v141/stb_gates_audio_format_v7.py
- native/audio-format-diagnostics-v141/delivery-gate-v2.py
- native/gpu/window-delivery-v141/record.py

Compiled checks72451/4417 mappings/8834 relocations pass. Seven audio/input/
lifecycle checks,32 verifier metadata APIs,1087 negative schema cases (including
50 format mutations),5 immutable-freeze cases and4 actual JNI wrapper cases
pass. The explicit runtime inventory is56 files. Completed-package metadata
preflight passes; it supplies recorded bindings and never seeds full staging.

Package: artifacts/gpu-java-package-1.41.json,
556662784 bytes, build70c52144-8389-4a14-95fa-6f8043fb8c15,
SHA256 ba5f304c998c94ec23767a8683b9724365c7fa94a0638033a99c059a8e5be4fa.
Only a successful artifacts/gpu-window-delivery-1.41.json with complete FTP
readback establishes delivery. The first full-stage attempt passed package
checks but stopped before freezing/FTP because this handoff file was missing;
its failed run remains unchanged. Adding this document changes no PKG bytes.

After verified delivery, manually install
/data/pkg/PS4-Java-GPU-Probe-1.41.pkg and launch PS4 Java GPU Probe once.
Let it finish automatically. No typing, clicking or mouse movement exercise.
Report return home, crash, or black over130seconds. Keep FTP192.168.1.18:2121
enabled; if it crashes, retain that screen before opening an older probe.
No remote console control. Use one FTP connection at a time.

On the actual result:

    python native/audio-format-evidence-v141/capture.py
    python native/gpu/window-delivery-v141/record.py --host 192.168.1.18 --port 2121 --run ACTUAL_RUN_ID --normal-exit-confirmed

Add the final flag only after user confirmation. Require every old gate plus
javaAudioFormat code0/result32 and ordered frame/cleanup evidence. Do not
construct synthetic full hardware success. Native Play remains locked.

Independent ZIP-provider and Main-entry PC observations are documented in
minecraft-main-host-entry-and-zipfs-v1.md. They are not in1.41 and establish no
console result. Full desktop, game/Ogg decoding, DNS/TLS/entropy, JIT/performance
and complete public source/license/release provenance remain outstanding.
