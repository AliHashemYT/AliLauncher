# GPU1.43 held before delivery

The425 native/JNI/resolver PC checks and executable/package checks passed,
but a further pinned-source audit found a missing dependency in the default
ZIP URI path: `ZipFileSystemProvider.newFileSystem(URI, Map)` calls
`UnixPath.toRealPath`, requiring `UnixNativeDispatcher.realpath0(long)`.
The actual4423-entry table lacks that method.

The staging process was stopped before its validation proof, preservation or
FTP phase. There is no1.43 delivery receipt and the user was not asked to
install it. Do not upload this known-incomplete candidate. Preserve all
completed PC evidence and package bytes; prepare a new revision containing
the additional implementation and tests.

Canonical hold: [gpu-window-hold-1.43.json](../artifacts/gpu-window-hold-1.43.json).
The existing old native canonicalizer's historical resolution failure is not
a working realpath backend. Further implementation must preserve existence,
directory and link semantics rather than returning an unchecked normalized
path. GPU1.41 remains the accepted console baseline.
