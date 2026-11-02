# GPU1.38 verified delivery and next console step

GPU1.38 is uploaded and the complete FTP readback matches the checked PKG.
Hardware selector success remains pending. The accepted combined hardware
baseline is1.37 run2013879; its127 selected library/NIO/XML assertions and all
old GPU/input/audio/shutdown checks passed with user-confirmed normal return.

## Exact candidate

- Remote:/data/pkg/PS4-Java-GPU-Probe-1.38.pkg
- Size:540147712 bytes
- SHA256:cc5142c2de39b71be8da6a0f8e2bc87ef6e6944c7ae414dabee47d539de3fb9f
- Build UUID:1e578b23-0740-405d-9176-ccfe0ed32a33
- Delivery:artifacts/gpu-window-delivery-1.38.json
- Progress:artifacts/launcher-progress-selector-1.38-delivered.json
- Output:D:/PS4-Java-Builds/gpu-window-delivery-1.38/run-20261019T040858844823Z
- Preservation index SHA256:7399ade4d13bacf8f9684a87e7a616ce8627d83a021570d80886f2c44d25db4d

The full stage independently verified22,183 package inputs,20,580 current-session
source inputs,475 payloads (474 byte matches and one SFO-field match), actual
SELF/OELF/TLS/lifecycle, all source gates and937 negative schema cases. It froze
23,536 inputs, reusing17,621 individually rehashed older copies, then read back
the entire uploaded package. No process/helper remains running.

The selected tools are stage-selector-v4.py/stb_gates_selector_v3.py in
native/gpu/window-delivery-v138. Original staging rejection sources are preserved;
the exact corrected expected call list is documented in native-gpu-stb-1.38.md
and artifacts/selector-stage-preflight-rejection-v138.json. The source/metadata
preflights did not provide a cache to the fresh full stage or upload. The package
itself was not changed for these validator/documentation corrections.

## Source change and PC evidence

Twenty real pinned BSD JNI entries implement KQueue and the pipe/Net initialization
closure. They extend4378 unchanged table rows to4398. The VM archive, Java image,
old Java fixtures,11 firmware modules and GPU/input/audio paths remain unchanged.
The new Java workload requires the real KQueueSelectorProvider by default and
contains40 bounded pipe/readiness/cancellation/wakeup/cleanup checks.

Actual-body C/host-JNI reference:273 assertions. Compiled ELF:72,389 assertions,
4398 mappings and8796 relocations. Four actual JNI-wrapper cases pass, two
lost-wakeup mutations are rejected, and the prior seven GPU/audio/input lifecycle
and32 real legacy-verifier metadata API checks pass. Host Java execution checks
fixture logic with the provider assertion explicitly disabled; it is not target
BSD selector execution. See native-selector-1.38-source.md for exact scope,
native signatures, source paths, licensing and immutable build recipes.

## Manual test and collection

The user installs and launches PS4 Java GPU Probe once with existing devices
connected, lets it finish automatically and reports return home/crash/black over
130 seconds. No typing, clicking, movement or physical controller exercise.
Never remotely control the console. Leave FTP enabled at192.168.1.18:2121; use
only one connection at a time.

On the user's reply, first preserve raw evidence:

```
python native/selector-evidence-v138/capture.py
```

This new helper prints javaSelector alongside the existing compact results and
preserves stable complete bytes, including per-build/per-run VM logs. The older
package-bound capture helper remains unchanged and still captures full bytes.

Then run the exact receiver with the actual native run ID. Add the clean-exit
flag only if the user confirmed a normal return:

```
python native/gpu/window-delivery-v138/record.py --host 192.168.1.18 --port 2121 --run ACTUAL_RUN_ID --normal-exit-confirmed
```

For a crash/hang, inspect the receiver's CLI and retain the actual outcome;
never assert a normal exit or construct a passing hardware summary. Every old
success gate plus javaSelector code0/result40, balanced frames and exact stage
order must pass. Preserve partial failures and original logs. Do not open an
older probe after a crash before retrieving its evidence.

## Remaining limits

No PS4 selector result, TCP/DNS/TLS, secure entropy, Minecraft startup/world/
save/reload/Fabric, JIT, game performance or full OpenGL conformance is established
by this delivery. Native Play stays locked. Whole-stack source provenance remains
partial_historical_builder_divergence; clean-source reproducibility and public
binary redistribution readiness remain false. No GitHub publication was done.

Completed build reports, versioned sources, frozen copies and receipts are
immutable. Root README and agent-handoff.md carry the latest state; original
pre-test documents retain their historical pending wording.
