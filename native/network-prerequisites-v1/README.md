# Network prerequisites component

Selected host build: `build-reference-v2.py`, producing
`artifacts/network-prerequisites-reference-v1.json`. The original recipe failed
because Windows headers lack O_NONBLOCK; it remains preserved. V2 supplies the
target flag only inside its controlled Windows I/O shim. The production source
uses the real OpenOrbis header (O_NONBLOCK4); no target fallback is added.

Run `test-entropy-logic.py` for actual Java-method validation and sample wiping
with an explicit deterministic host-only SPI. That provider is never packaged.
`test-receipt.py` exercises only the new component grammar. These completed
reference files and source inputs must remain immutable.

`build-session.py` adds the new JAR/object to accepted GPU1.47 for version1.48;
`prepare-tools.py` creates separate packaging/receiver tools. It preserves the
existing312 selected Java assertions, management, VM/image/registry and all
GPU/input/audio components. No TLS or authenticated game attempt occurs.
