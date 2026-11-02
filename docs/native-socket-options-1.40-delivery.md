# GPU 1.40 verified delivery

GPU 1.39 run 2039454 remains the accepted console baseline. GPU 1.40 is a new
socket-option candidate awaiting one manual console run. No console control
was used to install or launch it.

The completed receipt artifacts/gpu-window-delivery-1.40.json reports
uploaded_native_java_gpu_probe_frozen_and_readback_verified and
transferVerified=true. The entire remote file was downloaded and hashed.

- Remote: /data/pkg/PS4-Java-GPU-Probe-1.40.pkg
- Build: 0dde7da7-7b57-4d36-be57-f0ab5b2934a5
- Package size: 546,766,848 bytes
- Package and full readback SHA-256:
  d0ea69c3d3c1edd6d29bec5f0570eb349c9c97aecefe80c12b7dafdf48279aa6
- Delivery directory:
  D:/PS4-Java-Builds/gpu-window-delivery-1.40/run-20261019T061419545832Z
- Preservation index SHA-256:
  961ac5003eee1f7a81d61b5bd174665ad2a706614cb8a11e5a51819aea8bc128

The final index contains 23,773 frozen files, including 22,636 reused files
independently rehashed from the verified 1.39 preservation set. Full staging
verified 22,410 package inputs, 20,798 session inputs, 477 payload entries
(476 byte matches plus SFO fields), executable/SELF/OELF/TLS/lifecycle and
the 1,037-check negative receipt schema. Explicit runtime inventory: 55 files.

Selected staging recipe: native/gpu/window-delivery-v140/stage-options-v6.py,
with stb_gates_options_v5.py. Selected progress derivation:
native/options-evidence-v140/record-delivery-v2.py, which produced
artifacts/launcher-progress-options-1.40-delivered.json. The initial derivation
scaffold is retained but not selected: v2 corrects native report filenames and
binds the selected Java fixture/wrapper v2 scope records.

The candidate adds two native socket-option entries, preserving 4,415 old
entries. PC evidence includes 255 actual-body/JNI assertions, 41 host socket
fixture checks, four actual JNI-wrapper cases, 72,449 compiled-link checks,
all seven audio/input/lifecycle checks and 32 legacy-verifier API checks.
See native-socket-options-1.40-source.md for the exact limited transport scope.

The user installs this package and launches PS4 Java GPU Probe once, then lets
it finish automatically. Existing keyboard/mouse devices may remain connected;
no typing, clicking or movement exercise is required. Report return home,
crash, or black over 130 seconds. Leave FTP enabled at 192.168.1.18:2121;
on failure, preserve records before launching an older app.

After the result, run native/options-evidence-v140/capture.py. Then use the
actual captured run ID with native/gpu/window-delivery-v140/record.py, adding
--normal-exit-confirmed only after the user's confirmation. Accept success
only if all previous gates and javaOptions code0/result41 pass, including
balanced frames, stage order and cleanup. Never construct a synthetic positive
console receipt. No PS4 socket-option result is established at delivery time.

Separate follow-up work in java-audio-format-subset-v2.md and the cached client
audit is not part of this package. Native Play remains locked. Game startup,
DNS/TLS/secure entropy, JIT/performance and full source/license/release
provenance remain outstanding; this is a private diagnostic delivery.
