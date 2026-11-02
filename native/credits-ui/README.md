# Native About/credits overlay

AliLauncher — created and maintained by AliHashemYT.

These four files are isolated derivatives of the original AliLauncher2.31 UI.
They add a reachable About button below the sidebar and a modal with creator,
AI-assisted development, channel and upstream credits. The existing ordered
action targets retain their order. Mouse activation, controller Cross/Circle
and keyboard Escape use the existing native input bridge.

The frozen launcher-v231 files, binaries, engine, accounts and worlds are not
modified. `verify.py` executes the actual native UI on PC, exercises About
navigation and all39 pre-existing layout states plus the new About state, and
compiles the changed C++ units for Orbis. This overlay has not been packaged,
installed or physically verified on PS4. Do not report it as an installed feature.

A later frontend build must select these replacement ui.cpp/ui_layout.cpp/r4_bridge.cpp
objects and keep ali_draw.inc beside ui.cpp. Existing baseline headers, input,
store, artwork and other core files remain dependencies; no JVM change is needed.
