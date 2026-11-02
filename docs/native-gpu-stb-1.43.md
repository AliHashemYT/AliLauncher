# GPU1.43 native filesystem candidate

This revision keeps the complete GPU1.42 automatic workload, source-built
seven-module ZIP image, HotSpot Zero archive, Java fixture JARs, and
graphics/input/audio libraries. It repairs six missing filesystem JNI methods:
mkdir0, rmdir0, unlink0, rename0, chmod0 and lstat0. GPU1.41 remains the
accepted console baseline;1.42's clean exit did not satisfy its ZIP gate.

Build `4daf0f36-1e44-46ad-b4bd-cd6d55104272`. Source executable SHA256
`71b06ec6d4c0ebc318206afcd3ed379b0a7a63d50e4a6c6cf14a021625ca6d12`,
144827856 bytes. Source/session:
[gpu-java-window-build-1.43.json](../artifacts/gpu-java-window-build-1.43.json).
This identity is not a package hash or hardware result.

Read [native-filesystem-mutation-v2.md](native-filesystem-mutation-v2.md)
for the kernel ABI, checked lstat resolver and425 PC checks. The selected
repair changes neither libc nor the graphics compatibility archive. All4417
earlier static native entries are preserved, with6 added for4423 total.

PC executable checks establish72479 inspected conditions,4423 JNI mappings
and8846 pointer relocations, with the existing static legacy verifier,
native/Java session order, graphics retention, VideoOut startup, input/audio
lifecycle, scoped semaphore routing and4608-byte TLS layout. The negative
receipt schema rejects1137 malformed cases, including50 ZIP-specific cases;
the immutable preservation reference passes5 checks. These are PC checks.

The source metadata preflight compares the exact native-only delta and runs
the original immutable gate against the real historical1.42 package. It never
relabels that package or invents a successful1.42 hardware receipt. Packaging
and fresh full staging are independent of the preflight's recorded-input
cache. Current original package notice prose is historical; these source and
native-build receipts specify the actual new revision's scope.

Selected tools:

```powershell
python native/mutation-diagnostics-v143/build-session.py
python native/gpu/stb-runtime-v143/test-session-link-v3.py
python native/mutation-link-checks-v143/test-verifier-link-v2.py
python native/mutation-diagnostics-v143/preflight.py
python native/gpu/window-delivery-v143/package.py
python native/gpu/window-delivery-v143/stage-mutation-v1.py --upload --host 192.168.1.18 --port 2121
```

Do not rerun completed commands into existing reports. Stage/upload must finish
before claiming delivery. Only after delivery should the user manually install
and launch the automatic probe once, with no typing/mouse exercise. No remote
PS4 control. Use FTP to preserve the matching build/run logs, then the formal
`native/gpu/window-delivery-v143/record.py` with the real run ID and a normal
exit flag only after user confirmation. ZIP acceptance still requires all
previous gates and javaZipfs code0/result32. Future derivation helpers live in
`native/mutation-evidence-v143`; they have not produced a target result.

Native Play stays locked. No Minecraft menu/world, Fabric session, JIT, shader
pack, game performance, broad POSIX/ZIP conformance, secure entropy, DNS/TLS,
or repeated stability claim follows from this candidate. The private package
and historical reproducibility/license limitations remain explicit.
