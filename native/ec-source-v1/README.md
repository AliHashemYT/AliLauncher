# Separate OpenJDK EC provider candidate

Use `python native/ec-source-v1/build-v2.py` on a fresh output state. The
selected recipe uses the repository's pinned OpenJDK BSD source and compiles
the unchanged `jdk.crypto.ec` module against the current seven target jmods.
Do not overwrite its completed artifact; use a new revision for later changes.

`build.py` compiled the module but its host launch failed before VM startup:
the Windows launcher rejected an escaped drive path in `-Xlog`. The attempt
and original sources are preserved. `prepare-v2.py` records that failure and
creates the selected recipe with a relative log filename. No upstream source,
module policy or target image changed in this repair.

The completed report is `artifacts/java-ec-source-v1.json`: 35 pinned Java
sources, 88 emitted classes, no generated native headers and no new JNI
bindings. Twenty-three assertions execute the newly compiled provider through
a patched Windows host module. Class-load records confirm the selected source
implementations of SunEC, ECDH, ECDSA, X25519 and Ed25519 were loaded. The
reference covers P-256 key agreement/signatures, key encoding, changed-message
and wrong-key rejection, malformed keys, unsupported curves and the X25519/
Ed25519 paths. It uses the Windows host's explicitly selected SUN DRBG;
it does not establish a PS4 random source or a known-answer-vector certificate.

The source module's loader policy is `platform`, matching the pinned OpenJDK
loader map. Legal notices and every compiler input are bound in the report.
This component is separate from GPU 1.48: it is not in that package or its
runtime image and has not executed on PS4. Integrating it later requires a new
source-bound runtime image, loader/image-gate checks and actual console crypto
evidence. Trust roots and verified HTTPS remain separate requirements.
