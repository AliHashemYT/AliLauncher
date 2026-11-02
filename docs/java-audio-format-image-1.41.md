# Source audio-format image and GPU 1.41 candidate

GPU 1.40 run 1692973 is the accepted console baseline. Its 41 socket-option
assertions and the preceding 199 selected Java assertions pass, with management
19, graphics/window/font/input/real PCM and clean worker/VM shutdown. See
artifacts/gpu-window-console-1.40-success.json. No game or JIT result follows.

The new image uses the unchanged source classes documented in
java-audio-format-subset-v2.md. Selected recipe:
native/audio-format-image-v1/build-v2.py, report
artifacts/java-audio-format-image-v2.json. Two independent links produce the
same 34,278,713-byte image, SHA-256:
60d89cb3356825676ee08153533471b6edaafe858822caa5b0761c8f91e8e01c.

The ImageReader audit checks every old resource: 9,357 are byte-preserved.
Only the java.desktop descriptor and two generated jlink metadata classes may
change; exactly AudioFormat and AudioFormat.Encoding are added. The same six
modules and bootstrap/platform loader map are retained. The new class bytes
match the source-compiled classes and new module archive. Old-image and
altered-class negative cases reject.

The initial image builder's old-image negative test opened the identical path
twice through ImageReader's cache and raised BufferUnderflowException instead
of the expected resource-set assertion. The failed recipe/run is preserved.
V2 independently copies and hashes the old image for that test, producing the
intended rejection. The successful source/resource audit is unchanged.

Selected VM recipe: native/audio-format-image-v1/build-vm-v2.py, report
artifacts/hotspot-audio-format-vm-v1.json. It preserves 509 of 510 VM archive
members and changes only the primitives source's exact image-size constant.
The modern and legacy verifiers, management, registry and native APIs remain
enabled. The archive strictly links against the current 1.40 session. This
continues interpreter-only Zero execution; it adds no JIT implementation.

The actual JNI wrapper and 32-check format fixture pass four host cases:
real source execution, wrong result count, throwing fixture and missing class.
Frames close, repeat invocation rejects, and exception messages are excluded.
Report: artifacts/audio-format-java-session-reference-v1.json. No new native
audio-device implementation or physical input exercise is introduced.

Selected session: native/audio-format-diagnostics-v141/build-session-v2.py.
It retains the full 1.40 workload and adds the format fixture after socket
options and before DestroyJavaVM, with a hash/size preflight on its JAR and
the new image. Compiled inspection passes 72,451 checks, 4,417 JNI mappings
and 8,834 pointer relocations. All seven audio/input/lifecycle checks and
32 verifier metadata API checks pass. Receiver schema rejects 1,087 malformed
cases, including 50 format-specific mutations. Five freeze tests pass.

Selected packaging/delivery tools:

- native/gpu/window-delivery-v141/package.py
- native/gpu/window-delivery-v141/stage-audio-format-v8.py
- native/gpu/window-delivery-v141/stb_gates_audio_format_v7.py
- native/audio-format-diagnostics-v141/delivery-gate-v2.py
- native/gpu/window-delivery-v141/record.py

The exact delta gate checks the new image/VM/session while running the
unchanged historical metadata gate on the actual 1.40 package. It does not
relabel an old console result or construct a synthetic hardware success.
Projected session metadata preflights are explicitly not package/extraction
proofs and do not seed caches into fresh full staging. The first projection
omitted the current class-load log path; its correction is separate. The
first delta gate compared full path-bearing original/copied module bindings;
v2 checks identical bytes/hash while independently verifying both locations.

Expected runtime inventory: 56 files. Only a completed delivery receipt with
full FTP readback establishes that the candidate reached the PS4. Console
AudioFormat success requires a new complete build/run-associated receipt
passing all old gates plus javaAudioFormat code0/result32. Native Play, Ogg/game
decoding, full desktop, DNS/TLS/entropy, JIT/performance and complete public
source/license/release provenance remain separate outstanding work.
