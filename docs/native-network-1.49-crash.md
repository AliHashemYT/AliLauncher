# GPU 1.49 stops inside native network initialization

The user reported a crash. Two stable, exact-build traces, runs `1693628`
and `2093266`, end at `Native SceNet initialization begin`. Neither contains
an initialization return code, pool creation, Java DNS invocation, Java
NativePRNG invocation, VM destruction, or a complete summary. The version-level
JVM error file was absent in a successful FTP directory listing. This does not
identify the faulting instruction or exclude a fault during the JVM phase.

Both traces contain the durable native random marker: code 0, 64 bytes, one
read, close code 0 and intact guards. This is a partial operational observation,
not a complete session pass or an entropy-strength certification. The accepted
complete hardware baseline remains GPU 1.47 / run 2134494.

The raw files are bound by `artifacts/network-prerequisites-1.49-crash-observation.json`
and the capture report at
`D:/PS4-Java-Builds/gpu-window-console-1.49-preflight/run-20261020T085648315318Z/capture-report.json`.
They bind build ID `d923219b-f74f-4e38-987b-bc1a5de4325b` and package SHA-256
`60eab65748544ed7164e3454ae3ef2d9a87a64b8f53345812dffad6a2488c4e6`.

Source inspection found no explicit network-service module load in the 1.49
component. The public [OpenOrbis module enum](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/master/include/orbis/_types/sysmodule.h)
defines `ORBIS_SYSMODULE_INTERNAL_NET`; the independently authored
[ezRemote Client initialization](https://github.com/cy33hc/ps4-ezremote-client/blob/master/source/main.cpp)
loads that module before calling Net initialization and creating a pool. These
are interface and initialization-order references; no external implementation
was copied. Their current source is not hardware evidence for this project.

GPU 1.50 adds a checked public module load before the existing checked init/pool
sequence. Every nonzero module code skips Net and DNS while the independent
Java random-source observation still runs. Durable module begin/return-code
markers distinguish this step from Net initialization. It is a repair
hypothesis until actual console evidence establishes the result. No resolver,
JVM, Java fixture, graphics backend or existing account is changed.
