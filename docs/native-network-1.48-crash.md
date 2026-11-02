# GPU 1.48 DNS crash evidence

The user reports a crash. Three stable exact-build traces, runs `1704255`,
`1730502` and `1816359`, all stop at `Java DNS invoke`. They have no completed
summary, DNS return or VM-destroy marker. Each reaches the official Minecraft
entry fixture's required-options and loader-closed markers first.

The selected formal receipt for run `1816359` rejects the run:
[gpu-window-console-1.48-partial.json](../artifacts/gpu-window-console-1.48-partial.json).
The additional [raw observation](../artifacts/network-prerequisites-1.48-crash-observation.json)
binds all three preserved traces. Returning from the native random-device call
does not establish its success because its status was not saved before the
crash. The Java NativePRNG group was not reached. No new network or entropy
capability is accepted; 1.47 remains the accepted baseline.

The pre-JVM fault files are empty, which does not exclude a JVM-phase native
fault. A successful FTP parent listing found no `hs_err_gpu1.48.log`; the
version-level diagnostic absence is saved under
`D:/PS4-Java-Builds/gpu-window-vm-error-1.48/run-20261020T051914144262Z/`.
There is no captured fault instruction or confirmed root cause.

Static inspection found a concrete initialization gap. The actual 1.48 ELF
imports `sceNetGetDnsInfo`; the libc resolver calls it while obtaining DNS
configuration. The ELF does not import `sceNetInit`. The public
[OpenOrbis network interface](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/master/include/orbis/Net.h)
provides the typed initialization and pool APIs. The 1.49 candidate adds their
checked call sequence before DNS. Nonzero initialization or failed pool
creation skips DNS and preserves the native codes; the independent Java
random-source group still runs. It releases its owned pool without globally
terminating the network service. This is a repair hypothesis pending hardware
evidence, not a claim that the missing initialization caused this crash.

The source review also noticed that the PS4 branch of musl's resolver
configuration function leaves its optional search string untouched. That is a
separate concern: the current dotted probe hostname clears the search string
in its caller. It is not established as this crash's cause and is not changed
by 1.49. No upstream source, frozen 1.48 files or prior evidence were edited.
