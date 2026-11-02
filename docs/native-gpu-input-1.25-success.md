# GPU/input integration: console result

GPU Probe 1.25, title PSJV00003, passed the unchanged strict collector on the base PS4, firmware 11.00. Run `2104232` belongs to build `7493b966-81ad-412c-8c7d-47be15bab49c` and package SHA-256 `be5e166c7d9cc579c6a249ebd55358b82db3f6bbccce0eaa77a56b409f1c9ff2`.

The [success record](../artifacts/gpu-window-console-1.25-success.json) binds the original collector, raw files, delivery, package and native build. The frozen pre-test reports remain unchanged.

- Java window and PNG/font fixtures both invoke actual GLFW event polling.
- Two device sessions opened and closed Pad, Keyboard and Mouse handles, leaving all handles at -1. The final counters contain 3 keyboard reads, 3 mouse reads and 6 controller reads, with zero input errors.
- Java graphics returned 511, window rendering returned 511, and PNG/font rendering returned 511 with 95 glyphs and 358 checks. All 13 VideoOut submissions were acknowledged.
- OpenAL submitted 69 PCM blocks (17,664 frames), including 68 nonzero blocks, with no write/ownership errors and a closed port.
- Workers joined, JVM destruction returned 0, the fault record was empty, and the user confirmed normal return home.

This run verifies combined polling and lifecycle behavior during GPU rendering. It does not repeat physical input exercises or provide a fresh human text/tone observation. Those remain bound to Diagnostics 1.38 and GPU 1.23 respectively. The 1.24 rejected receipt remains rejected.

Minecraft startup, worlds, Fabric, gameplay performance, JIT and shader packs remain unverified. Native Play stays locked. The next integration work concerns the actual game's Java modules/native dependencies and native launcher services.
