# Native BSD selector and Java pipe integration,1.38 source milestone

The accepted hardware baseline is GPU1.37 run2013879. Its formal receiver
passes76 library,35 NIO and16 XML assertions, management19, GPU/window/font,
automatic input polling, real PCM, joined worker and clean JVM destruction.
The user confirms return home. See `artifacts/gpu-window-console-1.37-success.json`.
The two failed1.36 runs and their original receiver rejection remain unchanged.

This document records the next implementation and PC checks. **It does not
establish a PS4 selector result.** The1.38 package/delivery and eventual console
receipts remain separate. Native Play stays locked; no Minecraft client or world
has been started, and no TCP/DNS/TLS or performance claim follows from this work.

## Real implementation

`native/nio-selector-v1/build.py` checks source Git blobs against OpenJDK BSD
commit4393b4c31a406bdf46aea1c092c1828846a5b962, generates JNI headers against
the exact source-built Java modules, and compiles20 selected native methods:

| Component | Bindings | Purpose |
| --- | ---: | --- |
| BSD KQueue |7| Event size/offsets, queue creation, registration, timed event polling |
| IOUtil |4| Pipe creation, blocking flags, one-byte wakeup, draining |
| Net |9| InetSocketAddress metadata, BSD policy, six native poll flags |

The existing FileDispatcherImpl/NativeThread implementation and cached IOUtil
descriptor field are reused. No duplicate descriptor cache, global syscall
replacement, dummy queue, synthetic handle or host selector is installed.

The SDK lacks sys/event.h but provides the public kevent type and raw kqueue/
kevent imports. `orbis_event.h` includes that SDK type, asserts all six offsets,
32-byte size/alignment8, signed filters and16-byte timespec, declares the public
raw imports and uses an original field-assignment helper. No syscall numbers
are hard-coded. Matching ABI/imports are compile/link evidence until hardware
execution verifies actual behavior.

The seven KQueue JNI function bodies are unchanged upstream code. Three scoped
pipe deltas are explicit: propagate failed F_GETFL; retry interrupted one-byte
wakeup writes; retry interrupted drain reads. This prevents computing flags
from-1 or marking a lost interrupted wakeup as delivered. Original source
notices remain in generated C. Other inherited selector error paths, including
ignored registration errno in Java and cleanup after a throwing close, are
not represented as comprehensively repaired. Asynchronous channels, socket
transport, reachability and broader network interfaces remain outside scope.

`native/nio-selector-v1/build-runtime.py` preserves every4378 old table row and
adds20 entries, yielding4398 mappings. The strict link keeps the exact510-member
Zero VM, Java image, all old native archives and11 firmware modules. No host
reference object is linked into the console executable.

## Bounded Java workload

The current fixture is `native/nio-selector-probe-v2/SelectorRuntimeProbe.java`.
Its40 checks include three open/register/write/readiness/read/cancel/close cycles,
empty polling, wakeup before select, coalesced wakeup and a joined worker.
All pipe reads/writes are nonblocking, payloads are nine bytes, and waits are
bounded. Production requires the actual KQueueSelectorProvider. No keyboard,
mouse or controller exercise is requested.

The wakeup completion deadline is shorter than the poll timeout. Temporary
test-only mutations that suppress pre-select and worker wakeups both fail;
ordinary timeout expiration cannot satisfy these checks. The earlier v1 Java
fixture/report remains preserved but is superseded because its wakeup timeout
could permit a false positive. The canonical v2 fixture and JAR are unchanged
by the mutation tests.

The JNI session invokes run()I once, requires exactly40, reports exception type
only, balances its local frame and rejects duplicate invocation. Source session
integration is `native/selector-diagnostics-v138/build-session.py`; it appends
this test after the unchanged XML test and before DestroyJavaVM. The old VM,
image, Java fixtures and GPU/input/audio paths are preserved, with exact source
and link-command delta checks in `delivery-gate.py`.

## PC evidence and limits

| Record | Result |
| --- | --- |
| nio-selector-build-v1.json |20 production JNI entries compiled; actual SDK layout/import checks |
| nio-selector-reference-v1.json |273 assertions through the actual production C bodies and real desktop JNI |
| nio-selector-java-probe-v2.json |40-check fixture logic passes on PC; default target-provider requirement rejects the Windows provider |
| nio-selector-wakeup-deadlines-v2.json |Both lost-wakeup mutations rejected |
| nio-selector-java-session-reference-v2.json |Actual wrapper: real fixture, wrong count, thrown exception and missing class; cleanup/duplicate-call checks |
| hotspot-nio-selector-v1.json |Strict current-runtime link,4398 entries, unchanged VM/image/modules/TLS |
| gpu-stb-session-link-reference-1.38-v3.json |72,389 compiled-binary checks,4398 mappings/8796 relocations and ordered session calls |
| gpu-window-schema-reference-1.38.json |937 negative cases, including50 selector cases; no synthetic full hardware success accepted |

The C reference injects OS operations using constants extracted from the target
SDK and checks timeout conversion, EINTR, errors, event-buffer canaries, pipe
flags/packing and cleanup. The existing address-cache helper is injected there;
its separate real-body proof and1.37 hardware result remain distinct. Host Java
execution explicitly disables only the target-provider assertion to test fixture
logic. These are not BSD OS or PS4 Java-selector executions.

The linked call-order walk preserves the original required prefix and explicitly
handles the three later NIO/XML/selector observations. Error paths may skip the
success prefix; only an actual console receipt with every original success gate
and the selector result can establish combined success. Source/metadata-only
preflights are labelled as such and never supply a cache to full staging/upload.

## Build and continuation

From the project root, the completed component sequence was:

```
python native/nio-selector-v1/build.py
python native/nio-selector-v1/test.py
python native/nio-selector-probe-v2/build.py
python native/nio-selector-probe-v2/test-session.py
python native/nio-selector-probe-v2/test-deadlines.py
python native/nio-selector-v1/build-runtime.py
python native/selector-diagnostics-v138/build-session.py
```

Builders refuse to overwrite their canonical reports. Do not rerun them against
completed outputs; create a new revision for changes. Tools under
native/gpu/window-delivery-v138 provide package/schema/stage/receiver handling;
stage-xml-v3.py and stb_gates_xml_v2.py are the actual selected algorithms despite
their inherited filenames. prepare-tools.py is a historical scaffolder, with
subsequent explicit receiver/CFG/gate changes in the final bound source; it is
not an end-to-end regeneration recipe by itself.

Only a fully validated, frozen, full-file readback-verified delivery may be
offered for one manual launch. Then use selector-diagnostics-v138/capture.py
and the current receiver with the actual native run ID and user exit result.
Preserve crashes/partial results rather than replacing or relabelling them.
No remote console control. FTP192.168.1.18:2121, one connection at a time.

Source provenance remains partial_historical_builder_divergence: this is a
narrow source-backed extension, not a clean reproducible build of the entire
older stack. Public redistribution readiness remains false. Original project
code uses the root MIT license; extracted OpenJDK bodies retain GPLv2 plus
Classpath notices. OpenOrbis has its own GPLv3/header and libc provenance; do
not relabel dependency code as MIT or BSD. Preserve the pinned dependency
license sources and the existing unresolved third-party notice inventory.
