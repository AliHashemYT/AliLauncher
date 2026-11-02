# Reading the first target TLS trace

GPU1.53 emits fifteen durable checkpoints from the actual Java fixture. They
locate progress without logging certificates, keys, random bytes or exception
messages. Native wrapper stages also record frame entry, callback registration,
invocation, return, unregistration and frame exit. Treat a checkpoint as a
location marker, not proof of the underlying cause of failure.

| Checkpoint | Meaning |
| --- | --- |
| 1 | Explicit target RNG selected; about to load public test identity resources. |
| 2 / 3 | Verified TLS1.3 encrypted HTTP byte exchange and mutual closure begins / completes. |
| 4 / 5 | Wrong-hostname rejection begins / completes. |
| 6 / 7 | Unrelated-root rejection begins / completes. |
| 8 / 9 | Expired-leaf rejection begins / completes. |
| 10 / 11 | Stalled-peer deadline begins / completes. |
| 12 / 13 | Missing-close_notify rejection begins / completes. |
| 14 / 15 | Response-size bound begins / completes. |

Each completed scenario sets one bit. Full success requires mask127,53
assertions and all15 increasing checkpoints, with callback unregistration and
local-frame cleanup. A returned Java call, a return home or only some bits
cannot establish the complete TLS result. The full receiver also requires all
358 earlier selected assertions, management19 and GPU/audio/input/lifecycle.

After the user outcome, run `native/tls-evidence-v153/capture-v2.py` once over
FTP, then use the actual captured run with
`native/gpu/window-delivery-v153/record.py`. Supply only the user-confirmed exit
or crash flag. Derive `record-success.py` or `record-partial-v2.py` from that
real receipt; use `capture-vm-error.py` only when relevant. Preserve raw bytes
before another probe can overwrite shared files. Use one FTP connection and
never automate console control.

The first run uses only public test identities and loopback. A failure near
certificate work can involve missing Java/native behavior, clock validity or
PKIX configuration; the marker alone does not choose a fix. A deadline can
reflect either scheduling/performance or a transport problem. Reproduce what
is possible on PC, inspect the exact linked inputs and add narrowly targeted
evidence before requesting another hardware build. No repeat physical keyboard
or mouse exercise is needed for this fixture.
