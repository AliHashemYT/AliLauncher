# GPU 1.50: clean exit and operational random sources; DNS failed

The user reported return to the home screen. Exact build
`4e67a318-7bd2-46ba-9ab3-d1507dbea069`, run `2083251`, produced a complete summary.
The formal receiver rejected the combined run because the DNS group returned
`java.net.UnknownHostException`, with overall code 92. Returning home is not a
full workload pass. The accepted complete baseline remains 1.47 / 2134494.

The [partial receipt](../artifacts/gpu-window-console-1.50-partial.json) and
[strict operational derivation](../artifacts/network-prerequisites-1.50-operational.json)
preserve these actual subresults: module load 0, Net initialization 0, pool ID
3000, returned pool-destroy call, a guarded 64-byte native random read, and all
12 explicit `SUN` / `NativePRNGNonBlocking` Java checks. The worker joined,
DestroyJavaVM returned 0, and the shell-exit marker retained the workload's
failure code. The user confirmed normal exit. No error was hidden or converted
into a combined success; operational random output is not an entropy-strength
certification or TLS/authentication result.

The formal receipt is at
`D:/PS4-Java-Builds/gpu-window-console-1.50/run-20261020T101510281966Z/console-receipt.json`.
Raw preflight evidence is at
`D:/PS4-Java-Builds/gpu-window-console-1.50-preflight/run-20261020T100418828100Z/`.
Package SHA-256:
`7b3d5aeb89218a71c0323345dd0d0e9bb0512d3d538886a06ae0550fa1a5fb0f`.

The user confirmed system primary DNS `127.0.0.1`, secondary `0.0.0.0`, for
update blocking, then selected router `192.168.1.1` for application-only DNS.
The PC's active adapter uses that router. Direct PC DNS queries to it returned
positive IPv4 answers for Minecraft metadata, Minecraft services and Microsoft
sign-in; [the packet-bound report](../artifacts/router-dns-reference-v1.json)
is PC evidence, not console resolution. No console/router DNS setting changed.
The loopback system configuration explains an unusable external-DNS path
unless a working local DNS server exists; it does not by itself rule out
additional target resolver faults.

1.51 supplies selected server addresses only to this executable's existing
SDK resolver and records getaddrinfo return codes. It does not change the PS4
settings, write global DNS configuration, hardcode Minecraft IP addresses, or
replace the resolver's network protocol implementation. Console verification
is still required. See [candidate scope](native-gpu-stb-1.51.md).
