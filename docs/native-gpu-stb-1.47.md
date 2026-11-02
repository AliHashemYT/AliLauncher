# GPU 1.47 candidate: native full-file hash and entry checkpoints

The real 1.46 run started Java, passed runtime gates 1 through 10 and reached
the official-client entry fixture. The 120-second worker deadline then ended
the app before that fixture returned. The worker was not joined and no VM
destruction was recorded. The user's return home does not establish a full
session pass. The accepted baseline remains 1.44/run2146025.

This revision keeps the same 128 MiB HotSpot Zero VM, source module image,
4424-entry registry, native graphics/input/audio and earlier Java fixtures.
The entry fixture still checks the complete separate official client against
23028853 bytes and SHA256
`56b71336d2b4fdffd197f56595b0da93e32a946f78f382a299b8f4b92758bb0f`.
Its second full-file hash now calls the existing native streaming SHA code
through two explicitly registered private JNI methods. It does not reuse a
cached success or skip verification. Both callbacks are unregistered after
the invocation; the expected file path is limited to the session's client.

Eight ordered checkpoints locate path validation, native hashing, loader/class
resolution, Main invocation, the exact missing-options response and loader
closure. All eight original assertions remain. No credentials or world
arguments are supplied; the client stays outside the PKG. The 120-second
deadline is unchanged, and no keyboard/mouse exercise or remote control is
needed. Checkpoints will identify any remaining native delay rather than
assuming the interpreter hash was the only cause.

Host evidence: the actual production JNI wrapper and official client pass
normal and interpreter execution; nine additional cases reject altered client
bytes, absent/wrong-sized input, parent shadowing, wrong results, exceptions,
wrong checkpoint ordering, duplicate hashing and a different native path.
The actual file helper passes 23 padding/buffer-boundary, complete-client and
read/close/length/digest/null failure checks against independent SHA results.
These are PC tests and do not establish 1.47 console success or game startup.

The receiver requires the prior 304 selected Java assertions, management19,
entry8, all ordered checkpoints, GPU/input/PCM cleanup, joined workers, clean
VM destruction and the user's normal exit report. Native Play, JIT, gameplay,
world save/reload, Fabric and performance remain unverified. Private dependency
licensing and historical source-provenance limits remain unchanged.
