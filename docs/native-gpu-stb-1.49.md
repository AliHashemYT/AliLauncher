# GPU 1.49 candidate: checked native network setup

GPU 1.48 crashes during its new Java DNS invocation with no completed result.
See the [saved evidence](native-network-1.48-crash.md). The accepted combined
baseline remains 1.47/2134494, including real official-client entry validation,
312 selected Java assertions, 19 management checks, graphics/font/input/PCM,
the 128 MiB Zero profile and clean VM/application exit.

This candidate keeps the 1.48 VM, seven-module image, 4424-entry JNI registry,
59 compiled Java runtime payloads, GPU/input/audio, stacks and 120-second
worker deadline. One native session object is replaced. Main/bootstrap/fault
sources change only version/build identity. The new object explicitly calls
the pinned public SDK's `sceNetInit`, creates a 256 KiB network pool, and only
then invokes the unchanged Java DNS method. Any nonzero init code or negative
pool ID prevents that DNS call and produces a failed result. No guessed
already-initialized code is accepted.

The owned pool is released after DNS returns, including a Java exception.
The public SDK declares its destroy API void, so evidence records that the
call returned without inventing a successful cleanup return code. No global
`sceNetTerm` is called. Java's independent explicit SUN NativePRNG test still
runs after an ordinary setup failure. Durable markers save the native random
status, init code, pool ID and release call before summary generation, reducing
lost evidence if another native fault occurs.

Nineteen host/JNI cases cover the unchanged random/error paths, Java failures,
nonzero init, failed pool creation, zero/large valid pool IDs and skipped DNS.
The target Java JAR is byte-for-byte unchanged. The copied random-device helper
differs only in LF/CRLF line endings; both the original byte inequality and
normalized equality are preserved in reports. No deterministic provider is
added to the target. The original host wrapper's missing type include failed
compilation; a separate recipe includes the real SDK network header and passes.

The receiver passes 248 new component grammar/failure cases alongside 1203
retained session-schema checks. The final ELF retains all old undefined imports
and adds exactly the three initialization/pool APIs, with actual call sites.
Existing compiled registry, dispatch/input/audio/shutdown/TLS-ABI checks pass.
TLS-ABI refers to thread-local storage, not HTTPS. These PC references do not
prove the crash repair, firmware setup, DNS or random-source behavior on PS4.

All previous workloads and the original eight DNS/twelve NativePRNG assertions
must pass with joined worker, VM destruction and clean exit before the complete
session is accepted. Operational random checks do not certify entropy strength.
No credentials, account changes, HTTP/TLS requests, game/world arguments or
physical input exercise are added. The separately prepared EC module remains
outside this package. Native Play, authentication, gameplay, Fabric, JIT,
performance and public-release source/license qualifications remain pending.
