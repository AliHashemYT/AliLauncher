This adds a genuine static OpenAL Soft provider to LWJGL 3.3.1's Orbis Java route.
It preserves the verified core JAR and the official AL/ALC generated classes,
except for recompiling ALC and its nested classes to select the new provider.
Every other official OpenAL JAR entry remains byte-identical.

`OrbisOpenALLibrary` loads the built-in name `lwjgl_openal`. It holds an opaque
process-lifetime token, rejects closed/heap/unterminated names, and uses a bounded
native lookup. Lookup returns the actual linked OpenAL Soft `alcGetProcAddress`
table entries for AL and ALC. No desktop loader, fabricated function address or
success implementation is substituted. `JNI_OnLoad_lwjgl_openal` checks the real
VM's JNI 1.8 interface, as the embedded Java 17 built-in loader requires.

LWJGL OpenAL's generated Java API uses the existing generic core JNI `invoke*`
functions. Therefore this integration requires only three new built-in bindings:

* `JNI_OnLoad_lwjgl_openal`
* `Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup`
* `Java_org_lwjgl_openal_OrbisOpenALLibrary_moduleHandle`

Build and test from the repository root:

```
python native/lwjgl/openal/build-java.py
python native/lwjgl/openal/build-native.py
python native/lwjgl/openal/test-java.py
```

The Java compatibility probe obtains real capabilities, opens the registered
SYSTEM MAIN backend, creates/makes current an OpenAL context, uploads bounded
mono S16 samples, verifies their native metadata, and starts/pauses/resumes/stops
an actual source. Its `finally` block detaches/deletes the source and buffer,
clears/destroys the context, closes the device and releases the provider. Results
name these observed operations explicitly; they do not use a fabricated mask.

The PC test invokes that probe through official desktop core JNI into the real
source-built AudioOut backend and supplies typed public firmware responses. It
checks actual nonzero mixer PCM, single worker ownership, stable submitted memory,
and zero retained ports/buffers. Explicit and automatic initialization and the
observed native open failure `0x809b0001` are separate JVM cases. This executes no
PS4 firmware and proves no audibility. The native provider strictly links with
the immutable Orbis AudioOut archive, but is not packaged or executed.

The next embedded integration must make a private copy of the verified 4,276-entry
STB/frame registry, allow only the new OnLoad name, append these three real linked
addresses (4,279 entries), and preserve all other entries and VM member hashes.
The existing 8,192-entry capacity suffices. The combined JVM/AudioOut application
must then link the AudioOut archive's public compatibility/TLS dependencies and
add the derivative OpenAL JAR to its verified classpath. This combined layout is
not established by the standalone native link. Console runs must independently
record native port acquisition, actual submitted PCM, cleanup and visible exit.
Audibility and Minecraft sound remain separate pending results.

Public dependencies stay pinned: LWJGL commit
`ad602750ad87939276d1889b28a757061e90715b` (3.3.1, BSD license), and OpenAL Soft
commit `dc7d7054a5b4f3bec1dc23a42fd616a0847af948` (1.24.3, GNU Library GPL v2 or
later plus retained per-file/PFFFT terms). The AudioOut archive is unchanged at
SHA-256 `eedddb1b7ff5a64823e4532955208dbd9f66b408e5529571fbad280bd7f34f2b`.
The original source archives, SDK headers and license notices remain dependencies;
there is no Sony SDK or proprietary implementation in this addition.
