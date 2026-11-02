# GPU 1.45: clean exit after VM configuration refusal

The user reported return home after the first native patterns. Actual records
show that native rendering completed four frames, but JNI_CreateJavaVM returned
-1 at runtime gate2. No VM/environment was produced and no Java fixture or
Minecraft entry method ran. The worker joined and the app requested exit with
code -1. The fault file is empty; this was an early refusal, not a crash.

- Build: fb1a82eb-5a99-4ec2-949b-12874d86400d
- Accepted failure run: 1782971; a second run1681646 has the same saved stop
- Receipt: D:/PS4-Java-Builds/gpu-window-console-1.45/run-20261019T200423033471Z/console-receipt.json
- Derived failure: artifacts/gpu-window-console-1.45-rejected.json
- Previous accepted runtime: GPU1.44/run2146025

The exact delivered bootstrap requested Xmx128m, but the selected VM's explicit
startup guard still required Xmx32m. This configuration mismatch was introduced
when the bootstrap heap was raised for the official-client entry experiment.
It should have been caught before delivery. The actual old gate body now has a
regression case reproducing that incompatible heap/RAM pair.

The related native mapping preflight was also capped at32MiB. A separate repair
build changes both policy limits together, preserving508 other VM members. Its
host references and actual bootstrap/VM flag comparison are recorded separately
in docs/native-heap128-v1.md. No1.45 Java/game success is promoted from the normal
home return, and the delivered package/reports/source remain unchanged.
