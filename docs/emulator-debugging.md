# PS4 emulator debugging

This workspace uses official **shadPS4 0.19.0** on Windows to debug its own OpenOrbis homebrew. It reduces console test cycles. It does not reproduce firmware 11.00, GoldHEN mount visibility, real USB attachment, or base-PS4 performance. Java, Mesa and LWJGL ports remain unfinished.

The [official Windows release](https://github.com/shadps4-emu/shadPS4/releases/tag/v.0.19.0) is pinned by the GitHub release asset SHA256 `b9600602a809b7cb4aaf29cbeb0917d32caecf27bc5a9232df76200fbf80c017`. The bootstrap verifies it before extraction into `.deps/shadps4-0.19.0`. These tests run the project's own executables without firmware dumps or third-party game files.

From PowerShell 7 in this workspace:

```powershell
./scripts/bootstrap-emulator.ps1
./scripts/test-ps4-emulator.ps1 -Probe boot
./scripts/test-ps4-emulator.ps1 -Probe diagnostic
./scripts/test-ps4-emulator.ps1 -Probe diagnostic -Usb absent
./scripts/test-ps4-emulator.ps1 -Probe diagnostic -Usb unmarked
./scripts/test-ps4-emulator.ps1 -RuntimeDependencies
```

Each run creates its own portable user configuration, data directory, home directories and USB fixture under `build/emulator/`. Real `I:\` is never mounted into the emulator. Default users are prepared to avoid the emulator's first-run migration dialog. The harness uses its documented IPC RUN/START/STOP protocol; it records logs and asserts outcomes before reporting success. A hung process is stopped after a bounded wait. The GPU renders through Vulkan; these are not headless graphics mocks.

Smoke executables use the opt-in compile flag `PS4JAVA_EMULATOR_SMOKE`. They synthesize an export action on frame 30 and an exit action on frame 120, using the same functions as Square and Circle. This tests those paths without claiming a physical controller was operated. Only the diagnostic smoke build skips the two probes below. `build-ps4.ps1 -EmulatorSmoke` requires Windows `-NoPackage`, preventing delivery of this test mode as a console PKG. Default builds retain the hardware probes and have no automatic actions. `-Production` runs the existing normal executable with no test flag; Diagnostics currently aborts on emulator networking in that mode.

## Recorded results

Historical foundation runs under `artifacts/emulator-evidence/`,
`artifacts/emulator-evidence-1.04/` and `artifacts/emulator-evidence-1.06/`
record passing scenarios within their supported scope. The current consolidated
`artifacts/emulator-report.json` describes the latest 1.07 dependency run.

- Boot Control presents its first frame and calls the shell exit service; the emulator closes with code zero.
- Diagnostics reaches the dashboard; display, emulated pad, storage, heap, thread join and clocks report zero. The marked USB fixture receives its log and a capability report matching the local report. Automatic shell exit closes the emulator.
- With no USB mount, export fails and the fixture remains untouched. The app still requests exit successfully.
- With a mounted but unmarked USB fixture, export fails and no files are created on that fixture. The app still requests exit successfully.

These runs do not validate real controller mappings, PS4 package installation, Java/OpenGL/audio/gameplay or sustained performance. Logs show some emulated platform services are stubs.

## Observed emulator gaps

Unmodified loopback testing aborts inside shadPS4: its log identifies an unresolved `getsockname` stub that returns zero, followed by an unreachable network error case. The executable-mapping probe separately aborts in the Windows virtual-memory backend when requesting RX protection. Both probes passed on the user's PS4 1.02 test. The smoke build records both as **unavailable / ENOSYS**, with explicit log reasons. Their original crash logs are preserved under `emulator-evidence/network-abort/` and `emulator-evidence/rx-protection-abort/`. Skipping these emulator gaps enables later export/exit tests; it does not make those probes pass.

The system-service exit implementation logs that the `exit` target closes the emulator. The user subsequently confirmed Circle works on console version 1.03. Its USB page reports sandbox state 1 and ENOENT for every global `/mnt/usbX` directory. Version 1.04 adds the `/usbX` paths used by sandboxed homebrew. Emulator mounting validates both path choices and export logic; console evidence is still required to establish real USB visibility.

## Version 1.04 USB namespace regression

Six additional cases passed with the same documented probe exclusions. Their
logs and assertions are in `artifacts/emulator-evidence-1.04/`. Reproduce them with:

```powershell
./scripts/test-ps4-emulator.ps1 -Probe diagnostic -MountLayout sandbox
./scripts/test-ps4-emulator.ps1 -Probe diagnostic -MountLayout global
./scripts/test-ps4-emulator.ps1 -Probe diagnostic -MountLayout sandbox -UsbSlot 7
./scripts/test-ps4-emulator.ps1 -Probe diagnostic -MountLayout sandbox -Usb absent
./scripts/test-ps4-emulator.ps1 -Probe diagnostic -MountLayout sandbox -Usb unmarked
./scripts/test-ps4-emulator.ps1 -Probe boot -MountLayout sandbox
```

Upstream references: [debugging guide](https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/documents/Debugging/Debugging.md), [CLI mount options](https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/main.cpp), [IPC protocol](https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/core/ipc/ipc.cpp).

## Version 1.06 startup checks

The real 1.05 console crashed during VideoOut startup despite passing these
emulator scenarios. The emulator's Sysmodule implementation cannot establish
native service-loader behavior. Version 1.06 checks additionally assert that
VideoOut, User Service and Pad load successfully before the first display API,
and that the capability report's version/run match its startup log. Diagnostic
and Boot Control marked sandbox USB checks passed, including actual first-frame
presentation, diagnostic export and shell-requested emulator exit. The two
unsupported emulator probes remain explicitly unavailable. Evidence is preserved
under `artifacts/emulator-evidence-1.06/`. A separate matching 1.06 console run
then established dashboard startup, all eight foundation passes and USB export;
see `artifacts/console-launch-1.06.json`. The emulator did not establish those
hardware results.

## Version 1.07 compiled dependency execution

The runtime dependency smoke build links the PS4-target libffi 3.4.8, zlib 1.3.2
and OpenJDK fdlibm archives used by the production diagnostic. Reproduce it with
`./scripts/test-ps4-emulator.ps1 -RuntimeDependencies`. The marked USB test passed
all nine real libffi call cases, compression/decompression and corruption checks,
and native OpenJDK math checks. The capability report records these probes
separately; libffi closure execution remains unavailable. The run presented the
dashboard, exported matching capabilities and closed with emulator exit code zero.

Results are under `artifacts/emulator-evidence-1.07/` and in the current
`artifacts/emulator-report.json`. Loopback networking and executable mapping
remain explicit emulator exclusions. Diagnostics 1.07 is staged for hardware
testing, but no matching console run has been recorded yet. These dependency
calls do not start a JVM or establish JNI, OpenGL, audio or Minecraft readiness.

## Version 1.08 target graphics and synchronization

`./scripts/test-ps4-emulator.ps1 -MesaProbe -Usb marked -MountLayout sandbox -Seconds 30`
passed against the actual Orbis Mesa 25.0.7/softpipe library. It reported a real
OpenGL 3.3 core context, GLSL 150 shaders, texture pixel checks, depth rejection,
FBO completeness and blit/readback with no GL error. The exported 640×360 PPM
contains the rendered triangle. Eight native synchronization/stack/TLS cases
passed with intact pointer-storage canaries, alongside all nine libffi cases,
zlib compression and OpenJDK math. USB export and shell-requested exit completed
with emulator exit code zero. Networking and executable mapping retain their
two documented exclusions.

The failed runs caught three separate port defects before console delivery:
TLS block padding changed during SELF conversion; a four-byte SDK mutex attribute
was overwritten by an eight-byte native handle; and handwritten x86 GL dispatch
used an FS addressing form that the emulator failed to translate. The final build
preserves matching initialized TLS padding, uses pointer-sized native attributes
and selects upstream Mesa's genuine C dispatch entrypoints. No graphics assertion
or pixel check was removed. The structural verifier rejects TLS underallocation.

Evidence is preserved in `artifacts/emulator-evidence-1.08/` and
`artifacts/emulator-report-1.08.json`; the run report binds execution to the
production SELF hash. That production PKG was extracted and compared with its
staging payloads, then uploaded and read back over FTP. A matching subsequent
console run passed the graphics and synchronization probes, with identical USB
image/capability bytes and user-confirmed normal Circle exit. See
`artifacts/console-launch-1.08.json`. This does not establish Java execution,
LWJGL/audio readiness, Minecraft gameplay or PS4 performance.
