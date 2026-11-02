# GPU1.43 package validation

The native filesystem candidate is built; console testing is pending.
This document records local package validation, not completed FTP delivery.

- Build: `4daf0f36-1e44-46ad-b4bd-cd6d55104272`.
- Application: PS4 Java GPU Probe / PSJV00003 / version1.43.
- Package:568197120 bytes, SHA256
  `b141f94ab2e91342c69d7dbc5e9a413b2ebe106a2aa80d10c184d9a4c25a5eca`.
- Canonical report:
  [gpu-java-package-1.43.json](../artifacts/gpu-java-package-1.43.json).
- Run directory:
  `D:/PS4-Java-Builds/gpu-java-package-1.43/run-20261019T164718837285Z`.

The builder passed actual ELF/OELF/SELF and TLS checks, public-SDK import
provider/NID checks, PKG digest/signature validation and byte comparison of
extracted package content. The report binds22726 inputs and57 runtime payloads.
All previous Java fixtures, including the32-check ZIP test, are preserved.
The [candidate scope](native-gpu-stb-1.43.md) and
[425-check native repair reference](native-filesystem-mutation-v2.md) explain
the six native additions and the unchanged VM/image/graphics components.

Fresh full source/payload verification, negative schema validation, immutable
preservation and FTP full-file readback are separate delivery steps. Their
authoritative completion will be `artifacts/gpu-window-delivery-1.43.json`
with status `uploaded_native_java_gpu_probe_frozen_and_readback_verified`.
Do not treat the local package or an intermediate stage proof as evidence that
the remote transfer finished.

No console1.43 result, native Play, JIT or gameplay performance is established.
GPU1.41 remains the accepted baseline;1.42's failed ZIP result remains saved.
