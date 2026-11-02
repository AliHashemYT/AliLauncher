This creates a private embedded OpenAL candidate from the immutable Diagnostics
1.41/STB runtime. It adds exactly three genuine provider bindings, taking the
table from 4,276 to 4,279 entries, and permits only the additional
`JNI_OnLoad_lwjgl_openal` library initializer. The table preserves every previous
name/address expression, and the private HotSpot archive preserves all 503
non-registry members byte-for-byte. Capacity stays at 8,192.

```
python native/lwjgl/openal/embedded/build.py
python native/lwjgl/openal/embedded/test-registry.py
python native/lwjgl/openal/embedded/test-thread-destructors.py
```

The strict link uses the exact complete 1.41 app/JVM command, with the new private
registry/table, actual static provider and immutable OpenAL AudioOut archive.
The original SDK CRT, corrected split TLS linker layout and verified 1.41 PCM
object remain in place. The linked executable contains all 4,279 real JNI symbols
and a single TLS program segment. No duplicate-symbol suppression is used.

Two compatibility dependencies are selected from the pinned public
`orbis-compat` source archive instead of linking its broad interposer archive:

* `orbis_sysconf.cpp` supplies the actual native CPU-count query/fallback.
* `orbis_thread_atexit.c` supplies the SDK's missing `__cxa_thread_atexit_impl`
  through real pthread-key destructor registration, reverse-order callbacks and
  allocation release. A private copy adds one error check: failed key creation
  must stop before accessing an unowned key. Its upstream MIT notice is retained.

The initial broad compatibility archive caused an actual `abort_message`
collision with SDK libc++abi. Selecting only these required source files fixes
that dependency conflict while retaining the existing abort and TLS providers.
The link map records those providers; original archives and source files remain
untouched. This is dependency selection, not suppression of duplicate errors.

The production resolver reference passes 22,285 checks across table sizes 3,
4,096, 4,276, 4,279 and 8,192, including rejected names/handles/publication
replacements, every lookup, and concurrent worker reads. Those tests supply
function addresses and never execute target JNI.

The exact private destructor implementation separately passes real PC pthread
worker tests: twelve callbacks execute on their registering workers in reverse
order and all entries are released. Failed key acquisition, allocation and
arming each stop safely. These are PC tests, with failure responses supplied;
they establish no target thread-teardown or audio result.

Still pending: running this full JVM/AudioOut layout on PS4, invoking the Java
probe through the embedded VM, confirming actual PCM/cleanup and normal exit,
and independently establishing audibility. The native destructor helper has
no initial-thread process-exit hook and assumes a static DSO lifetime. Explicit
OpenAL context/device cleanup and joined workers remain necessary. The link
does not prove SELF packaging or executable TLS behavior on the console.

Reports are `artifacts/openal-embedded-runtime-build.json`,
`artifacts/openal-embedded-registry-reference.json`, and
`artifacts/openal-embedded-thread-destructor-reference.json`. No PKG is created
or uploaded by these recipes; there is no console control or gameplay claim.
