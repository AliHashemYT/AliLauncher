# GPU1.44 ZIP filesystem repair candidate

Build `be792b0d-7f51-46f5-84b0-2f9bf690d68e` preserves the source seven-module
ZIP image, HotSpot Zero archive, all Java fixtures and the GPU/input/audio
libraries. It retains the six checked mutation/lstat adapters and adds
`UnixNativeDispatcher.realpath0` for verified absolute paths without links.
Relative native paths and symbolic links are explicitly unsupported.

The source executable is144854912 bytes, SHA256
`d88b626e5adc29367de6425d181c7f59938d8ca7dc095fe0335a61e856c57dc1`.
This identifies the ELF, not a completed package or console result.
[Session report](../artifacts/gpu-java-window-build-1.44.json).

The425-check [mutation repair](native-filesystem-mutation-v2.md) and1618-check
[canonicalizer](native-realpath-v1.md) have separate PC references using real
desktop JNI and injected kernel/metadata boundaries. The actual executable
inspection passes72482 checks,4424 JNI mappings and8848 relative relocations.
The static legacy verifier, native/Java session order, audio/input ownership,
VideoOut startup, scoped semaphore routing and4608-byte TLS layout remain
verified by PC checks. Receipt negatives1137 and preservation tests5 pass.

The known-native audit covers21 reviewed Unix dispatcher names and pinned
ZIP/default-file-provider call sites. It caught the missing realpath0 before
1.43 delivery. It is not an exhaustive call graph or proof that1.44 will pass.
The unchanged32-check ZIP test still must run on the PS4.

The delivery gate validates the real held1.43 PC package with its immutable
original gate, then checks the exact1.44 identity/registry/new-archive delta.
This preserves all six prior adapters and old fixtures without pretending
that1.43 was uploaded or passed a console test. GPU1.41/run2087140 remains
the accepted console baseline, and1.42's failed ZIP result remains saved.

Selected tools:

```powershell
python native/realpath-diagnostics-v144/build-session.py
python native/gpu/stb-runtime-v144/test-session-link-v4.py
python native/realpath-link-checks-v144/test-verifier-link.py
python native/realpath-diagnostics-v144/audit-known-closure.py
python native/realpath-diagnostics-v144/recipe-preflight.py
python native/realpath-diagnostics-v144/preflight-v2.py
python native/gpu/window-delivery-v144/schema-reference-v2.py
python native/gpu/window-delivery-v144/package-v2.py
python native/gpu/window-delivery-v144/stage-realpath-v2.py --upload --host 192.168.1.18 --port 2121
```

Do not rerun completed commands or change their bound source. Packaging and
fresh full staging must finish before delivery is claimed. The source-provided
historical notice prose in the package is not a new capability claim; these
candidate and native receipts describe the exact additions.
The first1.44 package attempt is preserved as blocked: a generated recipe
changed four digits inside the expected OpenJDK commit. The checkout and
runtime were unchanged. Selected package-v2 restores that pin, uses a separate
package report, and is bound by the new compiled v4 inspection. Its AST pin
preflight compares all six digest literals against the actual preceding recipe.
Do not rerun the original prepare-tools.py scaffold. Schema-reference-v2 also
repairs the old ZIP stage-label fixture and requires valid standalone component
controls before its50 ZIP rejection cases; it constructs no full hardware
success receipt. These selected revisions supersede the original package,
stage and schema scripts while preserving their completed outputs.

Only after a readback-verified delivery should the user manually install and
launch PS4 Java GPU Probe once. No typing/clicking exercise or remote control.
Preserve logs with `native/realpath-evidence-v144/capture.py`, then use
`native/gpu/window-delivery-v144/record.py` with the actual run ID and a clean
exit flag only after user confirmation. Successful derivation requires every
old gate and javaZipfs code0/result32.

Native Play, actual Minecraft startup/world/Fabric, JIT, shader packs, game
performance, full ZIP/POSIX conformance, secure entropy, DNS/TLS and repeated
stability remain unverified. Private binary licensing and historical source
reproducibility qualifications remain explicit.
