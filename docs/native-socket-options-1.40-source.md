# Socket-option component for GPU 1.40

GPU 1.39 run2039454 is the accepted combined console baseline. Its32 Java
TCP assertions and all previous167 library/NIO/XML/selector assertions pass,
along with management19, GPU/input/PCM/worker/VM cleanup and user-confirmed
normal return. Evidence is artifacts/gpu-window-console-1.39-success.json.

The next component adds the two actual OpenJDK Net.getIntOption0 and
Net.setIntOption0 JNI bodies and unchanged NET_GetSockOpt/NET_SetSockOpt BSD
helpers from commit4393b4c31a406bdf46aea1c092c1828846a5b962. Source generation
verifies Git blobs and retains original GPLv2 with Classpath Exception notices.
Public OpenOrbis headers and generated target JNI headers define the ABI.
The exact linger layout is8 bytes, two4-byte integer fields at offsets0/4;
socklen_t is4 bytes.

Source: native/nio-socket-options-v1. Native build and actual-body reference:
artifacts/nio-socket-options-build-v1.json and
artifacts/nio-socket-options-reference-v1.json. The real C functions execute
with host JNI FileDescriptor fields and injected OS calls, passing255 checks:
integer/byte/linger conversions, errno/exception propagation, BSD buffer bounds,
reuseaddr/reuseport ordering, prerequisite failures and guarded helper values.
Successful JNI gets assume the operating system's normal full-width output
contract. IP/multicast conversion reference checks are not target IP evidence.

The SDK does not provide sys/sysctl.h/KIPC_MAXSOCKBUF. The conditional header
include leaves the unmodified upstream BSD fallback active: buffer hints capped
at64KiB and receive floor1024. Earlier build failures were missing optional
sysctl and an unnecessary IOStatus include; separate failed runs and recipes
remain preserved. No dependency source was modified.

artifacts/hotspot-nio-options-v1.json records a strict current-runtime link:
4415 prior registry rows preserved,2 added (4417 total). The option archive is
added alongside the unchanged TCP archive. VM/image/11 firmware modules remain.
No target socket-option execution or complete networking claim follows.

## Java workload and wrapper

native/nio-options-probe-v1/OptionsRuntimeProbe.java opens two cycles of
unconnected IPv4 client/server sockets. It checks the real provider by default,
supported options, TCP_NODELAY, keepalive, reuseaddr, send/receive buffer values,
enabled/disabled linger, invalid/null/unsupported arguments and closed-channel
cleanup. There are41 assertions, no DNS, external connection or physical input.
The existing32-check TCP and40-check selector workloads will remain separate.

Selected Java recipes: build-v2.py and test-session-v2.py in that folder.
Reports: artifacts/nio-options-java-probe-v2.json and
artifacts/nio-options-java-session-reference-v2.json. Host socket implementations
verify fixture logic with only the target-provider assertion disabled. Four
actual JNI-wrapper cases cover success, wrong count, thrown exception and
missing class, with balanced frames and duplicate invocation rejection.

V1 Java reports are retained but superseded: their copied metadata incorrectly
said hostLoopbackUsed=true even though the fixture uses unconnected sockets.
V2 explicitly records hostSocketsUsed=true/hostLoopbackUsed=false. This is a
scope correction in a new report, not a new or relabeled target result.

No keyboard/mouse exercise is needed for the eventual automatic candidate.
Native Play remains locked pending actual Minecraft/world/Fabric and the
remaining native launcher/authentication/runtime/performance/release work.
