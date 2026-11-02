# GPU 1.52: source EC provider candidate

This private OpenOrbis candidate extends the accepted 1.51 workload on the
base PS4, firmware 11.00. Build UUID is
`6f662b48-b947-4746-9bcf-d81c081c157d`. Native Play remains locked.

The new eight-module image adds the unchanged pinned OpenJDK 17 source EC
provider, with jdk.crypto.ec and jdk.zipfs on the platform loader. Its modules
file is 34673370 bytes, SHA-256
`ae2c05621bfe79fcfbbed151ca02d0df446e9ce021be3d60743c51206444f59e`.
Two independent jlink outputs matched; the image audit retained the previous
module resources and checked new classes, loader policy and negative cases.
No desktop provider class files or proprietary SDK material were imported.

The Zero VM archive changes only its exact image-size constant. All 509 other
members remain identical to the accepted 128 MiB heap/256 MiB RAM-policy VM,
including its bounded mapping audit. Real generated configuration/startup
bodies passed 128 host assertions. JIT remains absent; this is interpreter
bring-up, not compiled Java execution or a game performance measurement.

The 26-check Java fixture covers provider/module/platform-loader identity,
P-256 ECDH/ECDSA, key encodings and malformed inputs, changed-message and
wrong-key rejection, X25519 and Ed25519. Target execution explicitly selects
SUN NativePRNGNonBlocking with no provider fallback. It does not log keys,
random bytes or exception messages. Functional round trips do not constitute
independent cryptographic certification or an entropy-strength assessment.

The exact source provider and fixture passed 26 checks on an interpreted
Windows JVM using explicit host SUN DRBG. This host RNG is confined to the
reference driver. Production JNI tests preserve the actual missing Unix RNG
failure on Windows and exercise controlled success, wrong count, exception,
missing method/signature/class, null environment and duplicate invocation.
Seven JNI cases passed; 66 EC component-receipt checks reject malformed claims.
The original 1203 schema and 365 network component cases also pass. No complete
positive hardware receipt was manufactured.

The final ELF retains 4424 JNI mappings and 8848 pointer relocations. Actual
call inspection confirms EC invocation and JSON serialization, plus all five
existing resolver/policy routes. Undefined firmware imports, network session
object and process-only router policy are preserved. The original 58 runtime
payloads other than the modules image are unchanged; one EC fixture JAR is
added. GPU, audio, input and lifecycle binary checks passed again.

The selected delivery recipe is
`native/gpu/window-delivery-v152/stage-v2.py`. Its predecessor is retained;
the only recipe correction selects the completed five-case freezer proof's
actual filename, `gpu-freeze-reference-1.51-ancestor151.json`. That label names
the ancestor; its bound implementation is the new 152 freezer. No freezer
behavior or validation was removed. See
`artifacts/ec-freezer-proof-name-correction-v1.json`.

Packaging is static evidence. A separate exact-package/run receipt must show
the real target EC result, retained workload and clean VM/application exit.
The trust-store candidate remains outside this package and has not been
approved for authentication. There is no TLS exchange, certificate/hostname
verification, account, Minecraft menu/world, Fabric, shader or performance
claim. Console system DNS remains unchanged. Historical source-reproducibility
and dependency-license qualifications remain; this is not a public release.
