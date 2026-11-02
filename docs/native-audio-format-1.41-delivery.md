# GPU 1.41 delivery

GPU 1.41 is uploaded and its entire remote package was read back and verified.
This records delivery only; its PS4 audio-format result is still pending.
The accepted console baseline remains GPU 1.40, run 1692973.

- Remote package: `/data/pkg/PS4-Java-GPU-Probe-1.41.pkg`.
- Application: **PS4 Java GPU Probe**, title ID **PSJV00003**.
- Build: `70c52144-8389-4a14-95fa-6f8043fb8c15`.
- Size: **556,662,784 bytes**.
- SHA-256: `ba5f304c998c94ec23767a8683b9724365c7fa94a0638033a99c059a8e5be4fa`.
- [Actual delivery receipt](../artifacts/gpu-window-delivery-1.41.json).
- [Derived pending capability report](../artifacts/launcher-progress-audio-format-1.41-delivered.json).

The new fixture checks 32 behaviors of the unchanged pinned OpenJDK
`AudioFormat` and `AudioFormat.Encoding` source classes, referenced by the
Minecraft client's sound code. It preserves the previous GPU, font, audio,
input, Java library, file, XML, selector, TCP and socket-option workloads.
This adds audio metadata types; it does not add a game audio decoder or a new
native audio backend. The separate ZIP filesystem preparation is not in 1.41.

The completed `stage-audio-format-v8.py` validation verifies 22,524 package
inputs, 20,901 session inputs, 478 package entries and 1,087 receipt-schema
checks. The actual compiled session reference checks 4,417 JNI mappings and
8,834 pointer relocations. The image preserves 9,357 resources and the VM
preserves 509 of 510 members, changing the exact image-size gate in one member.
The JVM remains HotSpot Zero with no JIT. These are PC/build checks.

The first upload timed out after full validation and preservation. Its receipt
and index remain unchanged in
`D:/PS4-Java-Builds/gpu-window-delivery-1.41/run-20261019T082219929433Z`.
The user reenabled FTP. The recovery helper checked all 143,132,084 bytes of
the existing partial remote file against the frozen package prefix, renamed
that exact partial file to a unique `.partial-20261019T085134854011Z` name,
then uploaded the complete frozen package to the absent final path. No remote
file was deleted. Full-file readback now has the exact size and hash above.

Recovery outputs are in
`D:/PS4-Java-Builds/gpu-window-delivery-1.41-recovery/run-20261019T085134854011Z`.
The new index binds 24,402 files and has SHA-256
`3c4b91fa6f0b03093f312872718b6d4d3a0c497a16e2965770db0ce896e6fcef`.
It retains the old frozen files and appends recovery evidence. Recovery reuses
the completed source/schema validation; it does not claim a second full source
rehash. The console collector will recheck every frozen file before accepting
the next hardware result. Eight local protocol cases exercise the production
recovery function, including wrong prefix, wrong full hash, oversized file and
quarantine collision rejection. An initial temporary reference run stopped
because C: was full; the D:-scoped run completed successfully.

Next, the user manually installs and launches this package once and lets it
finish automatically. No physical input exercise or remote console control
is needed. Keep FTP available for `native/audio-format-evidence-v141/capture.py`.
Then use `native/gpu/window-delivery-v141/record.py` with the actual run ID;
only supply `--normal-exit-confirmed` after the user confirms return home.
Acceptance requires all previous gates and `javaAudioFormat` code 0/result 32.
Do not infer success merely from a normal exit or relabel a previous run.

Minecraft startup, Fabric gameplay, JIT and gameplay performance remain
unverified. Native Play remains locked. Historical source provenance and the
private fixture's redistribution limitations are retained in the receipt.
