# Bounded asynchronous VideoOut observation 1.16

Version 1.15 runs 1822534 and 1856837 opened VideoOut, registered four
scanout buffers and rendered the first native GPU quadrant frame correctly.
The driver logged a successful flip, and the user saw quadrants and a quick
return home. The runtime summary rejected the attempt with EPROTO (92):
it observed zero submissions immediately after EGL swap returned. The native
presentation worker can finish its actual VideoOut submission after that
point. Java was gated and did not start; full presentation and cleanup were
not established. Original package and raw records remain preserved.

Candidate 1.16 keeps the checked explicit VideoOut service load from 1.15.
Its observer now waits for the actual submission and exact flip acknowledgment
within one two-second budget. It does not query status until a real successful
submission has been observed. Failed calls, wrong handles, duplicate or stale
IDs, missing submission, pending flips, corrupt status output and timeouts
remain errors. An unfinished flip retains ownership for process shutdown.
No driver archive, rendering sequence, native API argument or Java fixture is
changed. All four frames and clean resource teardown are still required.

The PC reference exercises the actual observer with a real second thread that
submits only after waiting has begun. It also checks an absent submission,
a late failed submission, a still-pending flip and a stale acknowledgment.
Current source/ELF bindings, service initialization, dispatch interception,
signal restoration and malformed-result checks remain required. Unchanged WSI
guard/dispatch reference tests are reused only for identical source text.

Install `/data/pkg/PS4-Java-GPU-Probe-1.16.pkg` and launch once manually.
The intended result is four changing color-quadrant patterns, then the Java
offscreen interval and automatic return home. Keep FTP enabled for evidence.
No keyboard or mouse exercise or console input automation is required.

Native Java 17/LWJGL offscreen GPU rendering remains verified by 1.10. Full
native window presentation, Java GLFW handoff, Java/OpenAL audibility,
Minecraft/Fabric gameplay, shaders and sustained performance remain pending.
The user confirmed one startup beep in Diagnostics 1.41, a version-level report.
The target remains base PS4 firmware 11.00 / Minecraft 1.20.1 / Fabric; Native
Play stays locked. Source provenance retains the existing historical builder
divergence qualification; a reproducible clean rebuild is not claimed.

```powershell
python native/gpu/window-delivery-v116/package.py
python native/gpu/window-delivery-v116/stage.py --upload --host 192.168.1.18 --port 2121
python native/gpu/window-delivery-v116/record.py --host 192.168.1.18 --run N --normal-exit-confirmed
```
