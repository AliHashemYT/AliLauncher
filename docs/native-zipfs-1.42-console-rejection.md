# GPU1.42 console rejection

The user reported a normal return home. That observation is consistent with
the saved trace, but the combined test failed. Accepted baseline remains
GPU1.41/run2087140.

GPU1.42 build `9d2232fa-7906-4c55-9c62-089dff682163`, run `2063488`,
package SHA256 `498f3728340330bc980783d7bf5d5695f6148f6695a21da1efe2a04d1ab7ab99`.
The formal receipt is
`D:/PS4-Java-Builds/gpu-window-console-1.42/run-20261019T162658180202Z/console-receipt.json`.
It rejects the run with `ZIPFS did not complete`. The final trace requests
shell exit at stage6/code92. The Java worker joined and VM destruction returned0.

The class diagnostic, SHA256
`67740fff1ff9435dcec886bfac71afbbfc80bb5ff110804e442e749ba213bae8`,
records an `UnsatisfiedLinkError` for
`void sun.nio.fs.UnixNativeDispatcher.mkdir0(long, int)` while the unmodified
`ZipfsRuntimeProbe` creates its temporary directory. The ZIP result is
code92/result0. The source provider loaded from `jrt:/jdk.zipfs` before this
failure. The earlier selected Java workloads and GPU/audio/input tests have
successful subrecords; the failed combined run is not promoted to success.

Canonical negative evidence:
[gpu-window-console-1.42-rejected.json](../artifacts/gpu-window-console-1.42-rejected.json).
The original delivery and all raw records remain unchanged. Derivation:
`python native/zipfs-evidence-v142/record-rejection.py` (already completed).

This identifies a missing native method, not a console crash or proof of a
working ZIP/JAR lifecycle. GPU1.43 is a separate native filesystem repair.
