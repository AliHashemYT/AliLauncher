# Native GPU OpenGL candidate delivery

This delivers the separate `PS4 Java GPU Probe` version **1.09** (`PSJV00003`).
It retains the Minecraft **1.20.1 / Fabric / Java 17** target. It is a native
OpenGL correctness experiment, not a Minecraft launcher or a performance test.

The candidate uses the pinned Orbis EGL platform, Zink and native Liverpool
RADV archives. Before OpenGL, it repeats the source-built native Vulkan
readback gate that passed in GPU1.07. The application requests a 640×360
OpenGL3.2 core pbuffer, compiles GLSL150 shaders, draws indexed textured scenes
into an RGBA8/depth framebuffer, and checks two distinct four-pixel patterns
with canaries and fences. Software and version-override routes are rejected.

The GNM provider, submission wrappers and fatal context decoder are unchanged
GPU1.07 objects. The fatal callback intentionally retains its **1.07** format
version; its build/run identity belongs to this new application and the
receiver checks that explicit distinction. Sources and archives are bound by
hashes. Historical driver-build recipe divergence is retained, so these
receipts do not claim a fully reproduced original driver build.

Run from the workspace with Python:

```powershell
python native/gpu/egl-v109/build.py
python native/gpu/egl-delivery-v109/package.py
python native/gpu/egl-delivery-v109/schema-reference.py
python native/gpu/egl-delivery-v109/stage.py --validate-only
python native/gpu/egl-delivery-v109/stage.py --upload --host 192.168.1.18 --port 2121
```

The final command freezes the inputs, refuses an existing remote filename,
uploads only `/data/pkg/PS4-Java-GPU-Probe-1.09.pkg`, then reads the entire file
back and compares its length/hash. It never installs, launches, deletes or
controls the console. The user installs and launches the package manually.

The application runs offscreen and requests return home automatically. A
normal return alone is not a graphics pass: the receiver must find a new,
matching run, genuine native precheck/submission traces, a real core context,
expected texture/depth readbacks, intact guards, cleanup and joined worker.
An explicit failure remains a diagnostic result.

Read the exact saved run after the user test:

```powershell
python native/gpu/egl-delivery-v109/record.py --host 192.168.1.18 --port 2121 --run RUN_ID --normal-exit-confirmed
```

Even a successful sample does not establish full OpenGL conformance, display
presentation, Java GPU integration, Minecraft compatibility, shader-pack
support or playable frame rate. Native Play remains locked.
