# Native GPU bring-up evidence

The target remains base PS4 firmware 11.00, Minecraft 1.20.1/Fabric and Java 17.
The working Diagnostics 1.41 Java/softpipe application is preserved. GPU tests
use the separate `PSJV00003` application.

GPU 1.00's verified package was manually launched and crashed. FTP retrieved
the fresh `run-1576926.json`, containing only the flushed startup record.
This establishes main-entry progress, but neither the first Vulkan call nor
GPU initialization. The evidence is retained in
`artifacts/gpu-console-1.00-startup-only.json` and the D: console-evidence folder.

The compiled 1.00 probe reserves 137,096 bytes on its stack before its first
call. A 512-entry extension-property array accounts for most of that space.
The main thread's actual stack size was not recorded; stack exhaustion is a
concrete hypothesis, not an established crash cause.

GPU 1.01 moves this scratch space to checked heap allocation. Its compiler
reports a 4,024-byte probe frame and a 1,048-byte main frame. It requests an
8 MiB worker stack, measures the received stack, and refuses the driver call
when the query fails or the size is insufficient. Main reads worker results
only after completion and join; a timeout retains process-owned storage.

The new probe saves a build/run identity, stack observations and durable
markers before/after instance creation, enumeration, device creation,
pipeline creation, submission, fence wait and readback. It keeps a separate
trace when a call crashes before the summary is written. The original native
driver archives, Vulkan loader and CRT remain unchanged.

Static validation covers 334 package inputs, 117 extracted payloads,
SELF/OELF/TLS/lifecycle structure and 143 public SDK import mappings. Eighteen
PC rejection checks retain the CPU/desktop/software-device policy; 61 schema
checks reject malformed identities, types and unsupported capability claims.
These checks establish no new console GPU result.

The full source-build provenance remains explicitly partial because the
historical driver builder changed after its recorded compilation. Source
archives, before/after patches, actual strict-link inputs, license notices and
the exact executable remain hash-bound. The new probe's build identity is
`e6dc7ae6-4c40-4b3b-8bd0-1ac98043b021`.

Successful offscreen Vulkan draw/readback would still leave television
presentation, a genuine Zink/EGL OpenGL context, Java integration and sustained
Minecraft/Fabric gameplay to verify. Native Play remains locked.

## Actual 1.01 and 1.02 console observations

1.01 measured a 2 MiB main stack and the requested 8 MiB worker stack.
Instance, physical-device, device and graphics-pipeline calls returned success.
Its last durable marker is `before-vkQueueSubmit`; submission, completion and
pixel readback are unverified. The original stack reservation is therefore
not an established explanation for these crashes.

Both retrieved 1.02 runs (`1539682`, `1897567`) stop at that same marker.
The checked fault-action installation returned zero, but both preopened fault
files remained empty. No fault PC is available to resolve. The six optional
register-debug flags were absent in both runs. Evidence is retained in
`artifacts/gpu-console-1.02-crashes.json` and its bound console receipts.

1.03 captures the existing Mesa stderr diagnostics to a separate run-specific
file before driver initialization and enables the driver's first-submission
stage trace. Link-time wrappers add durable entry/return markers around the
real `sceGnmFlushGarlic` and `sceGnmSubmitCommandBuffers` calls. They forward
the original pointers, count and signed return value exactly; four PC cases
check this behavior with injected endpoints. The driver archive remains
unchanged. This is improved observation, not an established GPU fix.

The new package validates 354 inputs, 125 payloads and 145 import mappings.
No GPU rendering or performance claim follows from compilation or packaging.

1.03's actual run `1538908` stopped at `driver-log-configured`, code 5.
Its `freopen(stderr)` setup failed before fault installation or any GPU call.
This regression is separate from the 1.01/1.02 submission crashes. 1.04 opens
an owned FILE directly and wraps Mesa's external logging calls with a copied
argument list. It never closes or replaces standard streams. Mesa's original
logging path receives the unchanged arguments; its unowned output sink is
disabled for this process. The owned capture is bounded to 1 MiB, with bounded
lines and an exact build/run header. The real submission calls remain intact.

1.04's run `1945060` captured the complete first-submission preparation: chunk
decoding, resolved waits, flattening three command chunks to 551 dwords, and
built fence packets. The durable wrapper marker then enters
`sceGnmFlushGarlic`, with no return marker. `sceGnmSubmitCommandBuffers` was
not observed. Its fault file remains empty. This locates a narrower call
boundary, not a fault PC or an established cache/driver cause.

1.05 explicitly loads the existing system GNM module and resolves the two
submission entry points through libkernel. Both pointers must lie in an
executable mapped range before the worker starts. A failed load, start,
lookup, null pointer or mapping validation produces its own code and shell
exit request instead of calling the entry. The module remains loaded until
process exit. Fourteen injected PC cases cover resolution failures, exact
forwarding and copied logging arguments; no real firmware execution is
claimed by those tests. The original driver archive still remains untouched.

## GPU 1.05 result and 1.06 correction

Both 1.05 runs (`1600592`, `1961319`) report `0x80020002` from the attempted
`/system/common/lib/libSceGnmDriver.sprx` load, followed by a shell-exit request.
The user reported a crash; no GPU worker or submission was attempted. This
path/exit failure is distinct from 1.04's cache-flush boundary.

1.06 borrows a unique named GNM module already loaded in the process. It uses
the public element-count module enumeration API with bounded arrays, count
sentinels and canaries. It accepts the previously established module-info
returned size of either zero or 352, validates names and segment ranges, and
requires both entry points inside that same module and executable mappings.
Missing or ambiguous pairs are rejected before publishing callable pointers.
No filesystem module path, guessed GNM module ID or cross-module fallback is
used. This follows the public loaded-module approach described by
[OpenGNM](https://ps4-opengnm.github.io/opengnm/backends/) and the capacity
convention in [flatz's module helper](https://github.com/flatz/ps4_remote_pkg_installer/blob/master/module.c).

The SystemService module is explicitly initialized using the same call as
the console-tested Diagnostics exit helper. A returned or unavailable exit
request is logged and leaves the process alive for manual closure; it never
falls through the CRT exit path. The native import audit now covers five
public SDK libraries, including Sysmodule. Relevant public SDK headers are
preserved alongside the candidate source.

53 injected reference scenarios (13,148 assertions) cover module/data failure
paths, containment, ambiguity, copied logging arguments and exact submission
forwarding. The tests do not execute firmware or establish a GPU draw.

Both actual 1.06 runs (`1527422`, `1576404`) initialized SystemService, listed
eight modules with intact canaries, and validated every returned module view.
None matched the bounded GNM name check. The resolver returned ENOENT (2)
before the GPU worker started, and the user confirmed immediate normal return
home. Evidence is in `artifacts/gpu-console-1.06-preflight-exit.json`.

1.07 adds the sandbox-relative firmware module load route documented by
flatz's public helper. It is attempted only after complete enumeration finds
no named GNM module. The sandbox word is bounded and restricted to safe path
characters, never logged; an unknown or malformed module identity blocks
fallback. A successful load must be followed by fresh enumeration and the
same name, segment, canary, unique-provider and executable-mapping checks.
No firmware module is copied or redistributed. Three submission entry points
are resolved from that provider: cache flush, command submission and the
post-submission availability query. Their original arguments and return codes
are retained. 78 injected scenarios / 22,840 assertions cover these paths.

## Verified 1.07 offscreen GPU draw

Both retrieved runs (`1532867`, `1566167`) successfully loaded and validated
GNM, created the native RADV device/pipeline, invoked the real cache flush and
command submission, and received availability 1. Fence waits completed. Each
64x64 image readback matched the four expected red pixels, with joined worker
and complete cleanup. The user reported a normal return home. Exact traces,
summaries, driver logs, package and delivery bindings are preserved in
`artifacts/gpu-console-1.07-success.json` and its D: evidence directories.

This establishes native offscreen Vulkan GPU drawing on the user's console.
It does not establish television presentation, Zink/EGL OpenGL context or
rendering, Java GPU integration, Minecraft/Fabric compatibility or frame rate.
Native Play remains locked. The next gate is genuine GPU-backed OpenGL with
shader, texture, depth and framebuffer readback validation.
