# Validated private TLS loopback package

GPU1.53 was built and independently validated on2026-10-20. This records a
local build, not an upload or target TLS result. Build UUID is
`133e47bd-662f-4a1c-a6e9-7ae0b1560296`.

- Package605093888bytes, SHA-256
  `7cc82dc8da38f0d1bc7d4cea7174e3198e602a89a9779e9a1677414e7928b4aa`.
- Package report `artifacts/gpu-java-package-1.53.json`.
- Build output `D:/PS4-Java-Builds/gpu-java-package-1.53/run-20261020T195129873274Z/`.
- Recorded package inputs23647; native session inputs21998.
- Payloads470; runtime inventory61, with the summary calculated from that inventory.
- Candidate title PS4 Java GPU Probe, PSJV00003; target basePS4/FW11.00.

Structural SELF/OELF/lifecycle/import/TLS-layout checks and byte extraction
passed. The linked ELF retains4424 JNI mappings and8848 pointer relocations.
The separate final ELF audit confirms nine actual TLS/EC/process-DNS call
routes, unchanged firmware imports and unchanged VM/image. The audio binary
TLS-layout proof concerns native thread-local storage; it is distinct from
the Java encrypted-network TLS fixture being introduced here.

All seven binary/audio checks and the72518-check JNI link proof passed.
The receiver's1203 schema cases and component cases158TLS/365network/66EC
passed, with five preservation-reuse cases. No complete positive hardware
receipt was fabricated. The seven interpreted host TLS scenarios pass53
assertions;12 production JNI cases cover callbacks, failures and cleanup.

Accepted152/run2098680 remains the console baseline. Its358 selected Java
assertions and management19 are retained. Complete153 success would require
those358 plus53TLS assertions, management19 separately, graphics/audio/input,
all15TLS checkpoints and clean VM/application shutdown. A return home alone
will not promote target TLS capability without the exact package/run logs.

The private fixture uses only a PUBLIC TEST identity and IPv4 loopback. It does
not establish external HTTPS, approved production trust, authentication, game
startup/world, Fabric, JIT or performance. System DNS and firmware remain
unchanged. Source-reproducibility and release-license qualifications remain.
The separate HTTP response component's241 host checks are outside this PKG.
