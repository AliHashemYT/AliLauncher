# GPU 1.51: application-only DNS through the selected router

This private native PS4 FW 11.00 candidate follows the
[complete but DNS-failed 1.50 run](native-network-1.50-console.md). The user
selected `192.168.1.1` for the application while retaining system DNS
`127.0.0.1` / `0.0.0.0` and existing update-blocking settings.

Two link wrappers provide the selected server addresses to the unchanged
SDK libc resolver and observe its getaddrinfo result. They neither write
firmware settings nor implement a new DNS protocol, replace game hostnames
with static IPs, or silently fall back to another public resolver. The reusable
C API accepts strict IPv4 server configuration once before lookups; two null
addresses explicitly select system mode. Invalid explicit configuration fails
closed. The private fixture chooses the user's router; production settings/UI
integration remains future work.

The summary and durable trace separately record configuration, native module/
init/pool, wrapper/override counts, lookup return/error counts, DNS assertions,
independent NativePRNG assertions, cleanup and VM exit. The exact-build receiver
requires real override calls and successful native lookups alongside all prior
Java DNS checks. It cannot accept an unexercised configuration or a failed
DNS group solely because the application exits normally.

The production parser/wrappers passed 24 controlled host cases; the integrated
JNI fixture passed 21 real/controlled host cases. Target-policy calls are
explicitly injected on the host and do not replace the separate real Windows
DNS observation. The component receiver passed 365 failure cases, the retained
schema suite 1203, and the preservation suite five. Final ELF routing, registry,
audio/input/startup and preservation checks are required before delivery.

The selected builder is `native/network-prerequisites-v4/build-session-v2.py`.
The first recipe mistakenly passed compiler-driver `-Wl,` prefixes to direct
LLD and failed before packaging. Its source/log are preserved. The v2 recipe
uses LLD's `--wrap=` options; no production source or host tests changed.
The selected delivery script is
`native/gpu/window-delivery-v151/stage-v2.py`, with `network_gates-v2.py`.

The VM, seven-module image, JNI mappings and all 59 compiled Java payloads
remain unchanged; the integration adds one native policy object and replaces
the network session object. The independent EC image and unapproved trust
candidate remain outside this package. Hardware DNS success, TLS, authentication,
Minecraft menus/worlds, Fabric, JIT, performance and shader packs are unverified.
Historical source-builder and licensing qualifications remain explicit.
