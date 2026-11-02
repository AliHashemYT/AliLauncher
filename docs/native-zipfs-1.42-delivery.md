# GPU1.42 verified delivery

GPU1.42 is uploaded and its entire remote file has been read back and hashed.
Console ZIP-provider execution is pending. The accepted console baseline is
GPU1.41/run2087140, with272 selected Java assertions plus19 management checks
and the GPU/input/PCM/VM lifecycle workloads.

- Remote package: /data/pkg/PS4-Java-GPU-Probe-1.42.pkg
- Application: PS4 Java GPU Probe, title ID PSJV00003
- Build:9d2232fa-7906-4c55-9c62-089dff682163
- Size:564985856 bytes
- SHA256:498f3728340330bc980783d7bf5d5695f6148f6695a21da1efe2a04d1ab7ab99
- Delivery: artifacts/gpu-window-delivery-1.42.json
- Pending capabilities: artifacts/launcher-progress-zipfs-1.42-delivered.json

The actual package and extraction checks passed. Fresh full staging verifies
22669 package inputs,21067 session inputs,466 payload entries and57 runtime
files, plus1137 receipt-schema checks. The compiled session checks72453
conditions,4417 actual JNI mappings and8834 pointer relocations. The final
preservation index has25056 files, including23855 independently rehashed reused
copies. Its SHA256 is
bf7d1a9014325e01d0d59bc5c394e5fa021794bb25ffce3785ffdd1ff66c9692.

The complete run is
D:/PS4-Java-Builds/gpu-window-delivery-1.42/run-20261019T102600599894Z.
Stage/upload exec67675 completed0. The selected delivery derivation is
native/zipfs-evidence-v142/record-delivery-v2.py. The initial derivation rejected
the readback binding because it also contains a remote-path field. V2 compares
the actual path/length/SHA256 binding fields and retains the remote path in the
original receipt. No source, package, frozen file or completed stage record
was changed; every actual binding matched.

The source/VM/session changes and exact selected commands are documented in
native-gpu-stb-1.42.md. The source JAR-filesystem provider and32 assertions
follow the old1.41 workloads. Its source image is seven modules, with jdk.zipfs
in the platform loader and all six old bootstrap modules preserved. The VM
remains HotSpot Zero. No Minecraft client JAR or game assets are packaged.

The user manually installs and launches once, lets the automatic test finish,
and reports return home, crash, or black over130 seconds. No typing, clicking
or controller exercise is needed. Keep FTP enabled at192.168.1.18:2121 for
native/zipfs-evidence-v142/capture.py. The formal collector is
native/gpu/window-delivery-v142/record.py; require all previous gates plus
javaZipfs code0/result32 and the user's normal-exit confirmation. A normal
home return alone does not establish success. Record accepted capabilities
with native/zipfs-evidence-v142/record-success.py only after that full receipt.

Native Play, Minecraft startup/world/Fabric, JIT, performance, complete ZIP/GL
conformance, repeated stability and cryptographic entropy remain unverified.
Historical source-provenance and private-fixture redistribution limitations
remain explicit. No remote console control or publication was performed.
