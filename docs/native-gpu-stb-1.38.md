# GPU Probe1.38: BSD selector and pipe candidate

## Current delivery state

The executable and PKG are built and structurally validated. Hardware execution
and delivery remain pending until their separate receipts exist. Do not infer a
PS4 selector result from PC execution or successful package construction.

- Package report: artifacts/gpu-java-package-1.38.json
- Session report: artifacts/gpu-java-window-build-1.38.json
- Build UUID:1e578b23-0740-405d-9176-ccfe0ed32a33
- Package bytes:540147712
- SHA256:cc5142c2de39b71be8da6a0f8e2bc87ef6e6944c7ae414dabee47d539de3fb9f
- Output: D:/PS4-Java-Builds/gpu-java-package-1.38/run-20261019T034649020199Z
- Proposed remote path:/data/pkg/PS4-Java-GPU-Probe-1.38.pkg

The accepted hardware baseline is1.37 run2013879, whose formal receipt passes
all127 selected library/NIO/XML assertions and the existing management/GPU/font/
input/PCM/shutdown gates. Its user-confirmed exit is normal. See
artifacts/gpu-window-console-1.37-success.json. The two failed1.36 runs and all
their original logs/rejections remain unchanged.

## Change and validation

See native-selector-1.38-source.md for implementation, source paths, exact PC
evidence, build order, licensing and limitations. Twenty real pinned BSD JNI
bindings are added to the4378-entry table. The actual4398 mappings and8796
relocations pass72,389 compiled-binary assertions. VM archive, Java image,
old Java fixtures and11 firmware modules remain unchanged.

The one new40-check Java workload tests local pipes, readiness, cancellation,
pre-select/coalesced/worker wakeup and repeated cleanup. Its default requires
the real KQueueSelectorProvider. The current fixture is nio-selector-probe-v2;
both lost-wakeup mutations are rejected. All273 actual C-body/host-JNI checks,
four wrapper cases,32 legacy-verifier metadata APIs, seven GPU/input/audio/
lifecycle checks and937 malformed-receipt cases pass. These are PC facts.

The package has53 exact runtime payloads and475 payload entries in total.
Its22,183 input records are rehashed by the packager. An independent full
stage must revalidate the closure, payloads, SELF/OELF/TLS/lifecycle, source
preservation and all success/rejection gates before freezing and upload. FTP
readback must match the whole package. Metadata-only preflights seed expected
bindings, are explicitly labelled and never authorize delivery by themselves.

## Selected tools and preserved staging failures

Use native/gpu/window-delivery-v138/stage-selector-v4.py with
stb_gates_selector_v3.py. The older stage-xml-v3.py/stb_gates_xml_v2.py remain
immutable: their inherited expected compiled session list omitted the new
selector. The actual compiled proof correctly contains the nine sessions
followed by DestroyJavaVM. The new gate requires that exact list, retaining
every old session. artifacts/selector-stage-preflight-rejection-v138.json
records this actual metadata-preflight rejection and the exact narrow delta.

The first run of the corrected metadata preflight then stopped because this
standard handoff document did not yet exist. This was a missing documentation
input, not a native or console failure. It must be present and hash-bound in
the fresh full stage. No package/executable was changed for either correction.
The actual receiver is native/gpu/window-delivery-v138/record.py, requiring
all old success gates plus javaSelector code0/result40 and correctly ordered,
exactly-once JNI stage markers. Its new50 malformed selector cases are counted
separately in the937 total; an inherited audio-subtotal label also includes
those new cases and should not be treated as a disjoint category.

## One future manual test

Only after verified delivery, the user installs and launches PS4 Java GPU Probe
once with existing devices connected. No typing, clicking, movement or physical
controller exercise is needed. It should run automatically and return home.
Record return/crash/black-over130s honestly. Never remotely control the console.

Retrieve logs immediately with selector-diagnostics-v138/capture.py, preserving
stable raw records and per-build/per-native-run VM diagnostics. Then run
window-delivery-v138/record.py using the actual run ID and user exit result.
The capture helper's concise printed run summary omits javaSelector, but the
complete raw summary bytes and full receiver retain and validate that field.
Do not open an older probe after a crash before retrieving the logs.

## Scope and release limitations

Native Play is locked. This build does not test TCP, DNS, TLS, secure entropy,
an actual Minecraft entry point/world/save/Fabric, JIT, gameplay frame rate or
OpenGL conformance. The Zero interpreter and real Liverpool GPU backend remain.
Complete selector error recovery/asynchronous channels are not established.
Physical input retains earlier evidence rather than a repeated exercise here.

Source provenance remains partial_historical_builder_divergence. Whole-stack
clean-source reproducibility and public binary redistribution readiness remain
false. Preserve all generated source, original notices, exact inputs, source
archives, private fixture licensing limits and old failures. No public release
or GitHub publication is performed by these builders.
