# Full Minecraft demo startup candidate 1.56

This candidate targets unchanged Minecraft Java 1.20.1 on a base PS4 running
firmware11.00. It has not established a PS4 title screen or gameplay result.
It retains the Java17 Zero interpreter, native Orbis Zink/EGL renderer,
LWJGL adaptations, input/audio/network adapters and all accepted154 probes.

## Accepted console baseline

GPU154 UUIDe17ab749-bd4e-4a69-b49d-ede8d1dbe478, run1704365 passes
411 selected Java assertions plus19 management assertions and the existing
GPU/window/font/input/PCM/lifecycle checks. TLS covers53 assertions in seven
scenarios: encrypted TLS1.3 HTTP exchange and mutual close; wrong hostname;
unrelated root; expired leaf; stalled-peer deadline; absent close_notify;
and response bounds. The last six are expected rejection/failure cases.
All passed. This is a loopback TEST-identity result, not external HTTPS,
approved production trust, account authentication or entropy-strength proof.
See artifacts/gpu-window-console-1.54-success.json. System DNS is unchanged.

## Actual game, not an argument-validation fixture

The original signed client is an existing legitimate local file, official
SHA1 0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838. It is unchanged and remains
outside the package at /data/ps4java/runtime-validation/minecraft-1.20.1-client.jar.
The isolated launch helper invokes net.minecraft.client.main.Main with the
built-in --demo flag, an empty token, an offline test identity, multiplayer and
chat disabled, and a1280x720 window. No authentication/ownership claim or TLS
validation bypass is introduced. Authenticated launch remains a separate gate.

The official index5 and3575 unique asset objects,43 Java artifacts, native
launch properties and initial demo options are fully staged under
/data/ps4java/minecraft-1.20.1. All3621 files /707571491 bytes were verified by
full FTP readback, plus the pre-existing client. Native launch hashes48
immutable inputs each run; user-mutable options are deliberately excluded.
The adapted LWJGL libraries replace desktop-native integrations; other desktop
native classifiers are excluded. Optional and newly exercised JNI/native
libraries are not presumed compatible merely because they are on the classpath.

The helper has reached the actual vanilla TitleScreen with no loading overlay
for25 consecutive observations on Windows, including the production C++ JNI
adapter and the original client's System.exit hook. The one-processor,
SerialGC, interpreted host run reached title in137.562 seconds. This is not
PS4/Zero speed or performance evidence. Source TextAttribute/NumericShaper
classes are added from the pinned OpenJDK tree; no host implementation classes
or new native bindings are copied into the eight-module image.

## Held155 and scoped direct-memory change

155 was compiled and packaged but deliberately not uploaded. Its1GB anonymous
heap was likely incompatible with the smaller flexible-memory pool. This was
a source-audit inference, not a measured1GB target failure. The hold receipt
artifacts/minecraft-memory-hold-1.55.json remains immutable.

156 routes only JVM reservations >=256MiB through owned CPU direct memory.
Small anonymous mappings retain their accepted behavior; malloc and GPU memory
paths are unchanged. CPU WB_ONION type0 and read/write mappings are used; no
executable Java heap or JIT is enabled. Partial releases and uncommit retain
explicit ownership, zeroing and cleanup/quarantine rules. Raw native failure
codes survive cleanup so the first allocation/map/protect error is measurable.
A separate1GB direct audit is required before VM initialization proceeds;
the established128MiB anonymous audit stays separate and unchanged.

The new VM preserves509 of510 accepted archive members. Only the startup/
platform primitives member changes. Two separate direct backend objects are
linked. Heap/RAM/metaspace/class-space policies are1024/2048/128/16MiB.
The worker deadline is900 seconds; the observer limit is780 seconds.

Host checks passed101 core ownership/page/failure checks,29 production-glue
checks,82 exact startup-gate checks and273 console-reader schema/rejection
checks. The actual final Orbis ELF is checked for the new call routes and its
strong durable trace callback. These are host/static proofs, not Orbis API
execution. The existing full game JNI observation policy retains1000046
injected checks and100000 concurrent observations.

## Evidence and shutdown semantics

The game starts only after all preserved tests pass. Startup emits durable
ordered stages, class-loading logs, the real Minecraft log, and scoped heap
statistics. An actual title result requires the real game's render loop,
TitleScreen with no overlay, actual VideoOut submits/acknowledgments and window
closure, all prior tests, an empty fault record, and the normal shell-exit trace.
A returned-home outcome alone is never a title-screen result.

Original Minecraft calls System.exit. Its JNI exit hook records
v156-N-minecraft-exit.json and requests a clean shell exit. It explicitly does
not claim worker join or a returned DestroyJavaVM when those did not occur.
A live JVM heap at that point remains process-owned; its later OS teardown is
not reported as an observed allocator release. The earlier direct audit must
already have released its physical reservation without quarantine.

No world, Fabric, controller-mod gameplay, JIT, shader-pack compatibility,
OpenGL conformance or usable performance result is claimed. Native Play stays
locked until verified game execution gates are met. Existing private-source /
public-binary redistribution qualifications are unchanged; game content is not
in the PKG/source overlay and no GitHub publication is performed.

## Reproduction and continuation

Do not rerun completed builders or mutate completed reports/sources. New
corrections use new revision scripts and output directories. Main receipts:

- artifacts/minecraft-real-launch-reference-v4.json
- artifacts/minecraft-real-native-session-reference-v1.json
- artifacts/minecraft-interpreter-startup-host-v1.json
- artifacts/minecraft-launch-content-delivery-v1.json
- artifacts/java-minecraft-text-image-v2.json
- artifacts/hotspot-game-direct-v1.json
- artifacts/minecraft-direct-heap-reference-v1.json
- artifacts/minecraft-direct-glue-reference-v1.json
- artifacts/minecraft-direct-vm-policy-reference-v1.json
- artifacts/minecraft-linked-session-1.56.json
- artifacts/minecraft-console-reader-reference-1.56.json
- artifacts/gpu-java-window-build-1.56.json

The latest delivery receipt, when present, binds the exact PKG and immutable
source/evidence copies. The receiver is native/gpu/window-delivery-v156/record.py.
Read actual logs before accepting results. Do not require another physical
keyboard/mouse exercise, control the console, change firmware/accounts/system
DNS, overwrite game options, or reupload the verified content without cause.
