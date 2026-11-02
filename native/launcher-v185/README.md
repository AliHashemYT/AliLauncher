# Native launcher 1.85 handoff

Authoritative candidate:

- build_final.py → artifacts/native-launcher-build-1.85-v4.json
- r4/store.cpp, ui.cpp, platform.cpp and headers; InstanceSelection.java
- verify_final.py → native-launcher-reference-1.85-v3.json
- package_builder.py + run_package.py → native-launcher-package-1.85-v1.json
- stage.py → native-launcher-delivery-1.85-v1.json
- lifecycle_reference.py → native-launcher-lifecycle-reference-1.85-v1.json

Root C++ and r2 are preserved intermediate inputs. The successful build snapshots
the exact Java sources. build.py/build_v2.py are earlier local candidates, not
extra delivered PKGs. prepare_package.py generated the initial packaging script;
its assertion for the former reference schema was repaired in the authoritative
package_builder.py. Do not rerun preparation scripts on completed source/output.

Read docs/native-launcher-1.85.md first. Native title PSJV00004 leaves the
standalone PSJV00003 rescue app intact. Current game remains the official demo.
No Fabric mod, Controlify port, native download catalog or .mrpack installer is
certified by this package. Catalog pages/templates are honestly locked.

Native input operations and selected gameDir boundary pass PC tests. Process
ticket/lease and returned-exec-error bodies also pass with mocked LoadExec;
this does not prove actual firmware process replacement.

After the manual console result, one FTP connection at a time:

    python -u native/launcher-v185/collect-launcher.py
    python -u native/launcher-v185/collect-all-v3.py
    python -u native/launcher-v185/collect-klog.py

Use collect_v3.py --run DECIMAL_ID for a changing live game snapshot.
The launcher collector is a bounded read-only aggregate lifecycle snapshot.
The game collector binds per-run producer identity to delivery/build/package.
normalMinecraftExitHookObserved is distinct from normalExitToPS4ShellObserved
and a certified return to the frontend. A successful self-exec does not emit
the old terminal shell-exit-request record. The frontend aggregate alone lacks
a cryptographic producer build identity; do not promote it to a certified return.

Seed /data/ps4java/launcher/v1/instances/i-rescue-183 is a separate copy of the
archived closed1.83 profile. Never reset original/progressed1.83/1.84 saves,
seed or user-created instances for benchmarking. Deletes only move to trash.

Following delivery all completed inputs/outputs are frozen. Create a new version
directory for fixes; do not thaw or edit completed receipts or source. The final
handoff index binds package/readback, native/Java sources, host references, font
license, candidate metadata and preservation ancestry.

Next dependency gate is physical controller UI + create/clone + selected Play +
normal save/quit + fresh launcher return + second Play. Diagnose the first real
failure from native lifecycle, kernel and hash-bound game logs before Fabric.
After that, integrate Knot's real remap/Mixin pipeline with the vanilla-specific
compatibility transformations; unlock templates only after actual PS4 tests.
