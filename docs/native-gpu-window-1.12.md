# Native GPU window isolation 1.12

GPU1.11 run1767652 completed real Java/LWJGL rendering and JVM shutdown, then
stopped after `window-egl-create-surface`. No summary or usable fault record was
retrieved. That marker does not identify the exact faulting call: later setup
calls had no intermediate markers. The original records and package are retained.

GPU1.12 tests the native EGL window before Java startup to isolate post-JVM
lifecycle effects. Native fatal capture owns the pre-JVM phase, writes a bounded
fault record, then must restore and verify the original signal actions before
Java initializes. The JVM keeps ownership of its subsequent signal setup.
Surface creation, make-current, API resolution, renderer queries and shader
setup now have separate markers. No cause or crash fix is asserted in advance.

The renderer, immutable native driver archives, genuine4050-entry JNI table,
seven runtime fixtures, four-pattern1280×720 window and real firmware observers
remain the established candidate paths. Successful presentation requires actual
VideoOut submissions and acknowledgments, pixel checks and safe cleanup.
PC checks cover owned signal restoration, actual forwarding wrappers and
malformed evidence rejection; they do not establish console presentation.

Java GPU correctness remains verified by the three1.10 console runs. Native
window presentation, Java GLFW window handoff, audible audio, Minecraft startup,
world/save/Fabric compatibility and sustained performance remain separate gates.
The target remains base PS4 firmware11.00, Minecraft1.20.1/Fabric and Java17.
Native Play remains locked.
