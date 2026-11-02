# Application DNS policy for the existing resolver

`app_dns.cpp` provides a reusable configure-once C API. Strict, distinct IPv4
server addresses activate a process-local resolver policy; two null addresses
select system DNS. Invalid explicit input fails closed. The target uses the
actual pinned SDK Net/netdb types. It performs no firmware setting writes.

Link with direct LLD options `--wrap=sceNetGetDnsInfo` and
`--wrap=getaddrinfo`. The first wrapper supplies selected server bytes to the
existing SDK resolver; the second forwards the actual getaddrinfo call and
retains numeric return/errno diagnostics. Hostnames, credentials and random
output are not logged. Unknown firmware flags preserve the genuine API path;
system mode remains available. Configuration is a startup operation before
lookups, not a concurrent runtime mutation API.

`test-policy.py` passed 24 controlled compiled cases, including canaries,
invalid/nonterminated/duplicate inputs, one/two-server and system modes,
unknown-flag forwarding, repeated configuration and errno preservation.
`host/netdb.h` is only an injection declaration and never a target include.
`probe-router.py` recorded actual PC DNS responses from the user's selected
router for three fixed service names. Neither check is console DNS or TLS proof.

The private 1.51 fixture selects 192.168.1.1 as requested. A future launcher
settings adapter must pass the user's policy to this API before starting its
networking/runtime. Completed source and reference records remain immutable.
