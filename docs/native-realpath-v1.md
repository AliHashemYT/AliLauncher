# Checked absolute path canonicalization

The pinned ZIP URI provider requires `UnixNativeDispatcher.realpath0(long)`
after creating/opening an archive and again during filesystem removal.
The actual GPU1.43 registry lacked that native. Its completed PC package is
held before upload; no additional console test was requested.

`native/nio-realpath-v1` adds one generated-signature JNI adapter and a bounded
absolute path canonicalizer. Every ordinary path component is checked through
the existing guarded no-follow lstat adapter. A nonfinal prefix must be a real
directory. Missing prefixes fail even when a later `..` could lexically erase
them; `/file/..`, `/file/.` and trailing slashes on files fail with ENOTDIR.
Repeated slashes, existing `.`/`..` components and UTF8 filename bytes are
handled without an unchecked lexical-success fallback.

Symbolic links return ENOTSUP because readlink has not been ported. Relative
native inputs return EINVAL; the pinned Java caller supplies `toAbsolutePath`.
This is partial realpath support for absolute paths containing no links, not
complete POSIX realpath or a claim that no symlinks exist on the PS4.
Input/output buffers must be separate. Filesystem races are not made atomic.

The [target build](../artifacts/nio-realpath-build-v1.json) compiles the actual
JNI descriptor `(J)[B` with the pinned Java17 and OpenOrbis headers. The
[desktop reference](../artifacts/nio-realpath-reference-v1.json) passes1618
checks, exercising the production traversal body and actual JNI byte arrays,
source-built UnixException values, pending-exception preservation, UTF8, path
bounds, malformed prefixes and cleanup. Metadata is injected. Unix attributes
classes are included in the host patch but this test does not exercise their
fields; the425-check mutation reference covers those separately.

The [strict runtime](../artifacts/hotspot-nio-realpath-v1.json) preserves all4423
previous registry rows, the six mutation adapters, VM/image, libc and graphics
archives, and adds one realpath entry for4424 total. It does not use the old
firmware canonicalizer that failed to resolve its backend on historical
hardware. No firmware module is loaded or copied for this implementation.

[Known dependency audit](../artifacts/zipfs-known-native-closure-v1.json)
records21 reviewed Unix dispatcher names and pinned source call-site anchors:
GPU1.42 misses7, held1.43 misses realpath0, and1.44 contains that reviewed set.
This is a name-presence check over reviewed paths, not an exhaustive call
graph, complete runtime closure or successful target ZIP behavior.

Completed commands:

```powershell
python native/nio-realpath-v1/build.py
python native/nio-realpath-v1/test.py
python native/nio-realpath-v1/build-runtime.py
python native/realpath-diagnostics-v144/build-session.py
python native/realpath-diagnostics-v144/audit-known-closure.py
```

The selected actual executable checks72482 conditions,4424 JNI mappings and
8848 pointer relocations. The prior verifier, audio/input/window startup and
TLS checks pass;1137 malformed receipt checks and5 preservation tests also
pass. Target ZIP lifecycle, native Play, Minecraft, Fabric, JIT and gameplay
performance remain unverified until separate console evidence is collected.
