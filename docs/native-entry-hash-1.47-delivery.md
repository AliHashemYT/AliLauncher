# GPU 1.47 verified delivery

GPU 1.47 is uploaded to `192.168.1.18:2121` at
`/data/pkg/PS4-Java-GPU-Probe-1.47.pkg`. Full-file FTP readback matches the
validated local package. Console execution is pending. Install and launch
manually once; no typing, clicking or mouse movement exercise is required.

- Application: PS4 Java GPU Probe / PSJV00003 / version 1.47.
- Build: `1f8ba5cb-60f4-43c4-80b5-6144d11e6148`.
- Package: 584712192 bytes, SHA256
  `0ec323cfbad293eeb82730923f1c0c2fe3f1420804bd299a8d310fe9cac4260a`.
- [Delivery receipt](../artifacts/gpu-window-delivery-1.47.json).
- [Pending-console progress](../artifacts/launcher-progress-entry-1.47-delivered.json).
- [Candidate scope](native-gpu-stb-1.47.md).
- [Preserved 1.46 deadline](native-minecraft-entry-1.46-timeout.md).

Selected package and `stage-v2.py` both completed successfully. Staging freshly
verified 22945 package inputs, 21347 session source inputs and 467 extracted
payload files (466 byte matches and one structured SFO match). There are 58
runtime files, 4424 JNI registry mappings, 8848 verified pointer relocations,
72491 compiled-link checks and 1203 receipt-schema checks. All seven retained
audio/input/dispatch/startup/thread-local-storage link checks pass.

The preservation index contains 26365 files, with 25277 prior copies reused
only after fresh hashing. Index SHA256:
`a921c313ebc39e2b4d028eebd9f20ced48120e61d2a201c73704c1a2afcaaac0`.
Delivery output:
`D:/PS4-Java-Builds/gpu-window-delivery-1.47/run-20261019T215208085133Z`.
The selected freezer is `freeze_146.py`; its five-case reference validates
the actual 1.46 ancestor identity. The original copied tools remain unselected.

The same 128 MiB Zero VM/image/registry and earlier Java/GPU/input/audio
components are retained. The entry fixture still verifies the complete
23028853-byte official client against its pinned SHA256. Its second hash
now executes natively during Java invocation, with eight ordered progress
checkpoints and callback unregistration afterward. The 120-second deadline
is unchanged. The real-client JNI host reference passes normal/interpreter
execution and nine negative cases; the actual hash helper passes 23 independent
file/hash/I/O cases. Ten receiver checks preserve the actual unjoined 1.46
record and reject its promotion to success. These are PC results.

The client remains separately verified outside the PKG at
`/data/ps4java/runtime-validation/minecraft-1.20.1-client.jar`. Only `--help`
is passed to its isolated Main, requiring the exact missing accessToken/version
response; no credentials or world arguments are supplied.

After the user reports the result, preserve logs with
`native/entry-hash-evidence-v147/capture.py`, then use the actual run ID with
`native/gpu/window-delivery-v147/record.py --host 192.168.1.18 --port 2121 --run RUN`.
Add `--normal-exit-confirmed` only after the user's normal-home report. A fully
passed receipt is required before `native/entry-hash-evidence-v147/record-success.py`
can derive success. A home return alone is not a Java or Minecraft pass.

The accepted baseline remains 1.44/run2146025. Native Play, successful game/
world/Fabric startup, JIT, shader packs, gameplay performance, DNS/TLS, secure
entropy and repeated stability remain unverified. Historical source provenance
and private dependency-license limits remain; this delivery does not establish
a clean reproducible public build or public binary readiness.
