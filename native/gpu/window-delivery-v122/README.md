# GPU1.22 Java image and font integration

The prerequisite GPU1.21 console run1864729 passed native and Java GPU windows,
actual Java OpenAL output, full audio cleanup, JVM destruction and normal exit.
The user's quiet audible tone is separately recorded. Its package and sources
remain frozen.

GPU1.22 retains these baseline fixtures and adds a joined Java STB worker:

- Decode a generated PNG with the actual LWJGL3.3.1/STB native library.
- Pack95 Abel TrueType glyphs and produce a readable font/image canvas.
- Present a PNG frame and a font frame through the real GLFW/EGL/Zink/RADV
  backend; verify stable pixels, direct-buffer guards and three actual flips.
- Close the window, free codec/font resources and join the Java worker before
  the unchanged OpenAL exercise and JVM destruction.

The private runtime preserves4057 existing JNI mappings and503 VM members,
adding216 genuine STB entries. Only the LWJGL core Library.class allowlist
changes;318 other entries remain byte-identical. Genuine STB TLS adds32bytes;
the final block retains32-byte alignment and equal initialized/storage lengths.

Build and check from the workspace root:

```powershell
python native/gpu/stb-runtime-v122/build.py
python native/gpu/stb-runtime-v122/test.py
python native/gpu/stb-v122/build.py
python native/gpu/stb-v122/test-observer.py
python native/gpu/audio-v122/build.py
python native/gpu/stb-runtime-v122/test-session-link.py
python native/gpu/stb-delivery-v122/test-stb-receipt.py
python native/gpu/window-delivery-v122/schema-reference.py
python native/gpu/audio-v122/test-shutdown.py
python native/gpu/audio-v122/test-link.py
python native/gpu/audio-v122/test-scoped-link.py
python native/gpu/audio-v122/test-startup-link.py
python native/gpu/audio-v122/test-dispatch-link.py
python native/gpu/audio-v122/test-tls.py
python native/gpu/window-delivery-v122/package.py
python native/gpu/window-delivery-v122/stage.py --upload --host 192.168.1.18
```

Upload only after the native code, references and package validate. The stage
script freezes the checked input closure, refuses an existing remote package
and verifies a full-file FTP readback. Installation and launch remain manual.
It sends no controller input. No keyboard/mouse exercise is required.

Collect the exact new run without launching an older probe:

```powershell
python native/gpu/window-delivery-v122/record.py --host 192.168.1.18 --run RUN_ID --normal-exit-confirmed
```

This remains a correctness probe. Native Play is locked. Minecraft world
loading, full native input/service consolidation, game dependency compatibility,
performance, shader packs and a complete native launcher are not established.
