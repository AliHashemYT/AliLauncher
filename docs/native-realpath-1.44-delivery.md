# GPU1.44 verified delivery

GPU1.44 is uploaded to `192.168.1.18:2121` at
`/data/pkg/PS4-Java-GPU-Probe-1.44.pkg`. Full-file FTP readback matches the
local validated package. The user will install and launch it manually.
No console1.44 result is asserted yet.

- Application: PS4 Java GPU Probe / PSJV00003 / version1.44.
- Build: `be792b0d-7f51-46f5-84b0-2f9bf690d68e`.
- Package:571473920 bytes, SHA256
  `e9771bf0d540406a0a606c3c22747b3228ae933f3d7a6912320e7fc09dffce54`.
- [Delivery receipt](../artifacts/gpu-window-delivery-1.44.json).
- [Derived progress](../artifacts/launcher-progress-realpath-1.44-delivered.json).
- [Package validation](native-realpath-1.44-package-v2.md).

Fresh staging verified22787 package inputs,21188 session source inputs and466
extracted payload files (465 exact byte matches and one structured SFO match).
The final stage proof includes1137 malformed receipt checks. Immutable index
contains26157 files,23855 reused only after rehashing their previously frozen
bytes. Index SHA256
`3a82bd3f2bc367bab038ab95c37a31bdfd2b8c5b8a91f802ba0b455e99bd9581`.
The successful delivery directory is
`D:/PS4-Java-Builds/gpu-window-delivery-1.44/run-20261019T175540725093Z`.

This candidate retains the full previous Java/GPU/input/audio workload and
unchanged32-check ZIP fixture, adds six mutation/lstat natives and a checked
absolute realpath native. Their PC references pass425 and1618 checks. The
actual executable inspection verifies4424 JNI mappings and8848 relocations.
Symbolic-link resolution remains explicitly unsupported. The preceding1.43
package was held before upload; the blocked1.44 recipe and corrected v2
recipe are separate preserved evidence. No failed result is relabeled.

After the manual run, preserve logs with
`native/realpath-evidence-v144/capture.py`. Use the actual run ID with
`native/gpu/window-delivery-v144/record.py --host 192.168.1.18 --port 2121 --run RUN`.
Add `--normal-exit-confirmed` only after the user's report of a normal return.
The formal collector must pass all old gates plus javaZipfs code0/result32
before `native/realpath-evidence-v144/record-success.py` can derive success.
No physical keyboard/mouse exercise or remote control is needed.

Accepted baseline remains GPU1.41/run2087140. Native Play, actual Minecraft
startup/world/Fabric, JIT, shader packs, gameplay performance, full POSIX/ZIP
conformance, DNS/TLS, secure entropy and repeated stability remain unverified.
The package remains a private fixture; historical clean-rebuild and dependency
license qualifications have not been removed by this delivery.
