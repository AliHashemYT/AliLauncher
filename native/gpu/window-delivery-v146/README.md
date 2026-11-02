# GPU 1.46 bounded heap correction

GPU 1.45's native patterns passed, but its32MiB-only VM declined the128MiB
bootstrap request. This revision preserves its Java/client workload and uses a
dedicated explicit128MiB heap/256MiB RAM-policy VM. The native mapping audit is
bounded at128MiB. Other508 VM members, registry and all58 runtime files remain
unchanged. Exact gate bodies, real host page operations and actual bootstrap/VM
option agreement are tested. Console success remains pending until a real run.

Build: native/heap128-diagnostics-v146/build-session.py. VM/references:
native/heap128-v1. Entry fixture: native/minecraft-entry-probe-v1. No keyboard or
mouse exercise; automatic test, manual install/launch only. Native Play stays off.
