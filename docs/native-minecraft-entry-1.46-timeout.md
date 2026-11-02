# GPU 1.46: Java startup followed by an entry-test deadline

The user reports a normal return home. Run `2159565`, build
`8d3985a1-dc52-4355-866a-3095aea5fcac`, binds to the delivered 1.46 package
SHA256 `54b0b4b88d7081fb37643912140542bf02b3e00226a24a307585ffcb2c021aca`.
Stable raw records were retrieved twice and retained at
`D:/PS4-Java-Builds/gpu-window-console-1.46-preflight/run-20261019T212405990412Z`.

The trace contains all ten runtime startup gates and a returned JNI VM creation.
It reaches the earlier Java fixtures, then `Java MINECRAFT ENTRY invoke`.
There is no entry-return or VM-destruction marker. The watchdog emits
`worker-not-joined` and `shell-exit-request`, both stage0/code60, after its
120-second budget. The fault record is empty. The summary explicitly says
workerJoined false and does not contain the unfinished worker's subresults.

The formal original receiver retains and rejects this record. Its generic
reason is `Minecraft library result fields`, because its parser expects those
fields even when the worker has not joined. Its actual receipt is
`D:/PS4-Java-Builds/gpu-window-console-1.46/run-20261019T213627708893Z/console-receipt.json`.
The [derived negative evidence](../artifacts/gpu-window-console-1.46-rejected.json)
uses the bound original raw summary/trace and records the precise deadline.
No success receipt, 312-assertion pass or clean VM shutdown is inferred.

The optional class diagnostics end around 57.102 seconds at the entry fixture's
initialization; they do not show official Main loading. A second interpreted
full-file SHA of the 23 MB client is a suspected cost, rather than a proven
sole cause. Windows Java17 interpreter/reference timings are not console
benchmarks. GPU1.47 keeps the complete SHA/size check, performs that second hash
natively during Java invocation and adds ordered checkpoints to locate further
delay. It retains the same 120-second deadline and all earlier fixtures.

This run establishes progression beyond the earlier heap-policy refusal. The
last fully accepted session remains 1.44/run2146025. Native Play, successful
Minecraft startup/world/Fabric, JIT and game performance remain unverified.
