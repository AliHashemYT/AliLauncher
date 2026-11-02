# Port Check0.12 — physical PS4 result

AliLauncher — created and maintained by AliHashemYT.

User observed colors followed by PS4 Home. The bounded FTP collector and strict
combined validator independently passed run3027715842, SDL child7425321923,
build `alilauncher-java25-lwjgl-fa4a03f7457e452d`. Collection had no errors.
The raw logs and receipt snapshots are retained locally, outside Git; sanitized
result and raw-log hashes are in [evidence/port-check-0.12.json](evidence/port-check-0.12.json).

| Check | Physical PS4 evidence |
|---|---|
| Actual Java25 startup/JNI | CreateJavaVM returned0; major69 probe ran; original NIO image/output checks passed |
| C1 execution | Required compiled-method flags31 and checksum620003808096 |
| Threads/exceptions/GC | Selected platform-worker, arithmetic exception and16MiB live-data GC probe completed, phase105 |
| LWJGL3.4.3 JNI/libffi3.8 | Real memory1000round-trips, callback and call-plan execution marker, phase307 |
| SDL | Java-created1280x720 SDL3 window; native SDL initialization passed |
| Java Vulkan bootstrap | Actual instance creation and AMD Liverpool enumeration completed |
| Presentation | Native helper presented717 frames, all717 acknowledged;1280x720,pitch1280,4buffers |
| Graphics errors | Pending flips, present errors, registration failures and last error all0 |
| Shutdown | Native graphics cleanup1, DestroyJavaVM0, worker join0, shell exit request0; user confirmed Home |
| Whole run |15.896861seconds through summary; shell exit request at15.909751seconds |
| Fault observations |2 managed signal entries;0 fatal/unrecognized/abort/explicit-exit observations |

The optional native canonicalizer resolver still reports code2/ENOENT,
moduleId−1, adapterCode2 and zero native canonicalizer calls. Checked fallback
canonicalization and the real image/probe file operations succeeded. Complete
native canonicalizer resolution is not claimed.

Not demonstrated: a Java-owned Vulkan draw loop, shader compilation integration,
all Java25 modules/networking/crypto/FFM, SDL input/audio/resize, Minecraft26.3's
actual title or world, or gameplay performance. The colored native diagnostic
is not a Minecraft FPS benchmark. These are separate remaining gates.
