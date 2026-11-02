# TLS loopback delivery and evidence

`package.py` builds and extracts the exact private GPU 1.53 candidate without
uploading. `stage.py --host 192.168.1.18 --port 2121 --upload` retains the full
qualified 1.52 gate, verifies the isolated TLS delta and all source/payload
bindings, freezes the inputs and performs full-file FTP readback. The freezer
proof is `artifacts/gpu-freeze-reference-1.53-ancestor152.json`.

The user manually installs and launches PS4-Java-GPU-Probe-1.53.pkg once. No
keyboard or mouse exercise is required. Do not control the console remotely or
change its system DNS, firmware or accounts. Preserve every failure trace.
Retrieve exact version/run records with
`native/tls-evidence-v153/capture-v2.py`, then run `record.py` with the actual
run ID and the user-confirmed normal-exit or crash flag. A return home alone
does not establish a TLS pass.

The receiver requires all 53 TLS assertions, mask 127, fifteen ordered durable
checkpoints, scoped callback cleanup and all prior workload/lifecycle evidence.
The eight-module runtime and VM are unchanged from accepted 1.52. The inventory
is exactly 61 runtime files. Completed evidence and scripts are immutable;
corrections use new revision files.

TLS is restricted to IPv4 loopback using a PUBLIC TEST identity and standard
PKIX/HTTPS verification. It does not prove Internet HTTPS, approved live roots,
authentication, Minecraft gameplay, JIT or performance. Native Play stays
locked. This fixture retains the existing private-release and provenance
qualifications and is not a public binary release.
