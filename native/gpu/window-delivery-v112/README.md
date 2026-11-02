# GPU 1.12 window isolation delivery

GPU1.10 has three retrieved Java/LWJGL GPU successes. GPU1.11 completed Java
rendering and shutdown, then crashed in native window setup without an exact
fault address. This candidate moves the window test before JVM startup, adds
finer call markers and enables owned native fault capture for that phase.
It exactly restores prior signal actions before starting the unchanged Java
fixture. A restoration failure prevents JVM startup.

The native1280×720 EGL window draws four rotating color-quadrant patterns.
Real framebuffer samples, GPU fences, VideoOut submissions, acknowledged flip
IDs and cleanup are required. A normal return home alone does not prove them.
The Java offscreen test follows the window test. This is not Java GLFW window
handoff or Minecraft gameplay.

The checked package includes public dependency sources, licenses, private
overlays and exact build receipts. Delivery freezes its inputs, refuses an
existing remote target and verifies the full uploaded file by readback.
Installation and launch remain manual. No console input is automated.

```powershell
python native/gpu/window-delivery-v112/package.py
python native/gpu/window-delivery-v112/stage.py --upload --host 192.168.1.18 --port 2121
python native/gpu/window-delivery-v112/record.py --host 192.168.1.18 --run N --normal-exit-confirmed
```

Install `/data/pkg/PS4-Java-GPU-Probe-1.12.pkg` and launch once. If successful,
four changing quadrants precede the Java offscreen black interval and automatic
return home. Report patterns and exit, or the crash. Leave FTP enabled; no
keyboard/mouse exercise is needed. Native Play remains locked.
