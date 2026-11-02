# net/NIO initializer port

Run from the project root with the pinned public OpenOrbis, LLVM and OpenJDK
dependencies already present:

```
python native/nio-init-v1/build.py
python native/nio-init-v1/test-reference.py
python native/nio-init-v1/build-runtime.py
python native/nio-init-v1/test-registry.py
python native/nio-init-v1/build-session.py
```

Each builder refuses to replace an existing canonical report and writes a new
private build directory on D:. Successful receipts bind their exact inputs.
Historical runtime recipes are reused with explicit deltas; these scripts do
not establish a clean reproducible build of the entire older runtime stack.

Seven actual native bindings supply initialization needed by the management
buffer-pool query. The OpenJDK function bodies are extracted from pinned source
with original GPLv2/Classpath notices. The net capability probes use real POSIX
calls on target, with IPv6 explicitly disabled by the upstream configuration
branch. The FileChannel page query uses the existing runtime backend. No other
socket, DNS, channel I/O, mapping or TLS operations are registered here.

The reference test calls the actual C bodies through real host JNI while OS
operations are injected explicitly. The separate production registry test uses
injected addresses which are never called. Fresh final ELF checks inspect the
actual 4,347 mappings and 8,694 pointer relocations. None of these PC checks is
a substitute for the console's complete management/GPU/audio/shutdown receipt.
