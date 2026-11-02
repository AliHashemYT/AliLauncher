# Native callback ownership repair: GPU1.59

`artifacts/minecraft-console-1.58-crash.json` preserves actual run2121076,
build52c49a44-8055-4537-87f3-6db8adc67fff and all stable FTP evidence. The new
Socket/SSLSocket gate completed before original Minecraft Main. Authlib's
empty-trust request now fails closed as a catchable SSLException and Minecraft
continues to set its demo user and initialize its rendering backend. TLS
verification remains enabled. Production trust/authentication remain unfinished.

The fatal signal is SIGBUS with PC0 in MemoryUtil.memGlobalRefToObject, called
from Callback.get -> GLFWErrorCallback.createSafe -> glfwSetErrorCallback ->
Minecraft GLX._initGlfw. The native callback pointer0x414b70 equals the compiled
native probe's glfw_error symbol0x14b70 plus image load bias0x400000. It is a
native C function, not a libffi closure with Java user_data. LWJGL interpreted
machine-code bytes as closure metadata and attempted to use an invalid jobject.

GLFW intentionally retains its error callback across glfwTerminate. The native
window probe installed its C callback without restoring the original owner.
The Java GPU fixtures never replaced that callback, while Minecraft does.
This is why the rendering fixtures passed before real game initialization hit
the defect. No driver/GPU failure is inferred from this signal.

## Repair

`native/minecraft-callback-v1/window_scope.c` wraps only the project's native
window-probe entry. Before calling the unchanged probe, it observes the existing
callback using GLFW's setter and immediately restores it. On every probe return
(including failures/quarantine), it restores that prior callback, verifies the
slot and retains the original return value and errno. An unexpected restoration
mismatch stops a previously successful run. It never frees a foreign callback,
disables error reporting during the probe, or changes GLFW/LWJGL behavior.
The diagnostic records calls/restorations/mismatches; expected1/1/0.

The report writers now also persist a separate `v159-N-pregame.json` after all
existing411+19 and socket35 tests, before original Minecraft startup. This
checkpoint includes actual typed probe results even if the game later crashes.
Its status identifies a pregame checkpoint; it cannot count as a completed game
or title. The reader accepts its filename, retains fatal/memory context and still
requires the real title, screen submissions, exit code and user observation.

All510 VM members, eight-module image,4425-entry JNI table,64runtime payloads,
existing memory/socket code, Mesa/GPU/input/audio/network and signed original
Minecraft client/assets are unchanged from1.58. No JIT, authentication, world,
performance or native title success is claimed. No keyboard/mouse exercise.

## Verification

- `minecraft-callback-reference-v2.json`:34 checks,12 native return cases with
  actual upstream GLFW, desktop JNI and LWJGL/libffi callbacks. Reproduces a
  foreign native callback slot, verifies restoration for prior-null and prior-
  Java owners across0/1/5/22/92/110 returns, checks errno and dispatch, replaces
  and frees real Java callbacks safely. GPU probe work is injected; no PS4 claim.
- The first reference correctly ran the handoff but incorrectly compared Java
  wrapper object identity; LWJGL may return a new Container for the same closure.
  The immutable second test compares addresses and actual callback invocation.
  Production wrapper code did not change.
- `minecraft-linked-session-1.59.json`: actual final ELF routes through the scope
  wrapper, original native window probe, GLFW setter and pregame snapshot before
  Main. Preserves all previous memory/socket/native exit checks and exact registry.
- `minecraft-console-reader-reference-1.59.json`:312 typed/negative checks;
  checkpoint filename and callback stats tested; host title still cannot satisfy
  native evidence. Seven class-load/memory filename checks retained.

`native/minecraft-callback-v1/build-session.py` and
`native/gpu/window-delivery-v159/` build/package/validate/freeze/upload using the
existing independent full-content checks. Completed ancestors remain immutable.
Firmware, existing accounts, system DNS and production TLS policy stay unchanged.
Historical source-provenance/public redistribution qualifications remain.

The meaningful next console run automatically retests callback ownership and all
previous capabilities, then retries original Minecraft demo startup. Allow15min;
record actual title visibility separately from normal home/crash outcome. User
installs and launches manually. No remote control or repeated input exercise.
