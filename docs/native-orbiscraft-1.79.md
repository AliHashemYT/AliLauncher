# OrbisCraft 1.78 startup regression and 1.79 repair — 2026-10-22

**1.78 failed before Minecraft started. Do not use it for gameplay or performance
measurements.** Keep the working 1.77 package, source, saves and evidence.

## Exact physical failure

One available 1.78 session was retrieved twice per file and archived separately:
run `1792692400793571`, build `afa4bef9-2c7b-4f84-9022-a407e514aede`.
`artifacts/minecraft-c1-1.78-outcome-v1.json` binds its receipt, raw files, kernel
capture and correctly rebased native stack. Collection reported no changing files
or transfer errors. The gameplay predicate correctly fails because VM creation
never completed; it must not be promoted to a gameplay/legacy-test pass.

The VM output is explicit:

```
[24ms][info][gc] Using Serial
Error occurred during initialization of VM
Unable to load zip library: /app0/runtime/lib/libzip.so
```

The new 1.78 option `--patch-module=java.base=/app0/runtime/ps4-process-compat.jar`
made HotSpot's **native bootstrap** class loader load a patch JAR. That path calls
`ClassLoader::open_zip_file` and the deferred raw ZIP dynamic-library loader. The
working port uses a statically linked image reader and Java-side JAR/compression
bindings; it has no compatible native `/app0/runtime/lib/libzip.so` for this path.
The Windows JVM tests had supplied their own native ZIP library and missed this
target integration dependency. This was introduced by the 1.78 patch packaging.

Kernel logs associate a fatal signal **12 / SIGSYS** with this application while
the failed VM initialization aborts. The kernel reports eboot text loaded at
0x400000; addresses must be rebased by subtracting that value before symbolizing
against the original ELF. The stack includes `setup_patch_mod_entries` →
`create_class_path_entry` → `open_zip_file` → `load_zip_library` → VM abort.
Unrebased symbols misleadingly point into unrelated Mesa code and are not used
for attribution. There is no evidence that a GPU fault, Minecraft world, F2
interaction, Java heap exhaustion or gameplay watchdog caused this startup exit.
Trace stops inside `JNI_CreateJavaVM`, before the original game's Main or saves.

## Implemented repair

1.79 deploys the **same 12 source-built ProcessBuilder class files** as an
exploded directory at `/app0/runtime/ps4-process-compat-classes/java/lang/`.
The VM option names that directory, not a JAR. HotSpot selects its existing
`ClassPathDirEntry` file-read path without native bootstrap ZIP loading.
No raw ZIP/JIT/GPU loader rewrite or fake library is introduced.

Before creating the VM, the native bootstrap checks that the patch root is a
directory and verifies the exact size/SHA256 of every class. The game preflight
also verifies those files. The final package's extracted payloads are checked
against the build manifest. A missing, truncated or substituted patch is rejected;
no failed class verification is silently treated as success.

The source-derived checked `IOException` for unsupported Orbis subprocesses is
unchanged. It prevents the original F2-link `ProcessImpl` platform Error and
preserves the actual screenshot and existing saved-screenshot chat message.
An external viewer is still unavailable; process success is not simulated.
Original signed Minecraft bytes and the source-built runtime image remain intact.

The useful 1.78 changes are retained: initial heap768MiB/max1536MiB, existing
SerialGC/CPU4/one background C1 compiler, sparse GC causes/pauses, independent
render-target/EGL/window/viewport measurements, and F7 statistics reset after
resolution changes. Native C1 (all568 archive members), AudioOut/OpenAL, LAN,
Mesa/Zink/RADV, display ownership/rollback, input and saving code are unchanged
from the working 1.77 baseline. No new heavyweight startup suite or gameplay
deadline is enabled. Config is `/data/ps4java/orbiscraft-1.79.ini`; initial720p,
F8 recovery and the retained display-pending marker still apply.

## Verification and limits

`artifacts/bootstrap-directory-reference-1.79-v1.json` tests the actual consumed
HotSpot `create_class_path_entry` and `ClassPathDirEntry::open_stream` bodies at
a host OS boundary. The old regular-file/JAR path enters an injected unavailable
ZIP operation; the new directory reads and byte-compares all12 real classes,
rejects missing/short reads and closes every handle without invoking ZIP.
This is not a complete native PS4 VM run.

`artifacts/process-compat-1.79-v1.json` additionally verifies the directory patch
with a real desktop JVM: repeated unsupported-Orbis launches/pipelines fail with
checked IO, file contents survive, normal desktop process creation works, and
all five original signed Minecraft platform file-open handlers return safely.
The previously passed JNI registration/cooperative shutdown, worker lifecycle,
configuration, malformed evidence, actual allocator graph, render sampling and
FPS-mode-reset checks are rerun for the linked candidate. All target symbols
strict-link; global allocator wrappers remain absent.

**The 1.79 startup repair and F2 interaction still need physical verification.**
No 1.78/1.79 console startup/world speedup or safe2GiB heap is claimed. The current
actual before/after table therefore remains:

| Real PS4 measurement | Working1.77 | 1.78 | 1.79 |
|---|---:|---|---|
| First title observed | 29.560 /29.751s | Never reached | Pending |
| Existing world entry | 51.516 /45.621 /53.840s | Never reached | Pending |
| Spawn preparation | 35.915 /29.369 /35.386s | Never reached | Pending |
| Configured Xmx | 1536MiB | 1536MiB | 1536MiB |

Read `native-orbiscraft-1.78.md` for the separately preserved 1.77 F2/native1080
evidence, GC loading windows and memory limits. 2GiB remains unproven; no native
allocator failure is invented from unused Java heap. The existing Windows
heap-policy control is a compatibility reference, not a PS4 speed prediction.

## Canonical continuation

New editable/build sources are under `native/minecraft-c1-v179/`; all old versions
remain preserved. Build/reference/package/delivery/handoff reports use1.79-v1.

```
python native/minecraft-c1-v179/process_directory.py
python native/minecraft-c1-v179/bootstrap_reference.py
python native/minecraft-c1-v179/build.py
python native/minecraft-c1-v179/verify.py
python native/minecraft-c1-v179/package-with-runtime.py
python native/minecraft-c1-v179/compare.py
python native/minecraft-c1-v179/stage.py
python native/minecraft-c1-v179/finalize.py
```

Each builder requires a fresh report/output; do not overwrite completed files.
Inspect delivery/handoff receipts before claiming upload. User installs/controls
the console manually. One FTP connection at a time,192.168.1.18:2121; kernel3232
read-only. No remote control, firmware/accounts/system-DNS changes or TLS bypass.

Next meaningful manual test: launch1.79; if title appears, open the existing world
without resetting, F2 then click its saved screenshot link, check audio, save and
reload, and Quit Game. Approximate entry time/F7 is useful; no repeated keyboard
exercise or forced2GiB test. Leave freezes open for live logs. Afterward collect
ALL179 sessions separately using `collect-all-v3.py`, then kernel and save evidence.
Stability and actual performance take precedence over another speculative change.
