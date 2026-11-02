# GPU1.53 returned home after a worker deadline

Actual153/run2093572 is incomplete and rejected. The user reported a return
home, but the worker did not join before the unchanged120-second deadline.
Summarycode60 and a stage0/code60 shell-exit request are preserved; this is
not clean VM completion and is not a successful TLS test. The fault file is
empty and the user did not report a crash.

The exact package was605093888bytes, SHA-256
`7cc82dc8da38f0d1bc7d4cea7174e3198e602a89a9779e9a1677414e7928b4aa`,
build UUID `133e47bd-662f-4a1c-a6e9-7ae0b1560296`.
The formal receipt is
`D:/PS4-Java-Builds/gpu-window-console-1.53/run-20261020T205423957913Z/console-receipt.json`.
`artifacts/gpu-window-console-1.53-partial.json` derives the preserved partial
result without promoting capability. Collection completed and FTP is closed.

The last functional stage was `Minecraft entry Main invoke`, in the existing
unchanged official-client missing-options fixture. No Java NETWORK, EC or TLS
invocation occurred. Because the worker was unjoined, the deliberately minimal
summary has none of those components. Four detailed phase messages arrived
after the shell-exit request; the final saved record was phase984. No successful
DestroyJavaVM or full session result is established.

The raw capture, including the matching2.38MB class diagnostic, is
`D:/PS4-Java-Builds/gpu-window-console-1.53-preflight/run-20261020T204334511839Z/`.
Its last JVM timestamp is112.227s; the earlier accepted152 diagnostic ended at
106.175s. These are JVM log timestamps, not end-to-end performance benchmarks.
Transient class-loader/method-handle exceptions in that log alone do not
identify an application fault or justify a speculative runtime patch.

Both traces contain tens of thousands of detailed VM phase writes. The native
observer fflush/fsyncs each stage. The next candidate samples only repeated
canonical phase diagnostics while retaining all other checkpoints. Host replay
preserves every non-phase event and reduces38099→791 and37178→758 Java-stage
events. This is evidence of fewer proposed writes, not a measured target
speedup or proof that logging was the only delay. The VM, Java tests, payloads,
deadline and complete receipt requirements stay unchanged.

Accepted152/run2098680 remains the baseline. Do not repeat153 or accept a
home-screen return as proof of TLS. GPU154 requires a fresh exact package/run
receipt. Native Play, external HTTPS, production trust/entropy policy, account,
game/world, Fabric, JIT and performance remain unverified.
