# GPU 1.45 verified delivery

GPU 1.45 is uploaded and full-file readback verified. Its console test is
pending. GPU 1.44/run 2146025 remains the accepted runtime baseline.

- Application/title ID: PS4 Java GPU Probe, PSJV00003
- Remote: /data/pkg/PS4-Java-GPU-Probe-1.45.pkg
- Endpoint: 192.168.1.18:2121
- Build UUID: fb1a82eb-5a99-4ec2-949b-12874d86400d
- Bytes: 573636608
- SHA-256: 5dff384980b9e7cb0e8108811701ee14cd50502919bcb23d0c5dc71bb34b4afa
- Canonical delivery: artifacts/gpu-window-delivery-1.45.json
- Package: artifacts/gpu-java-package-1.45.json
- Derived pending state: artifacts/launcher-progress-entry-1.45-delivered.json
- Stage output: D:/PS4-Java-Builds/gpu-window-delivery-1.45/run-20261019T191913292755Z

The package checks passed SELF/OELF/TLS/lifecycle and native imports, all 22832
package inputs, 21234 session source inputs, 58 exact runtime files and all 467
extracted payloads (466 byte matches plus structured SFO comparison). The
receiver passed 1187 schema checks; compiled inspection passed 72484 checks
including all 4424 JNI mappings and 8848 pointer relocations. Seven additional
GPU/audio/input/startup/TLS binary checks and five preservation tests passed.
The actual immutable preservation index contains 26220 files and has SHA-256
19347a9ff7bb1b2cd663dfdd559dcf8591b2ae11fd23348b2ea71b3c86086d01.

The unchanged official client is a separate private file at
/data/ps4java/runtime-validation/minecraft-1.20.1-client.jar, 23028853 bytes,
SHA-256 56b71336d2b4fdffd197f56595b0da93e32a946f78f382a299b8f4b92758bb0f.
Its official SHA-1 and full FTP readbacks were checked separately; evidence is
artifacts/minecraft-entry-client-delivery-v1.json. It is outside the PKG. Native
and Java checks verify it again before invoking the real client entry point.

The new fixture only passes `--help` and expects the precise rejection of absent
accessToken/version options. No credentials or game/world arguments are supplied.
See docs/minecraft-entry-probe-v1.md and the immutable candidate scope in
docs/native-gpu-stb-1.45.md. The original record-delivery.py helper rejected the
readback binding's additional remote field before writing any derived state;
record-delivery-v2.py checks that field explicitly and successfully produced the
pending-state report. The package/staging/readback proofs were unchanged.

Next: manually install and launch once, allowing the automatic test to finish.
No keyboard/mouse exercise is needed. Record return home, crash, or black over
130 seconds. Leave FTP available; preserve a crash screen without opening an
older probe. Retrieve native/minecraft-entry-evidence-v145/capture.py first, then
run native/gpu/window-delivery-v145/record.py with the actual run ID and confirmed
exit/crash flag. Only a complete successful receipt may be passed to
native/minecraft-entry-evidence-v145/record-success.py. The optional formal class
log has the inherited 2 MiB collection bound; the raw capture helper allows 8 MiB
for diagnosis and does not turn those bytes into a success claim.

This is still Zero without C1/C2 JIT. No 1.45 console execution, authenticated
game startup, Minecraft world, Fabric or gameplay performance is claimed. Native
Play remains locked and the existing source-provenance/license limits remain.
