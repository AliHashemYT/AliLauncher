# OpenJDK EC provider prepared for later HTTPS integration

The separate source build is recorded in
[java-ec-source-v1.json](../artifacts/java-ec-source-v1.json).
It compiles the unchanged `jdk.crypto.ec` provider at OpenJDK commit
`4393b4c31a406bdf46aea1c092c1828846a5b962` against our seven existing target
module archives. The 35 sources produce 88 classes and no native headers or
additional JNI bindings. No upstream dependency files were modified.

The newly compiled source provider passes 23 assertions on Windows: P-256
ECDH/ECDSA, encoded key round trips, malformed-key and unsupported-curve
rejection, wrong-key/changed-message signature failures, X25519 agreement and
Ed25519 signatures. Class-load logs bind those operations to the patched source
classes. These are compatibility and failure-path checks with host SUN DRBG,
not PS4 execution, independent cryptographic certification or proof of a
secure console entropy source.

The first recipe's absolute Windows logging path was rejected before VM
startup. The failure is retained in
[java-ec-source-v1-host-launch-failed.json](../artifacts/java-ec-source-v1-host-launch-failed.json).
The selected [build-v2.py](../native/ec-source-v1/build-v2.py) uses a relative
log filename and passes. Source compilation and provider code remain unchanged.

This work does not alter the currently staged GPU 1.48 package. Its image still
has seven modules and no EC module. A future integration must add this source
archive with the correct platform loader, retain all existing image contents,
update the image integrity gate and exercise the algorithms on the PS4. It
must also supply reviewed trust roots and establish a certificate- and
hostname-validated HTTPS exchange. Native Play and authentication remain
pending.
