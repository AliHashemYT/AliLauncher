# Native GPU/input adapter

This candidate joins the previously separate GLFW input and GPU paths without changing the Java fixtures or4273-entry JNI registry. `gamepad.c` derives the input-only mapping/polling logic from the project device adapter. `hid_hooks.c` is reused unchanged. `platform.c` retains native EGL ownership and calls the new lifecycle around upstream GLFW initialization/termination. It refuses the software presentation callback.

`orbis_source.c` owns Pad, Keyboard and Mouse handles on the GLFW thread. Public modules and service initializers run once, then handles can open and close across successive Java windows. Every successful handle open has a recorded close; partial initialization is cleaned up. A failed close prevents reinitialization. Graphics cleanup quarantine retains input ownership until process shutdown. No account changes or remote controller input are involved.

Verification commands, before freezing a delivery:

```powershell
python native/gpu/input-v124/build.py
python native/gpu/input-v124/test-source.py
python native/gpu/input-v124/test-quarantine.py
python native/gpu/audio-v124/build.py
python native/gpu/audio-v124/test-input-link.py
```

The references execute actual upstream GLFW with supplied EGL/input endpoints (116 retained GPU checks and82 integration checks),16 production-source cases/360 checks with supplied firmware calls, and both EGL cleanup-failure paths. The final ELF check requires exactly10 canonical firmware module names, actual configuration before VM creation, and GLFW initialization/termination before input open/close. Native link, ELF/SELF/TLS/import, JNI mapping and package checks remain separate required gates. These commands create private timestamped outputs; final packaging, staging and full FTP readback are handled by `window-delivery-v124`.

Diagnostics1.38 already proves physical keyboard/mouse through Java and mapped gamepad recognition. This candidate does not require another physical exercise: its automatic run checks coexistence, polling and handle cleanup with the existing GPU/font/audio probes. Integrated console behavior remains pending until the new package is run and its exact logs pass the collector. Minecraft, physical controller button events and performance remain unverified.
