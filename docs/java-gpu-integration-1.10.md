# Java/LWJGL native GPU integration candidate

GPU1.09 has two retrieved, package-associated native OpenGL successes. The
native Orbis EGL/Zink context reports Liverpool RADV and passes the exercised
GLSL150 shaders, indexed geometry, changing texture/depth patterns, GPU fences,
readback guards and cleanup. This is the hardware basis for Java integration,
not a conformance or Minecraft performance claim.

GPU1.10 combines this backend with the real embedded Java17 Zero runtime and
the actual existing LWJGL3.3.1 Java GL511 test. Its six JNI context/provider
bindings now use EGL rather than OSMesa; native GL addresses are returned from
the real EGL provider. The4050-entry built-in JNI registry and602 native Vulkan
dispatch implementations are retained and independently checked in the final
executable. No duplicate-definition suppression or successful-result stub is
introduced.

The Java GL session creates and joins its own worker before DestroyJavaVM, with
an8MiB Java stack and the existing8MiB native worker. JVM initialization owns
signals. Sequential EGL cleanup preserves ownership on any failure and blocks
another context until successful release. The PC reference tests the actual
adapter with typed EGL/JNI responses, including failed creation, each cleanup
step, retry, invalid handles, overridden/software contexts and bounded function
lookup. Its102 passing checks establish ownership behavior under those supplied
responses, not real console graphics.

The package includes the seven exact verified runtime fixtures and complete
pinned public JVM/LWJGL/libffi/zlib source bundles, the frozen private source
overlays and the previously retained native Mesa source/notices bundle. Static
SELF/OELF/TLS, import/NID and package cryptographic/extraction checks are separate
from console evidence. Historical build recipe divergence remains documented.

The1.10 receiver rejects malformed types/identities, incomplete Java/JNI/GL
results and failed destruction. Actual GNM forwarding must occur within Java's
GL render interval, independently of the earlier native scenes. The full
delivered package is frozen and read back over FTP before the user manually
installs and runs it. No console remote control is used.

Console Java/GPU integration remains pending. Next are actual GPU frame
presentation, GLFW/window handoff, embedded audio validation, Minecraft vanilla
startup/world/save tests, Fabric/controller compatibility, authentication,
installation/profile/mod services and sustained performance. The target stays
base PS4 FW11.00 / Minecraft1.20.1 / Fabric / Java17. Native Play remains locked.
