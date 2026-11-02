# GPU 1.48 delivery tools

Selected recipes: `package.py`, `stage.py`, `freeze_147.py` and
`test-freeze-147.py`. The package contains 59 runtime files, adding only the
network-prerequisite fixture JAR. All 1.47 runtime files are byte-preserved.

`network_gates.py` revalidates the accepted actual 1.47 package/evidence with
its original gates, then checks the exact new source/object/preflight/JAR
delta, unchanged flags/VM/adapters and the host-only failure references.
No hardware-positive receipt is manufactured from controlled component tests.
The new receiver requires all prior checks plus explicit DNS/provider/device
operational results; TLS and cryptographic entropy strength remain unverified.

Freeze reuse requires the real 1.47 ancestor identity and fresh hashing of
every reused copy. Upload refuses an existing destination and requires full
file readback. Installation/launch remain manual with no input exercise.
