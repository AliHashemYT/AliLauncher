# Java LWJGL core integration — Diagnostics 1.33

The successful 1.31 PS4 run established Java JAR reads and system class loading.
Diagnostics 1.32 adds the next connection: actual LWJGL 3.3.1 Java classes calling
the source-built native core through the same embedded Java 17 Zero VM.
**Diagnostics 1.33 passed all eight actual Java-to-LWJGL core groups on the
physical PS4 (result 255). VM destruction returned zero and the user confirmed
normal Circle exit. Native Play remains locked.**

Hardware run `1791575896067-71-1471864` is bound to its delivered package,
1,145 preserved inputs and retained FTP files in
`artifacts/console-launch-1.33-success.json`. The typed hook requested and
received a real JNI 1.8 environment, recorded upstream JNI 1.6, and returned
JNI 1.8 to the built-in loader. No Java exception remained. The receipt validator
also rejects 32 malformed, partial or out-of-order results. The earlier 1.32
failure and its clean recovery remain recorded separately below.

The retained hardware run `1791574792832-67-1681510` completed native OnLoad with
a valid VM/environment and upstream return JNI 1.6 (`65542`). Java library
initialization then returned `UnsatisfiedLinkError`; the probe released its
local frame and the VM shut down with result zero. The earlier Java NIO and JAR
checks passed. `artifacts/console-launch-1.32-failure.json` binds this failure
and clean recovery to the delivered package and 1,141 preserved inputs.

Pinned `NativeLibraries.c` rejects built-in libraries below JNI 1.8. Diagnostics
1.33 corrects the typed adapter: request a real JNI 1.8 environment, run the real
upstream initializer, retain its JNI 1.6 result, and declare JNI 1.8 only after
both checks succeed. Unexpected initializer results remain failures. This does
not alter upstream LWJGL code or fabricate a VM/environment. The 1.32 sources,
reports and inputs remain unchanged; the corrected adapter is in `v133/`.

The corrected 1.33 adapter passed **12 real desktop JNI cases and 186 checks**,
including reproduction of the original adapter's version rejection and successful
memory calls through the corrected hook. Its package passed structural validation
and **86 emulator guard checks**. It is uploaded and read-back verified at
`/data/pkg/PS4-Java-Diagnostics-1.33.pkg`, with SHA-256
`99902ba37ed9bfd2c2429ccedf3cf1930111f8c6356fc5b2410321d2929fb19f`.
The package's hardware result is verified by the retained receipt above.

The private LWJGL JAR adds an explicit `Platform.ORBIS` and a bounded built-in
library route for `lwjgl`. It keeps `os.name=Orbis`; it does not impersonate a
desktop operating system. Original `MemoryAccessJNI`, `MemoryUtil` and `JNI`
class bytes remain intact, alongside upstream resources and license notices.
GLFW and OpenAL loads remain unavailable. The production probe is loaded by the
system class loader from this JAR, preserving its package access and checking
the code-source URI of the actual core classes.

The probe requires eight completed groups (result **255**): platform/version,
calloc/realloc and preservation, seven native memory types, overlapping move and
array operations, a real allocator function-pointer downcall, aligned memory,
JNI global references, and JNI version. Allocations and references are released
in `finally` blocks. The allocator option is
`-Dorg.lwjgl.system.allocator=system`. Thread-local function-table installation
and Java OpenGL/audio calls are later milestones.

`MemoryUtil` needs `sun.misc.Unsafe`. The new runtime image therefore includes
`jdk.unsupported`, compiled from nine pinned BSD OpenJDK source files. The image
contains twelve new module classes, preserves 6,431 base resources, and changes
only the two module-resolution metadata classes in `java.base`. Two independent
jlink runs produce identical images. No host runtime classes are copied into
the candidate. The existing bootstrap JAR and NIO/JAR probes stay in the VM.

The isolated native candidate contains **1,818 JNI bindings**: all 251 working
bindings plus 1,565 actual LWJGL JNI exports and typed load/unload hooks. A private
copy of `common_tools.o` renames upstream initialization symbols, so the typed
hook can forward the actual VM to the real initializer and record its result.
The other native archive members remain byte-identical. In the VM archive,
502 members remain unchanged; only the registry and image-size gate change.
All candidates strict-link with no unresolved symbols.

The same-VM runner verifies the JAR hash before VM creation and again before
loading the Java probe. It records bounded exception class names, releases local
frames, preserves pre-existing caller exceptions, and returns to VM destruction
on probe failure. Success reporting requires result 255, completed JNI calls,
one valid real OnLoad, clean frames, and successful VM destruction.

**PC results:** twelve real Java 17/JNI cases and 186 checks passed. A private
desktop native library uses the production typed hook and actual upstream
initializer; the production Java probe is unchanged. Negative cases cover hash,
length, relative path, caller exception, missing/wrong-origin/malformed JAR,
wrong platform, allocator and native-library failures. Partial success and
malformed exception output are rejected; formatter canaries remain intact.

**Packaging/emulator results:** PKG signature/hash, extraction, SELF/TLS and
payload validation passed, followed by 86 shadPS4 guard checks. The emulator's
incompatible signal context prevents VM creation. These checks prove guarded
startup and pending results, not PS4 Java execution.

The 58,982,400-byte package is uploaded and read back with matching SHA-256:
`c8f44f1a183889ebb9b6b354f43380eb8cc9cd13d17faf1766d4e59725d03972`.
Its remote path is `/data/pkg/PS4-Java-Diagnostics-1.32.pkg`. Installation,
launch and Circle exit remain manual. Source/tool/report inputs are preserved
under `D:/PS4-Java-Builds/diagnostics-1.32/preserved-inputs/`.

Build order:

```powershell
python native/openjdk/build-unsupported-image.py
python native/lwjgl/build-java-port.py
python native/lwjgl/build-runtime-candidate.py
python native/lwjgl/build-runner.py
python native/lwjgl/test-java-runner.py
python native/lwjgl/build-console-candidate.py
python native/lwjgl/test-console-candidate.py
python native/lwjgl/stage-console-candidate.py --validate-only
```

For the corrected 1.33 derivative, use the corresponding
`build-runtime-candidate-1.33.py`, `build-runner-1.33.py`,
`test-java-runner-1.33.py`, `build-console-candidate-1.33.py`,
`test-console-candidate-1.33.py` and `stage-console-candidate-1.33.py` scripts.
The existing source-built image and private Java JAR are unchanged.

Package/delivery builders refuse existing destinations and remote filenames.
Preserve previous builds before rebuilding. Historical 1.31 reports and inputs
retain their original scope. The new build evidence's `zeroBuild` and NIO fields
describe baseline checks; `actualLwjglRuntimeCandidateBuild` and
`actualRuntimeImage` identify the linked derivative.

After a hardware run, retrieve its exact retained directory with the existing
FTP reader, then use `native/lwjgl/record-console-1.33.py`. The recorder requires all
previous Java/NIO/JAR results plus exact LWJGL fields and ordered startup,
initialization, invocation, destruction and shell-exit markers. A successful
core probe does not establish complete LWJGL, Java OpenGL, Minecraft world
loading or gameplay performance.
