# GPU1.44 package v2 validation

GPU1.44 is built and locally validated; FTP delivery is a separate pending step.

- Application: PS4 Java GPU Probe / PSJV00003 / version1.44.
- Build: `be792b0d-7f51-46f5-84b0-2f9bf690d68e`.
- Package:571473920 bytes, SHA256
  `e9771bf0d540406a0a606c3c22747b3228ae933f3d7a6912320e7fc09dffce54`.
- Canonical successful report:
  [gpu-java-package-1.44-v2.json](../artifacts/gpu-java-package-1.44-v2.json).
- Output directory:
  `D:/PS4-Java-Builds/gpu-java-package-1.44-v2/run-20261019T173722354389Z`.

The v2 recipe corrects the erroneous expected source-revision literal without
changing the source checkout, native implementations, Java image, VM archive
or candidate executable. The first blocked recipe/report remain preserved.
The selected recipe's six40/64-character digest literals match the actual
preceding recipe and the OpenJDK checkout. Actual compiled inspection v4 binds
package-v2.py. Receipt schema v2 establishes valid standalone component controls
before1137 malformed-input cases, including50 ZIP-specific negatives.

Actual ELF/OELF/SELF, TLS, public SDK import/NID, PKG digest/signature and
extraction byte-comparison checks passed. The package binds22787 inputs and57
runtime payload files. Runtime scope is the unchanged automatic workload with
six mutation/lstat JNI adapters and a checked absolute realpath adapter.
Read [candidate details](native-gpu-stb-1.44.md).

Fresh full verification, immutable preservation and FTP full-file readback must
complete before delivery is claimed. Their canonical artifact will be
`artifacts/gpu-window-delivery-1.44.json` with status
`uploaded_native_java_gpu_probe_frozen_and_readback_verified`.
An intermediate stage proof is not a successful delivery.

No1.44 hardware result is asserted. GPU1.41 remains the accepted baseline;
1.42's failed ZIP result and1.43's pre-upload hold remain separate evidence.
Native Play, JIT and gameplay performance remain unverified.
