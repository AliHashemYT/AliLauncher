# GPU1.41 audio-format candidate

Selected session: native/audio-format-diagnostics-v141/build-session-v2.py.
Selected package.py, stage-audio-format-v8.py, stb_gates_audio_format_v7.py,
record.py and schema-reference.py are in this directory. Older copied stages
are historical scaffolds, not selected. Exact source/image gate:
native/audio-format-diagnostics-v141/delivery-gate-v2.py.

The first gate compared full bindings of an original/copied module archive;
v2 compares identical bytes/hash and verifies both locations separately.
Selected verifier link check: native/audio-format-link-checks-v141/test-verifier-link-v2.py.

This candidate keeps the1.40 fixture, adds the source AudioFormat/Encoding
classes and32 Java metadata assertions, and changes the VM image-size constant.
Explicit runtime inventory56 files. No physical input exercise or console
control. A successful PC build is not a PS4 result; no game/JIT/performance claim.
