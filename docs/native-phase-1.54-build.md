# Validated private diagnostic observer package

GPU1.54 is locally built and structurally validated. This records a local
package, not an upload or console result. Build UUID is
`e17ab749-bd4e-4a69-b49d-ede8d1dbe478`.

- Package607191040bytes, SHA-256
  `abd240246193c50e806397f751e5039504fe526cbc2b9e17d3d61386f8ca090e`.
- Report `artifacts/gpu-java-package-1.54.json`.
- Output `D:/PS4-Java-Builds/gpu-java-package-1.54/run-20261020T205428060804Z/`.
- Package inputs23689; session inputs22033; payloads470; runtime files61.
- Title PS4 Java GPU Probe, PSJV00003, basePS4/FW11.00.

The same61 runtime payloads and VM/image remain. Only repeated canonical VM
phase diagnostics are sampled in a new native observer. All other checkpoints,
411 selected assertions, management19, graphics/audio/input/lifecycle requirements
and120-second worker deadline remain. Static checks do not establish a target
timing improvement or a completed TLS test.

All seven binary/audio checks passed. The final JNI link inspection passed72520
checks with4424 mappings and8848 pointer relocations; the two additional checks
reflect the observer's extra linked symbols, not new Java workload assertions.
The actual ELF audit verifies ten observer/TLS/EC/DNS call routes, unchanged
firmware imports and unchanged VM/image. Schema1203, TLS158, network365, EC66
and five immutable-reuse cases passed. The sampler's edge/saturation, concurrent
and real-trace replay proof is `artifacts/phase-trace-reference-v1.json`.

Accepted152/run2098680 remains the console baseline. Actual153/run2093572 was
rejected after the worker deadline before TLS; see
[timeout evidence](native-tls-1.53-console-timeout.md). Complete154 success still
requires a real exact-package/run receipt and user-confirmed home return with
joined worker, successful VM destruction, empty fault and normal shell exit.

TLS uses PUBLIC TEST identities and loopback only. Native Play, Internet HTTPS,
production trust/entropy policy, authentication, Minecraft menu/world, Fabric,
JIT and performance remain unverified. Historical source/release qualifications
remain. No firmware, system DNS or account changes are included.
