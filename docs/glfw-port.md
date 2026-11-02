# GLFW foundation and Java ABI

Java OpenGL passed on the PS4 in Diagnostics 1.34, followed by actual Java GLFW
lifecycle and libffi callbacks in 1.35. **Physical USB keyboard, text and mouse
input passed through Java in Diagnostics 1.38, including mapped gamepad
recognition. Diagnostics 1.39 then displayed four distinct Java software frames
through real VideoOut. GPU acceleration and physical controller button events
remain unverified.**

The genuine GLFW 3.3.6 OSMesa/null foundation compiles for Orbis, strict-links
against the existing Mesa/TLS package layout, and passes 24 desktop checks for
initialization, native error callbacks, context creation, rendered pixels,
resize, timer state and cleanup. It uses a bounded static OSMesa module instead
of a desktop dynamic loader, and the target timer uses the native PS4 monotonic
microsecond API.

The actual official LWJGL 3.3.1 GLFW JAR requires 117 functions at initialization.
Stock GLFW 3.3.6 lacks `glfwGetPlatform`, `glfwInitAllocator` and
`glfwPlatformSupported`; these are mandatory lookups in the JAR's bytecode.
The complete list is recorded from the hash-verified JAR by javap. No successful
Java GLFW claim is made for that foundation.

The subsequent build uses upstream GLFW **3.4**, commit
`7b6aead9fb88b3623e3b3725ebb42670cbe4c579`, which supplies all 117 required
symbols among its 130 public exports. The portable/null/OSMesa sources remain
unchanged. Project adapters select the linked OSMesa module and the native Orbis
clock. The complete archive strict-links in the successful 1.34 ELF/TLS layout.
Its desktop lifecycle probe also passed all 24 checks, including real rendered
pixels, resize and cleanup. This establishes the C foundation and symbol
coverage. The subsequent Java probe passes real calls and callbacks on PC.

The [upstream GLFW documentation](https://www.glfw.org/docs/latest/intro.html)
describes the null platform; the [older compilation guide](https://www.glfw.org/docs/3.3/compile_guide.html)
identifies OSMesa as a headless backend. Its window objects and rendered buffers
are a useful foundation. They do not establish VideoOut presentation or physical
controller input, which require explicit project hooks and console evidence.

Evidence:

- `artifacts/glfw-native-foundation-build.json`: pinned 3.3.6 Orbis compilation.
- `artifacts/glfw-foundation-desktop-reference.json`: 24 real 3.3.6 desktop checks.
- `artifacts/glfw34-native-build.json`: pinned 3.4 Orbis build, required-function
  list and the reproduced 3.3.6 ABI gap.
- `artifacts/glfw34-foundation-desktop-reference.json`: 24 real 3.4 desktop checks.

Build the current foundation with:

```powershell
python native/lwjgl/glfw/build-native-3.4.py
python native/lwjgl/glfw/test-foundation-3.4.py
```

## Java calls and callback bring-up

The private LWJGL GLFW derivative preserves the original public API and routes
only Orbis library selection to a bounded static function provider. Its genuine
upstream function pointers are used by the unchanged LWJGL JNI call machinery.
The built-in library negotiates JNI 1.8 against the actual VM environment.

The Java worker passes nine groups (mask 511) on PC: initialization and version,
native error-to-Java callback, OSMesa context and GL capability setup, pixel
rendering, resize callbacks and rendering after resize, supplied cursor-event
callback, clock/window state and cleanup. The cursor event enters GLFW through
its native input dispatcher; it is a diagnostic event, not physical controller
evidence. PC callback closures use the official desktop LWJGL core/libffi
library. Diagnostics 1.35 subsequently passed through the compiled Orbis libffi
path on the physical PS4.

The production JNI runner passes seven cases and 102 checks, covering actual
success, fixture identity failures, caller exceptions, wrong class origin,
missing native functions, local-frame cleanup and bounded output canaries.
Its joined worker completes before VM destruction.

Diagnostics 1.35 embeds the runner with the private 4,054-binding Orbis registry,
preserving all 4,050 previous bindings and 503 unchanged VM archive members.
It retains the verified Java GL, core, JAR, NIO and earlier runtime probes.
Structural package checks and 95 emulator guards passed; emulator guards do not
establish Java callback execution on the PS4. Native Play remains locked.

The exact retained hardware run `1791839113690-71-1527085` passed every GLFW group
with result 511 and no exception; fixture identity and JNI local-frame cleanup
matched the delivered package. It also retained passing Java GL/core/JAR/NIO and
GC/worker checks. VM destruction returned zero, and the user confirmed normal
Circle exit. Package SHA-256:
`2b996a8d204d006fc1d0922c503f46825856c71fb4d6fb76ba8386a04fd0afa4`.
The receipt revalidates the frozen input closure and exact retained FTP files;
31 malformed-proof tests were rejected using this saved hardware run.

Additional evidence:

- `artifacts/glfw-java-port-build.json`: Java API derivative and provenance.
- `artifacts/glfw-java-desktop-reference.json`: actual Java/render/callback runs.
- `artifacts/glfw-java-runner-reference.json`: production JNI and failure cases.
- `artifacts/openjdk-zero-glfw-candidate.json`: strict Orbis link and preservation.
- `artifacts/diagnostic-1.35-candidate.json`: exact compiled package identity.
- `artifacts/diagnostic-1.35-emulator-reference.json`: guard checks only.
- `artifacts/console-launch-1.35-success.json`: actual hardware receipt.
- `artifacts/glfw-hardware-receipt-reference-1.35.json`: 31 rejection cases.

Build and test the integration with:

```powershell
python native/lwjgl/glfw/build-java.py
python native/lwjgl/glfw/build-provider.py
python native/lwjgl/glfw/test-java.py
python native/lwjgl/glfw/build-runtime.py
python native/lwjgl/glfw/build-runner.py
python native/lwjgl/glfw/test-runner.py
python native/lwjgl/glfw/build-console-1.35.py
python native/lwjgl/glfw/test-console-1.35.py
python native/lwjgl/glfw/stage-console-1.35.py --validate-only
```

Next add VideoOut and DualShock event adapters. Audio and the complete Minecraft runtime still require
their own integration and console tests. The external Java 8/GL4ES roadmap is
architectural inspiration; this project keeps its Java 17, Minecraft 1.20.1 and
Fabric target and the community OpenOrbis build environment.

## Device adapters after the 1.35 milestone

`native/lwjgl/glfw/devices/` now contains original platform hooks around the
unchanged GLFW null/OSMesa backend. GLFW's actual gamepad API receives six axes
and 15 button slots through its native joystick dispatcher and a project mapping.
The ScePad source borrows the active user's existing Pad handle; it does not
open another user or use Remote Play. Touchpad maps to Back; the firmware PS
button has no public OpenOrbis Pad mask and remains unmapped.

Stick normalization includes a 16-count center deadzone and preserves both
endpoints. Disconnection, read failure, future timestamps and samples older than
250 ms release the gamepad state. Callbacks may query the coherent state without
recursively reading the source. Termination frees the joystick before reinit.

The OSMesa swap hook finishes rendering and sends the actual RGBA buffer to a
synchronous consumer. A bounded scaler converts bottom-origin RGBA to
top-origin VideoOut BGRA; invalid lengths, pitches, dimensions and overlapping
buffers are rejected before copying. The native consumer borrows two registered
buffers, starts flip IDs at one and waits at most two seconds. A timed-out flip
retains buffer ownership; later calls must complete it before copying again.
The diagnostic Display loop and the GLFW consumer must have exclusive flip
ownership and transfer the current buffer and next ID when handing off.

`python native/lwjgl/glfw/devices/test-devices.py` compiles these hooks, the real
ScePad source and native VideoOut consumer for Orbis, then strict-links them with
the complete 1.35 runtime. Desktop tests exercise real GLFW/Mesa with supplied
Pad samples, every stick/trigger byte value, each mapped button, callback
reentrancy, stale/disconnect recovery, actual swap pixels and copy canaries.
Separate supplied-kernel checks exercise failed submits, late completion,
timeouts, pending-buffer protection and the native Pad struct conversion.
Evidence is in `artifacts/glfw-device-hooks-reference.json`.

These adapters are compiled and tested on PC; they are **not yet attached to a
console diagnostic session**. No physical gameplay input or GLFW-to-VideoOut
hardware result is claimed. The next package needs the native handoff, Java
activation and an interactive controller/display probe before promoting either
capability.

## Direct USB keyboard and mouse (Diagnostics 1.36)

Mouse/keyboard is now the primary input design for the native PS4 target. The
DualShock remains exposed through GLFW's mapped gamepad API, without generating
keyboard or mouse events from controller buttons. Fabric controller mods can
consume that API; the project's controller bridge is optional. Individual
third-party mods still need gameplay testing and compatible native dependencies.

The new HID adapter sends USB HID usages through GLFW's actual key dispatcher,
native layout-aware text conversion through its character dispatcher, and
ordered mouse packets through pointer, button and scroll dispatchers. Modifier
keys precede ordinary key events; repeat is bounded. Captured cursor mode
preserves relative FPS look, while the visible cursor clamps to the window.
Keyboard and mouse errors, stale data and disconnect reports release held state.
Gamepad polling continues independently.

The keyboard source uses OpenOrbis's typed Keyboard API and guarded 96-byte
state layout. Its layout-to-character function remains a hardware verification
item. The mouse uses a guarded, explicitly padded 40-byte public layout:
[OrbisGL's MIT implementation](https://github.com/marcussacana/OrbisGL/blob/3f871971ffdc4c32d9b6739269d780f62830ce44/OrbisGL/Input/OrbisMouse.cs)
is the pinned reference; the
[public emulator prototype](https://github.com/shadps4-emu/shadPS4/blob/23c41333822fe8eca4c609b43119180af63ae4ac/src/core/libraries/mouse/mouse.h)
independently confirms handle-based close. No emulator implementation is linked.
Source/blob hashes and the original MIT license are retained in
`artifacts/orbisgl-input-reference.json`; the diagnostic bundles its notice.

Actual desktop GLFW checks cover W/key state, repeat, modifiers, text, Unicode
filtering, ordered mouse clicks, scroll axes, relative look, unplug/error cleanup
and simultaneous gamepad recognition. Supplied native results exercise the
keyboard/mouse struct conversions and ABI canaries. Native sources strict-link
with the complete Orbis runtime. These are reference tests, not physical USB
evidence.

Diagnostics 1.36 retains the full 1.35 Java probes and adds a native USB input
window after JVM destruction. It opens on the input diagnostic page. F1 changes
pages, F5 exports evidence, Escape exits; controller navigation remains available.
The pointer and WASD/mouse/gamepad indicators respond through native GLFW
callbacks. Reports save counters and verification masks, never typed text.

The package passes structural SELF/PKG/TLS/import checks and 99 emulator guards.
The emulator smoke derivative explicitly bypasses physical USB service calls;
it neither supplies fake input nor verifies physical USB or Java game input.
The production package includes the real source, typed imports and service calls.

Build/check commands and evidence:

```powershell
python native/lwjgl/glfw/devices/test-hid.py
python native/lwjgl/glfw/devices/build-console-1.36.py
python native/lwjgl/glfw/devices/test-console-1.36.py
python native/lwjgl/glfw/devices/stage-console-1.36.py --validate-only
```

- `artifacts/glfw-hid-reference.json`: actual GLFW callbacks and native ABI checks.
- `artifacts/diagnostic-1.36-candidate.json`: compiled package identity.
- `artifacts/diagnostic-1.36-emulator-reference.json`: guarded startup only.

The exact retained 1.36 console run `1791843298429-75-2056359` recorded 1,272
pointer callbacks, 50 button callbacks and 55 scroll callbacks, with all three
mouse buttons observed, no mouse errors and gamepad recognition. The keyboard
internal module loader returned `0x805a1000` before initialization; no keyboard
callbacks were observed. `artifacts/console-launch-1.36-observation.json` binds
this partial result to the package and frozen inputs. Normal exit was not yet
confirmed for that run. These native callbacks ran after JVM destruction;
Java/Minecraft input, game-frame presentation and gameplay remain separate gates.

## Keyboard module loading (Diagnostics 1.37)

The replacement first calls OpenOrbis's public Keyboard module API. On failure,
it tries the ordinary firmware loader once with the fixed path
`/system/common/lib/libSceKeyboard.sprx`. It records the public return, kernel
handle and module start return separately; negative handles and failed starts
are preserved as failures. The diagnostic includes no firmware binary.

The loader passed 21 supplied-result checks, alongside 37 actual desktop GLFW
callback checks and 30 native HID conversion checks. All four native input
objects compile and strict-link with the existing runtime. Diagnostics 1.37
also closes native input while the retained log is open, before saving the final
report and requesting shell exit.

The exact 1.37 hardware run `1791853117193-67-1841435` passed with the public
Keyboard module API returning zero; no firmware-path fallback was used. It
recorded 74 key callbacks, 32 character callbacks, WASD mask 15, 129 pointer
callbacks, four button callbacks, ten scroll callbacks and left/right mask 3.
Keyboard, mouse and stale-sample error counters were zero. Gamepad recognition
remained available. Shutdown markers precede the shell exit request, and the
user confirmed normal return to the home screen. The confirmed receipt is
`artifacts/console-launch-1.37-confirmed-success.json`; the initial receipt is
retained separately. Its validator rejected 48 malformed hardware results.

```powershell
python native/lwjgl/glfw/devices/build-console-1.37.py
python native/lwjgl/glfw/devices/test-console-1.37.py
python native/lwjgl/glfw/devices/stage-console-1.37.py --validate-only
```

## Physical input in the Java worker

The next session installs the same native HID and gamepad hooks on Java's GLFW
owning thread. USB handles open there and close after GLFW termination; the
controller handle remains borrowed. Lifecycle JNI calls expose numeric metrics,
without recording typed text. Final native counters are snapshotted before the
subsequent native dashboard can reset the adapter statistics.

The Java probe uses LWJGL's actual key, character, cursor, mouse-button, scroll
and mapped-gamepad APIs. It polls for at most 30 seconds, returns separate bits
for each observed group, and frees callback closures after removing them and
terminating GLFW. Timeout remains a partial result. The complete mask is 255,
including cleanup; hardware verification additionally requires the production
source, clean native codes/counters and successful JVM destruction.

`artifacts/glfw-java-input-reference.json` records 33 PC checks executing actual
Java/libffi callbacks with supplied samples, repeated sessions, partial timeout,
read/open errors and lifetime restrictions. The two production session files
compile and strict-link for Orbis. The private registry adds three lifecycle JNI
entries, preserving all 4,054 existing entries and the unchanged HotSpot archive.
The PC reference results alone do not establish physical input in Java on the PS4. Minecraft
input, game-frame presentation, audio and gameplay remain pending.

Diagnostics 1.38 compiles this session into the existing embedded VM. When its
Java worker opens the native devices, a VideoOut instruction frame asks for
WASD, typing, mouse motion, left/right clicks and scrolling. The dashboard then
shows the Java result mask. Use controller Square/Circle for export and exit;
the worker has closed its USB handles before returning. A second native input
window is deliberately avoided, so the report's `javaPhysicalInput` field is the
relevant result for this package.

The production JNI runner passed seven PC cases and 145 checks for the exact
input JAR, including hash/length/path rejection, caller exception preservation,
wrong class origin, missing native library and formatter canaries. Formatter
unit cases supply a hardware flag explicitly and are recorded as PC tests.
They are not console evidence. The 1.38 package passed structural checks and
102 emulator guards; its interactive Java input remains pending on hardware.

```powershell
python native/lwjgl/glfw/devices/test-java-input.py
python native/lwjgl/glfw/devices/build-java-input-runtime.py
python native/lwjgl/glfw/devices/build-java-input-runner.py
python native/lwjgl/glfw/devices/test-java-input-runner.py
python native/lwjgl/glfw/devices/build-console-1.38.py
python native/lwjgl/glfw/devices/test-console-1.38.py
python native/lwjgl/glfw/devices/stage-console-1.38.py --validate-only
```

### Diagnostics 1.38 hardware result

The exact retained run `1791857737034-71-1836711` passed all eight physical
Java input groups (255). The Java/native counters recorded 115 key events,
59 character events, 295 mouse events, one scroll event, WASD mask 15 and
left/right button mask 3. Keyboard, mouse, character, stale-sample and pad error
counters were zero. The mapped gamepad was recognized. Native handles closed,
the Java worker returned, and `DestroyJavaVM` returned zero; the user confirmed
normal exit. This does not establish physical controller button events.

`artifacts/console-launch-1.38-success.json` binds the result to package SHA-256
`834c9904aa285eca6f5b93bc397ba549897a25d61c758b5178977c7543138fd2`,
the exact FTP run and 4,021 preserved build inputs. The receipt validator
rejects 77 malformed fixtures, including absent events, wrong types, partial
masks, errors, missing/reordered cleanup and premature gameplay claims.
These checks read saved evidence; they do not require another keyboard/mouse
exercise. `scripts/write-capability-report.py` revalidates the saved receipt
before enabling its physical Java input capability.

```powershell
python native/lwjgl/glfw/devices/test-hardware-receipt-1.38.py
python scripts/write-capability-report.py
```

For a subsequent input/frame evidence refresh, use
`python scripts/write-capability-report.py --refresh-java-input`. This
revalidates those two sections while retaining the previously generated
historical sections. The report records that limited scope; omit the option
when a full historical revalidation is needed.

### Java frame consumer reference

`test-java-frame.py` exercises real LWJGL Java texture/FBO drawing at 640×360
and `glfwSwapBuffers` through Mesa and the production VideoOut consumer. Its
PC-only kernel driver passed 64 checks covering 1280×720 scaled BGRA corner pixels, vertical
orientation, pitch padding and outer canaries. Timeout/recovery and submit
failure cases check that pending buffers remain owned by the flip until
acknowledged. Repeated sessions exercise cleanup. The Orbis consumer also
compiles and strict-links with the complete runtime. This is preparation for
console frame presentation, not a hardware presentation result.

```powershell
python native/lwjgl/glfw/devices/test-java-frame.py
```

### Automatic frame session for Diagnostics 1.39

The new `Ps4JavaFrameSession` runs on a joined Java worker after the existing
GLFW probe. It creates a genuine 640×360 OpenGL 3.2 context, uploads a texture,
renders through a framebuffer, checks source and displayed corner pixels,
and swaps four distinct frames through the native consumer. Its five groups
return mask 31. Each frame is deliberately held for 500 ms so it is visible;
this delay is not a performance benchmark.

The C adapter borrows the registered VideoOut buffers and controller handle.
It never opens the keyboard or mouse. Java destroys its context and terminates
GLFW before native close drains any pending flip. A failed drain retains buffer
ownership; the dashboard must not overwrite those buffers. After successful
close and VM destruction, the caller receives the current buffer and next
flip ID. JNI thread ownership prevents another Java thread from releasing a
live session. Source metrics and cached device counters distinguish submitted,
acknowledged, failed and pending frames.

The production session passed 81 PC checks, including real Java texture/FBO
rendering, pixel canaries, repeated lifecycle, failed opens/submissions,
timeout recovery, pending-buffer drain, thread ownership and malformed layouts.
Two new native sources compiled and strict-linked for Orbis. The updated static
JNI table contains 4,060 entries, preserving all 4,057 previous entries and the
unchanged HotSpot archive. Console presentation remains unverified until the
new package runs on the PS4; the actual result is recorded below. The successful 1.38 input receipt is retained
separately; this test does not require another physical input exercise.

```powershell
python native/lwjgl/glfw/devices/test-java-frame-session.py
python native/lwjgl/glfw/devices/build-java-frame-runtime.py
python native/lwjgl/glfw/devices/build-java-frame-runner.py
python native/lwjgl/glfw/devices/test-java-frame-runner.py
python native/lwjgl/glfw/devices/build-console-1.39.py
python native/lwjgl/glfw/devices/test-console-1.39.py
python native/lwjgl/glfw/devices/stage-console-1.39.py --validate-only
```

This path continues to use Mesa 25.0.7 softpipe. It validates presentation,
not GPU acceleration, Minecraft performance or shader-pack compatibility.

### Diagnostics 1.39 hardware result

The retained run `1791869439686-86-1843977` passed all five frame groups (31).
It recorded four presented and four acknowledged frames, zero presentation
or pad errors, pending flip zero and next flip ID 6. Native consumer close and
`DestroyJavaVM` returned zero. The user observed four changing colored patterns,
the dashboard and normal Circle exit. No keyboard/mouse exercise was repeated.
The 2,703,611 µs session includes deliberate frame holds and is not an FPS result.

`artifacts/console-launch-1.39-success.json` binds this proof to package SHA-256
`fb14a6a447c207291b43010e2985ed9183c64e7d7e8a4c4009db2e6d1887a3ef`,
the exact FTP run and 4,110 preserved inputs. The full frame runner passed ten
actual desktop Java/JNI cases and 275 checks; the package passed 106 emulator
guards. After the real hardware run, 65 altered evidence cases were rejected,
including partial results, missing acknowledgments, wrong hashes/types,
reordered cleanup and premature gameplay claims. These tests use saved evidence.

```powershell
python native/lwjgl/glfw/devices/test-hardware-receipt-1.39.py
python scripts/write-capability-report.py --refresh-java-input
```

GPU acceleration, audio, image-decoding integration and Minecraft/Fabric
gameplay remain separate work. Native Play remains locked.
