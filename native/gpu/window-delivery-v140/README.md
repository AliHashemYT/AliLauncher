# GPU 1.40: socket options

This isolated revision preserves the accepted1.39 TCP session and adds two real
option JNI methods plus their BSD helpers. The new automatic Java workload has
41 checks on unconnected IPv4 sockets. It tests no-delay, keepalive, reuse,
buffer values, linger, invalid/unsupported arguments and closed-state cleanup.
The previous32 TCP,40 selector,16 XML,35 NIO and76 library checks remain.

Selected tools are package.py, stage-options-v6.py, stb_gates_options_v5.py and
record.py. Older copied stage/gate files are historical scaffolds. The exact
source gate is native/options-diagnostics-v140/delivery-gate.py.

The unchanged VM/image has510 consistent members. The actual registry has4417
entries (4415 preserved,2 added). Explicit runtime inventory is55 files; the
inherited runtimeLayout.runtimeFileCount52 field describes the older base layout.
The new option payload is hash-preflighted and runs after TCP before destruction.

Read docs/native-socket-options-1.40-source.md and docs/native-gpu-stb-1.40.md.
Java probe/session v2 reports correct the earlier v1 host-loopback metadata:
the new fixture opens unconnected host sockets, not loopback connections.
Completed v1 reports remain preserved; target options are not yet verified.

Package/upload/console claims need their own receipts. Manual launch only;
no remote control or physical input exercise. Native Play remains locked.
