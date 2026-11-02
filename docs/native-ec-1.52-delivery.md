# Delivered source EC candidate 1.52

GPU 1.52 was uploaded to
`/data/pkg/PS4-Java-GPU-Probe-1.52.pkg` at 192.168.1.18:2121. The FTP connection
is closed. Upload and full-file readback match the original package:

- Size: 602800128 bytes.
- SHA-256: `0812098bf111397a2c0326480819408c93170ce518980fc983d6034e3e7948df`.
- Build UUID: `6f662b48-b947-4746-9bcf-d81c081c157d`.
- Native title: PS4 Java GPU Probe, PSJV00003, firmware target11.00.

The authoritative delivery is `artifacts/gpu-window-delivery-1.52.json`.
`artifacts/launcher-progress-entry-1.52-delivered.json` records pending console
execution. `artifacts/gpu-delivery-1.52-qualification.json` binds the count and
checker qualifications to actual rehashed preserved copies.

Selected `stage-v3.py` completed validation, preservation, upload and readback.
It verified23543 package inputs,21903 session inputs,469 package payloads
(468 exact byte matches and one SFO field comparison), and1203 schema cases.
The independent EC66, network365 and actual-inventory188 component cases are
retained. All previous component gates plus the EC/image delta were checked.
The preservation index contains27084 files,25755 reused only after rehash:
`D:/PS4-Java-Builds/gpu-window-delivery-1.52/run-20261020T125719757413Z/preservation-index.json`,
SHA-256 `0a4442b5cc30c2ca8adbf86d11b054b421bd87f5a55a133ce872f50faa0e74cb`.

The original external package summary count59 is retained and qualified as60
by both actual runtime inventories. It is absent from embedded PKG metadata.
The earlier stage-v2 checker rejected before FTP because it also expected59.
Selected stage-v3 requires all60 targets and the mandatory qualification; no
existing checks were removed and no package bytes changed. Read
[checker corrections](native-ec-1.52-checker-corrections.md). This delivery
supersedes the pre-test README/candidate notes' selection of stage-v2.

The new source EC provider, exact-image VM gate and26-check fixture are
described in [candidate scope](native-gpu-stb-1.52.md). The accepted baseline
remains1.51/run1748631. No1.52 console evidence exists yet. The user manually
installs and launches this package once, lets the automatic test finish and
reports home/crash/black over130seconds. No keyboard/mouse exercise is needed.
Keep the console's system DNS and update blocking unchanged, with FTP enabled.

Next use `native/ec-evidence-v152/capture-v2.py`, then the actual run ID with
`native/gpu/window-delivery-v152/record.py --normal-exit-confirmed` or the actual
crash flag. Derive `record-success.py` or `record-partial-v2.py` from that real
receipt; do not promote a return home alone. Complete success would require
358 selected assertions (332 retained plus26 EC), management19 separately,
GPU/audio/input and clean VM/application shutdown.

This private fixture does not establish target EC, secure entropy strength,
verified HTTPS, an approved authentication trust policy, account/game/world,
Fabric, JIT or game performance. Historical source-reproducibility and license
qualifications remain; public binary redistribution readiness is false.
