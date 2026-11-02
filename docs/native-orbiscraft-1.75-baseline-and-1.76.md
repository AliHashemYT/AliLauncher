# OrbisCraft 1.75 FINAL evidence and 1.76 candidate

The physical baseline is **1.75 FINAL**, PSJV00003, build
`b0f1b22b-0672-4699-96d8-f27526fca4dc`, package SHA256
`d1873ec99035aab6a7769fac061172b1482f023febfc81211dd3e534d535c4c0`.
The user confirmed native Minecraft Java 1.20.1 gameplay, audible Minecraft
audio, the F7 overlay, and a Windows client joining a PS4-hosted LAN world.
Preserve that milestone. Fancy graphics, controls, original game/assets, worlds,
all 568 C1 VM archive members, the OpenAL archive and LAN JNI implementations
are retained. No Fabric/launcher rewrite, system DNS or firmware change.

## Preserved evidence

`artifacts/minecraft-c1-1.75-outcome-v1.json` binds raw logs and the final package.
Only **one final-version session remained on FTP**, run `1842541`; it contains
about 34 minutes of measurements and both LAN connections and resolution
attempts. Do not invent additional run IDs. The aggregate collector inventories
all available trace files before collecting each separately. Additional profile
log-directory/config retrieval found only the options file; this is recorded in
`minecraft-c1-1.75-history-v1.json`. Save backup `minecraft-c1-1.75-preserved-v1.json`
contains 60 files, about 47.5 MB, including all three dimensions, player data,
options and available crash reports. FTP copies are individually size/MDTM
stable, not an atomic cross-file snapshot. No console save was written by these
tools. The kernel ring capture is separate and may contain unrelated events.

UTC events from the original game log:

| Event | Time |
| --- | --- |
| Integrated-server startup | 13:14:05 |
| Spawn preparation starts | 13:14:21 |
| Original spawn preparation elapsed | 34,520 ms at 13:14:55 |
| Local player joins | 13:14:56 |
| LAN publication | 13:19:34, port 59720 |
| First remote join/disconnect | 13:29:14 |
| Second remote join | 13:30:51 |
| Remote chat/command acknowledged | 13:31:11 |
| Remote disconnect | 13:33:45 |
| Normal server shutdown/saving | 13:45:02 |
| All dimensions saved | 13:45:06 |
| Original Minecraft stopping, JVM exit code 0, shell exit | 13:45:11 |

There were DNS failures for external authentication/profile services. They did
not prevent this demonstrated LAN session. No DNS, entitlement, authentication
or HTTPS certificate checks are bypassed by this candidate.

## Black screen diagnosis and candidate repair

At 720p the console reports **1920x1080 physical HDMI output** and a registered
**1280x720 scanout**. Lower internal rendering was already scaled to 1080p output.
Higher internal rendering is a separate, still unverified capability.

The collected trace contains 18 failed VideoOut opens with native code
`0x80290009`. The driver logged eight `VK_ERROR_INITIALIZATION_FAILED` swapchain
failures. During high-resolution intervals GLFW reported 1920x1080, but no high
resolution buffer registration was observed and the valid VideoOut handle was
lost. The 18 reported successful EGL resizes did **not** mean successful display
presentation: swapchain creation is lazy. Old Zink swapchains may remain alive
after EGL surface destruction, and their exclusive VideoOut lease was still
held when the replacement tried to open the same output. Host EGL success had
missed that actual firmware ownership boundary.

1.76 changes only `wsi_orbis.c.o` in a copy of the consumed RADV archive. Every
other member is compared in byte-identical batches. Before a replacement opens
VideoOut, the previous lease is drained and closed, under the same mutex as
presentation. Old Vulkan images remain owned by their old swapchain; retiring a
display lease does not free them. A late old swapchain destruction cannot close
the new lease. Failed drain/close retains resources and refuses another open.
Owned scanout memory is released after successful close, rather than before it.
GPU completion wait results and durations are recorded; incomplete frames are
not copied/flipped as though complete.

After higher-resolution creation, registered dimensions and at least two new
real flip acknowledgments must match. An unconfirmed transition recovers to
1280x720 after five seconds of the render/event loop. **F8** requests 720p
manually. A small pending marker survives interruption before confirmation; the
next launch uses 720p. A successful later high-resolution transition clears it.
If EGL/context creation fails before frames can run, same-process recovery may
be impossible; the marker protects the next launch. A blocked native call cannot
be forcibly repaired by the render-thread callback. Acknowledgments do not
prove correct HDMI pixels; the console test must verify the image.

`ORBIS_START_MODE` carries the strict configured initial framebuffer dimensions
into the actual GLFW creation path. Without this, `ORBIS_EGL_MODE` could be
overwritten by Minecraft's initial window arguments, silently defeating a
direct-1080p launch test. GL objects/context, vsync and relative mouse coordinates
are retained across surface changes. 720p remains the built-in default.

## Measurements and limitations

The direct-memory query reports capacity **4,831,838,208 bytes (4.5 GiB)**.
Across this run the largest free contiguous direct span fell to **831.84375 MiB**;
flexible available memory fell to **263 MiB**. These are different pools/queries,
not a total free-RAM or RSS measurement. Wrapped logical Vulkan allocations
peaked at **560.985 MiB**, with zero recorded allocation failures, unknown frees
or tracker overflow. Logical allocations do not equal total resident GPU memory.
There is no evidence of a new native OOM in this collected run, and no proof that
the requested 256 MiB extended libc arena is its actual maximum.

**Highest physically tested heap remains Xmx1536m**, with Xms128m, CPU count four,
six allowed affinity cores, one C1 compiler, 64 MiB code cache, 128 MiB metaspace
limit and 2 MiB Java stacks. 2 GiB is supported only as an explicit guarded
experimental configuration; it is **not certified safe**. Adding 512 MiB could
consume much of the observed remaining contiguous span before higher-resolution
graphics demand. No 3/4 GiB option is accepted. Default memory/CPU settings remain
unchanged for a useful comparison and preservation of graphics headroom.

The Java observer failed at 13:11:26 with the exact error:
`UnsatisfiedLinkError: int RealMinecraftStart.terminationSignal()`.
The 1.75 rebuild of the original session source accidentally registered only
`checkpoint`. This killed the observer, not the game. Consequently that run has
no reliable Java heap live/committed, GC, phase, class count, thread stack or game
C1 samples; its zero region-phase counters must not be interpreted as zero IO.
1.76 registers **both** declared session natives, restores the observer and
cooperative SIGTERM request path, and verifies actual registration/failure
handling with the consumed C++ body. The JVM archive itself is unchanged.

The 174 ten-second windows selected after local join with valid 720p output have
median 27.7735 FPS, range 13.799–60.044 and median process CPU about 2.486 cores.
They include pauses, menus, scene changes and LAN activity, so are **not** a
controlled gameplay benchmark. The user's 43.6 FPS screenshot is a real isolated
observation, not a sustained average. F3's GPU percentage is not adopted as
hardware utilization. Cumulative wrapped Vulkan fence calls took 414 ms, queue
submission CPU calls 28.65 seconds, and fsync 126 ms over this run. These
overlapping totals neither establish the true GPU wait nor isolate the slowest
frame. New WSI completion-wait timing closes an important gap. No GPU saturation
or CPU-only bottleneck is claimed.

Server-start to player join took about **51 seconds**, with 34.52 seconds of
spawn preparation. The prior 95.499-second spawn run used a different world
state/workload, so this is **not a controlled speedup**. The Play click was not
timestamped because the observer stopped. Restored phases/progress, low-rate
heap/GC/C1/thread samples and native per-phase IO counters are prerequisites for
a justified critical-path optimization. Disk saving/fsync semantics are retained.
No additional world-loading speedup is claimed for 1.76.

New native accounting tracks requested bytes at linked malloc/calloc/realloc/
memalign/free call sites in a fixed table, with peak/live, failures, overflow and
untracked frees. It is not allocator usable-size, total native RSS, internal libc
allocations, or a leak detector by itself. It never changes allocation results or
errno. Realloc accounting is serialized to prevent pointer-reuse races. A null
zero-size realloc result is conservatively retained because ownership is
allocator-dependent. The accounting table is bounded to half occupancy to avoid
unbounded probing as gameplay continues. Telemetry stays at ten-second intervals;
no per-allocation disk logging is introduced. Sparse driver/VideoOut trace events
now carry monotonic microseconds and UTC seconds. New run IDs include wall time,
and exclusive trace creation rejects accidental overwrite.

## Build, test and delivery entry points

Run from `H:\JAVA PS4` with the pinned dependencies already recorded by the
historical build receipts:

```powershell
python native/minecraft-c1-v176/wsi_build.py
python native/minecraft-c1-v176/verify_components.py
python native/minecraft-c1-v176/display_build.py
python native/minecraft-c1-v176/build.py
python native/minecraft-c1-v176/verify.py
python native/minecraft-c1-v176/package-with-runtime.py
python native/minecraft-c1-v176/stage.py
python native/minecraft-c1-v176/finalize.py
```

These scripts deliberately refuse existing output reports. Completed versions
are preserved; use additive report versions for subsequent work. Canonical
reports are `wsi-native-1.76-v2`, `minecraft-components-1.76-v3`,
`display-native-1.76-v3`, `minecraft-c1-build-1.76-v5`,
`minecraft-c1-reference-1.76-v4`, and package/delivery/handoff `1.76-v1`.
Earlier local candidates were never delivered and are superseded.

PC checks include the old production scanout code failing an exclusive-open
fixture, repaired production lifecycle passing retained-old-owner/late-destroy/
failed-close/failed-registration cases, actual GLFW direct-1080p routing,
persistent fallback and live resize/acknowledgment recovery, 1.68 million
concurrent allocation/reallocation/free cycles, actual session JNI registration
and failed-registration handling, 78 retained worker lifecycle checks, strict
runtime configuration and malformed/incorrect-identity evidence tests. Unchanged
LAN, overlay, HID and VideoOut generation checks remain hash-bound to their
previous passing reports. These are not physical-console 1080p or 2 GiB tests.

After the user's manual run, collect every session serially:

```powershell
python native/minecraft-c1-v176/collect-all-v3.py
python native/minecraft-c1-v176/collect-klog.py
```

The evidence reader accepts only the observer's exact Log4j STDOUT prefix for
structured samples, preserves strict JSON/identity checks and permits added
timestamps on terminal trace events. Skipped legacy diagnostics are never
promoted to passing suites. Physical higher-resolution image, performance,
controls, audio, LAN, saves/reloads and sustained stability still require the
user's console test. Forced PS4 termination is not equivalent to normal Quit;
SIGKILL cannot be made cooperative and no crash-free forced-close claim is made.

The package remains private development material containing legitimately local
game inputs. It is not a public redistribution package. Public release still
requires source/provenance/license work described in earlier handoffs.
