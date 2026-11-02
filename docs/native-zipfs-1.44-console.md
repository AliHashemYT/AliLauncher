# GPU 1.44: source ZIP provider accepted on PS4

The actual package completed its combined workload on the console. The user
confirmed return to the home screen. The receiver checked the complete frozen
input closure, exact package/readback hash, build UUID, run identity, typed
summary, trace order, driver identity and empty fault record before accepting it.

- Version/title: GPU 1.44, PSJV00003
- Build: be792b0d-7f51-46f5-84b0-2f9bf690d68e
- Accepted run: 2146025
- Package SHA-256: e9771bf0d540406a0a606c3c22747b3228ae933f3d7a6912320e7fc09dffce54
- Receipt: D:/PS4-Java-Builds/gpu-window-console-1.44/run-20261019T185714589466Z/console-receipt.json
- Derived evidence: artifacts/gpu-window-console-1.44-success.json
- Progress: artifacts/launcher-progress-zipfs-1.44-success.json

All 304 selected Java assertions and 19 management checks passed. The new 32
checks cover the source-built jdk.zipfs provider's platform-loader identity and
two archive creation, directory, UTF-8 write/read, reopen, close and deletion
cycles. The six native mutation adapters and checked absolute realpath adapter
therefore supported this actual workload. Symbolic links remain unsupported;
this is not full filesystem or ZIP conformance.

The previous GPU/window/font, input-polling and nonzero real PCM output gates
also passed: Java GPU result 511, 13 acknowledged native/Java/font flips, closed
ports, joined worker, DestroyJavaVM returning zero and shell-exit code zero.
Audibility was not separately requested or confirmed for this run.

Raw records from a second run, 1670515, were also preserved in the preflight
capture. The accepted package-bound receipt is specifically for 2146025. No
claim of repeated long-term stability follows from those two observations.

GPU 1.42's missing mkdir JNI failure and the held-before-upload 1.43 candidate
remain preserved. This result supersedes their ZIP acceptance status without
rewriting their original reports. The runtime is still HotSpot Zero, without
C1/C2 JIT. Actual Minecraft startup, a world, Fabric, DNS/TLS, secure entropy
and gameplay performance remain unverified; native Play stays locked.
