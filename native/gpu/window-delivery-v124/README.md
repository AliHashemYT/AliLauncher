# GPU Probe1.24 — GPU and input lifecycle integration

Preserve the verified1.23 Java17Zero/LWJGL GPU, PNG/font, OpenAL and security configuration. Replace the GLFW backend with input-enabled native EGL routing and configure ordinary PS4 Pad/Keyboard/Mouse services before VM startup. Keep4273 JNI bindings and every Java fixture unchanged. Input opens on the GLFW thread and closes after window/callback termination. Failed handle closure quarantines reinitialization. Rendering never uses the legacy OSMesa input presentation hook.

Local tests execute actual upstream GLFW with supplied EGL/input, repeated sessions, releases, partial opens and close failure. The production Orbis factory has16 supplied firmware cases/360 checks and native compilation. These establish local behavior, not new hardware input events. Diagnostics1.38 physical input evidence remains separate; no repeat user exercise is required.

The collector retains all1.23 GPU/STB/audio requirements and additionally requires matching device open/close counts, successful initialization, actual polling counters and no live handles. Any failure stays explicit. Console result pending. Native Play remains locked; no Minecraft/performance claim.
