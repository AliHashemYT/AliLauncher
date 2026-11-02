# Native TCP component and GPU1.39 candidate

This revision preserves the accepted GPU1.38 VM, image, Java fixtures and
GPU/input/audio/selector sessions. It adds a narrow IPv4 TCP/channel closure
before JVM destruction. It does not establish DNS, external networking, TLS,
secure entropy, Minecraft startup or playable performance.

## Accepted hardware baseline

GPU1.38 run1882680 passes40 actual KQueueSelectorProvider/pipe assertions and
the previous127 library/NIO/XML assertions. Management19, native and Java GPU
windows, STB image/font checks, automatic input polling, real PCM output,
joined worker and JVM destruction pass. The user confirms normal return home.
Formal receipt:

D:/PS4-Java-Builds/gpu-window-console-1.38/run-20261019T044147807414Z/console-receipt.json

Derived evidence is artifacts/gpu-window-console-1.38-success.json and
artifacts/launcher-progress-selector-1.38-success.json. Completed1.38 sources,
reports and copies are immutable. Earlier delivery documents retain their
original pending wording.

## Native source and ABI

native/nio-tcp-v1/build.py extracts actual upstream function bodies from pinned
OpenJDK BSD commit4393b4c31a406bdf46aea1c092c1828846a5b962, generates JNI headers
against the source-built jmods and compiles with the public OpenOrbis headers.
Original GPLv2 with Classpath Exception notices remain with extracted sources.

The replacement archive has37 JNI entries:20 preserved selector entries plus
17 transport/dispatcher entries. The exact old kqueue.c and selector_pipe.c
objects are reused. The old nine Net initializer bodies retain their behavior
inside the expanded tcp_net.c; the old selector archive is replaced, not linked
alongside a duplicate Net object.

New Net methods: isIPv6Available0, isReusePortAvailable0, socket0, bind0,
listen, connect0, accept, localPort, localInetAddress, remotePort,
remoteInetAddress, shutdown, poll and pollConnect. SocketDispatcher adds
read0/readv0; FileDispatcherImpl adds writev0. The build report records exact
JNI signatures, source hashes, generated headers and compiled objects.

Three scoped source changes initialize poll output flags, defer accepted-FD
publication until address/array creation succeeds (closing the new FD on
failure), and populate BSD sockaddr length bytes. Static assertions check
one-byte sa_family_t, four-byte socklen_t,16-byte IPv4 sockaddr and28-byte IPv6
sockaddr with exact field offsets. Existing IPv6-disabled policy remains;
compiled IPv6 conversion helpers do not establish IPv6 transport support.

## PC evidence

- artifacts/nio-tcp-build-v1.json: actual native source compilation and37-entry archive.
- artifacts/nio-tcp-reference-v1.json:280 checks executing actual C bodies with
  real JNI and exact source-built address class bytes. OS calls are injected.
  Covers errno/exception mapping, interrupted/pending/nonblocking operations,
  data/length canaries, address conversion, descriptor ownership, partial/vector
  I/O, EOF and accepted-FD cleanup after a real Java output-array failure.
- artifacts/hotspot-nio-tcp-v1.json: strict current-runtime link,4398 unchanged
  registry rows plus17 new rows (4415 total), zero strong unresolved imports,
  preserved VM/image and unchanged11 firmware modules.
- artifacts/nio-tcp-java-probe-v1.json: actual32-check Java fixture compiles
  against target source jmods and passes using host loopback. Only the target
  provider assertion is explicitly disabled for this host reference; the
  default rejects the wrong provider.
- artifacts/nio-tcp-java-session-reference-v1.json: four actual JNI-wrapper
  cases; balanced frames, exceptions restricted to type names and duplicate
  invocation rejected. This does not execute the PS4 TCP provider.

Reference-only declaration adaptation: Windows JNI defines jint as a32-bit
long, whereas the target body uses int for bind0's port. The host declaration
uses jint without changing statement bodies or the target declaration.
Failed intermediate reference outputs remain under separate D: run directories.

## Target fixture and integration

native/nio-tcp-probe-v1/TcpRuntimeProbe.java requires the real
sun.nio.ch.KQueueSelectorProvider by default. Two bounded IPv4 loopback cycles
exercise ephemeral bind/listen, nonblocking connect/finishConnect/accept,
local/peer address identity,4099-byte pattern transfers, scatter/gather,
empty reads, shutdown/EOF, selection-key cancellation and closed-channel errors.
The address is numeric127.0.0.1; no name lookup or external connection is made.
Each wait has a three-second deadline; the unchanged app worker deadline is120s.

native/tcp-diagnostics-v139/build-session.py creates a new identity, appends
one hash-preflighted TCP fixture JAR and invokes it after the unchanged selector
session. The completed recipe's short docstring retains the earlier generic
BSD tcp/pipe wording; the source and report explicitly implement TCP/channel
testing and preserve the separate selector workload.

Selected delivery tools are native/gpu/window-delivery-v139/package.py,
stage-tcp-v5.py, stb_gates_tcp_v4.py and record.py. The exact-delta gate is
native/tcp-diagnostics-v139/delivery-gate.py. It checks source/table/archive
replacement, unchanged prior inputs and payloads, then applies the original
selector gate to the actual historical1.38 package without relabeling its result.
The newer freezer reuses only independently rehashed copies from verified1.38.

The receiver requires javaTcp code0/result32, balanced frames and selector-end
before TCP before JVM destruction, in addition to all old success gates. Its
negative-only schema tests reject50 malformed TCP result/order cases without
constructing a full positive hardware receipt.

## Build and collection

Run component recipes in dependency order: native build.py, test.py,
build-runtime.py; Java build.py and test-session.py; session build; compiled
link/audio/input/startup/TLS/shutdown checks; package.py; negative schema; full
stage validation, freezing and upload. Each completed versioned report/source
is immutable. Do not overwrite/rerun a completed canonical output.

Only after full-file FTP readback should the user manually install and launch
/data/pkg/PS4-Java-GPU-Probe-1.39.pkg once. No typing/clicking exercise is needed.
Never remotely control the console. FTP is192.168.1.18:2121, one connection at
a time. Preserve raw records immediately, then run the exact1.39 receiver with
the actual run ID and a normal-exit flag only after the user confirms it.

Native Play stays locked. Source provenance still records historical builder
divergence, and private fixture public-binary readiness remains false because
the existing Mojang logging notice issue is unresolved. No publication is done.
