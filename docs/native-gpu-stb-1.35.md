# GPU1.35: logging-initialization investigation

This private PSJV00003 package investigates the actual1.34 logging regression.
GPU1.33/run2074838 remains the accepted combined console baseline. GPU1.34's
normal return home did not establish success: logging returned127/37 and the
new filesystem fixture was never invoked. Its rejected evidence is preserved.

Candidate1.35 preserves1.34's VM/image,4,371 JNI implementations,51 runtime
files and Java JARs. It enables first-init/exception tracing and attempts the
existing automatic NIO fixture after success or EPROTO, preserving the earlier
error. This is an investigation build, not a claimed repair or console result.

Build UUID: `98f1d859-8993-4c89-bab6-d0e7b9bf2454`.
Package:507117568 bytes,SHA256
`adceab5ca253f34d6af712c6dd747d49ecedcab801daa739b58605d1d68e7d45`.
Compilation/package validation is recorded in
`artifacts/gpu-java-window-build-1.35.json` and
`artifacts/gpu-java-package-1.35.json`. Upload/readback and console results must
come from their separate receipts; neither follows from these local checks.

The full-success receiver still requires all76 dependency assertions, previous
management/GPU/window/STB/input/audio/shutdown gates and NIO mask7/counts7,20,8.
PC evidence includes15+25 source-built BSD provider checks, first-failure log
capture,837 negative-only receiver checks and rejection of the real1.34 failure.
Existing NIO malformed-record cases are retained behind exact validator AST
equality. Fixed AES vectors do not establish secure entropy or TLS.

Install/launch are manual. No remote console control or physical input exercise
is needed. Keep Native Play locked: no Minecraft game/world, Fabric, JIT,
performance or shader-pack compatibility result exists.

Detailed findings, reproduction, evidence collection and limitations:
[filesystem investigation handoff](nio-regression-1.34-1.35.md).
