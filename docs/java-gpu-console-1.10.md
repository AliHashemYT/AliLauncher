# Verified Java/LWJGL native GPU milestone

Runs1735939,1736266 and2310011 all passed GPU1.10. Each completed the native
RADV/Orbis EGL prechecks and the real Java17 Zero/LWJGL3.3.1 GL511 session.
Actual GNM submissions occurred inside Java's render-call interval, separately
from the preceding native scene submissions. The joined Java worker released
its GL/JNI state, local frames were popped, DestroyJavaVM returned0 and the
native worker requested shell exit successfully.

The user confirmed return home after approximately10–12 seconds of black. This
version renders offscreen, so a black display was expected. That user report is
recorded for the version; separate physical observation of every retrieved run
is not claimed.

`artifacts/gpu-java-console-1.10-success.json` binds all three raw receipts to
the frozen delivered package. `artifacts/launcher-progress-java-gpu-1.10-success.json`
records the completed Java GPU gate while keeping presentation, game startup,
world/save/Fabric compatibility, audio/audibility, JIT and performance gates
distinct. A reported OpenGL4.6 profile is not a conformance certificate.

The next window candidate preserves this Java offscreen session and adds a
native EGL/WSI presentation test. Completing a native presentation test will
still leave Java GLFW/window handoff and actual Minecraft execution to verify.
