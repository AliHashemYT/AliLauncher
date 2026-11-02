# Verified native GPU window and Java GPU session

GPU Probe 1.16 passed on the base PS4 running firmware 11.00. Console run
`2359124` is associated with build `7f087b35-d2d2-4aa8-b1dc-92df2ac54326`
and the delivered package SHA-256
`e81e794e5047f2ce8e12c3129adb4235c0dcfdb8622b088bbc02bbba864d0e93`.
The user saw four changing quadrant patterns and reported a normal return home.

The retrieved, identity-checked summary and trace establish:

- A native 1280x720 core OpenGL window using the Liverpool RADV/Zink GPU path.
- Four shader-rendered patterns with matching guarded framebuffer samples.
- Four actual VideoOut submissions, four matching acknowledgments, no pending
  flips, one successful buffer registration and one matched handle open/close.
- Successful native context/surface cleanup and restoration of signal ownership
  before starting Java.
- The embedded Java17 Zero runtime and genuine LWJGL3.3.1 GL fixture returning
  `511`, followed by successful JVM destruction, worker join and exit request.

The native window renders before the Java offscreen fixture. This result does
not establish Java GLFW window handoff, Java input together with that window,
Minecraft startup, world loading, Fabric, shader packs, a JIT, sustained frame
rate or full OpenGL conformance. The driver reports OpenGL4.6 core; the measured
scope is the specific core3.2/GLSL150 correctness fixture.

Machine-readable evidence is in
`artifacts/gpu-window-console-1.16-success.json` and the capability snapshot
`artifacts/launcher-progress-gpu-window-1.16-success.json`. Raw records and the
receipt are retained under the corresponding dated directory in
`D:/PS4-Java-Builds/gpu-window-console-1.16/`. The original package, source,
input preservation index and full-file FTP readback remain unchanged.

The next candidate tests creation and presentation through the genuine GLFW
window API while preserving the working Java offscreen fixture. Native Play
remains locked. The target is still Minecraft1.20.1/Fabric on the base PS4.
