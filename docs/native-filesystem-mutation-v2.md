# Native filesystem mutation repair

GPU1.42 reached the source ZIP provider but failed at missing `mkdir0`.
Inspection of the pinned ZIP provider's default create/sync/close path also
requires directory removal, unlink, rename, chmod and no-follow metadata.
The six adapters in `native/nio-mutation-v2` implement the generated OpenJDK17
BSD JNI signatures without changing source Java classes or the VM archive.

The actual target archive compiles against OpenOrbis0.5.4 public declarations.
mkdir/rmdir/unlink/rename execute once; chmod and lstat have at most four
EINTR attempts. Encoded native errors and POSIX `-1`/kernel TLS errno are
handled separately. The lstat result uses the existing explicit120-byte Orbis
view, guards, field/time/type validation and fourteen Java attribute fields.
The adapter restores kernel errno after resolution, success and failure.
Pending JNI exceptions prevent filesystem mutation. Failed metadata is not
published.

The first independently compiled adapter/reference (`native/nio-mutation-v1`)
passed211 PC checks. Its full-runtime link rejected the proposed direct lstat
import: `liborbis-compat-audio.a(orbis_stat.o)` already defines lstat and writes
the SDK libc layout. A private libc copy omitting `lstat.lo` did not remove
that separate definition. The failed output and original sources are retained;
that private archive is not used by the selected repair.

The selected v2 leaves libc and the graphics compatibility archive unchanged.
It finds an already-loaded module whose `sceKernelStat` export matches the
actual imported kernel entrypoint. It resolves `lstat` from that same module,
checks bounded module information, segment containment and executable memory
protection, and caches only a validated successful pointer. It does not load
or unload a firmware module, modify memory permissions or fall back to the
process's interposed lstat. Failure raises the supplied UnixException.
The module ABI follows the public SDK structure already used by the GPU
resolver. This remains a candidate until actual console ZIP execution passes.

PC evidence:

- [nio-mutation-build-v2.json](../artifacts/nio-mutation-build-v2.json): six
  target implementations and their exact pinned JNI declarations.
- [nio-mutation-reference-v2.json](../artifacts/nio-mutation-reference-v2.json):
  425 checks of production validation, kernel decoder/resolver bodies and real
  desktop JNI calls using source-built Unix attribute/exception classes.
  Includes malformed module lists/metadata, stale or invalid function pointers,
  canaries, interruption bounds, errno restoration, pending exceptions and a
  real Windows create/rename/unlink/rmdir lifecycle through the injected kernel
  boundary. It does not execute the PS4 kernel on Windows.
- [hotspot-nio-mutation-v2.json](../artifacts/hotspot-nio-mutation-v2.json):
  full current-runtime strict link; all4417 earlier entries preserved and6
  added, for4423 total. Existing VM/image, compatibility archive and firmware
  dependencies remain unchanged. TLS is4608 bytes/alignment32.

The implementation is independent Orbis glue, rather than copied upstream
native bodies. The existing headers and source dependencies retain their
original notices. The pinned OpenJDK contract is commit
`4393b4c31a406bdf46aea1c092c1828846a5b962`.

Commands (completed, do not rerun into existing canonical reports):

```powershell
python native/nio-mutation-v2/build.py
python native/nio-mutation-v2/test.py
python native/nio-mutation-v2/build-runtime.py
python native/mutation-diagnostics-v143/build-session.py
```

The narrow default ZIP lifecycle is the target. Cross-filesystem copy, owner
lookups, links, all POSIX options, secure entropy, Minecraft startup, JIT and
gameplay performance are not established by the PC reference.
