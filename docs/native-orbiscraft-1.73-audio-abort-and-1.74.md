# OrbisCraft 1.73 native audio-discovery abort and 1.74 correction

The 1.72 startup status regression is fixed: actual PS4 run1.73 starts the JVM, skips legacy suites and renders the Mojang loading screen. It then aborts natively while Minecraft enumerates OpenAL HRTF sound profiles. The title and a world are not reached. 1.74 fixes this confirmed filesystem-discovery failure while retaining normal startup and the working runtime/GPU/input code.

## Preserved console evidence

- Base PS4, firmware11.00, title ID `PSJV00003`, version1.73.
- Build `9e0c4f0e-c0bf-454b-b95a-d95e0629fd8c`.
- Package SHA256 `6bf3e96deb8df15bc327d3e62bcb7fb1ba207eb3dfe6192bca30838b3b39e723`.
- Run `2105001`, stable double-read FTP receipt `D:/PS4-Java-Builds/minecraft-c1-console-1.73/run-20261022T101719112219Z/receipt.json`.
- Kernel log captured read-only from the existing GoldHEN service: `D:/PS4-Java-Builds/minecraft-c1-console-1.73/klog-20261022T102122126723Z/kernel.log`.
- Symbolized call sites are beside that log in `symbolized-openal-crash.txt`.
- Outcome: `artifacts/minecraft-c1-1.73-outcome-v1.json`.

The kernel identifies the same title/version, Java Render thread and fatal abort. It prints:

```text
libc++abi: terminating with uncaught exception of type
std::__1::__fs::filesystem::filesystem_error:
filesystem error: in current_path: call to getcwd failed: Function not implemented
```

The module's reported `orbis_report` address0x1698a70 and ELF symbol0x1298a70 establish load delta0x400000. Subtracting it maps native frame0x16e6500 to OpenAL `GetIntegerv(al::Device*,...)`; surrounding frames map to C++ terminate handlers. Register value0x1994 matches `ALC_NUM_HRTF_SPECIFIERS_SOFT`. Source confirms that query calls `enumerateHrtfs -> EnumerateHrtf -> SearchDataFiles`, which uses the throwing `fs::current_path()` when `ALSOFT_LOCAL_PATH` is absent. The ALC API is `noexcept`, so the filesystem exception terminates the process instead of becoming a Java exception. The user independently confirms a PS4 error screen.

There is no JVM crash report, project-native fault record, normal-game exit record, Java fatal exception or watchdog expiry in this run. Those absences alone would not identify the cause; the kernel exception and matching ELF call site do. Driver fence timeout messages also occur in1.71 runs that reach gameplay, so they are not established as the cause of this abort.

The kernel ring buffer is not intrinsically tagged with the project run ID. Attribution uses its title/version, sole collected1.73 run, app timestamps, actual native exception and matching ELF addresses. Do not attribute unrelated ring-buffer events to this application.

## What 1.73 actually demonstrates

Essential startup markers, relative to runtime load:

| Marker | Elapsed |
|---|---:|
| Worker enters startup |0.110s|
| Java bootstrap entered |0.112s|
| `JNI_CreateJavaVM` begin |3.922s|
| `JNI_CreateJavaVM` returned |8.514s|
| Essential initialization complete |8.698s|

Actual-game observation reports the render loop after28.053s from the game's own launch observer clock. These clocks have different origins; do not add them into an invented precise title-startup time. There is no title-startup time because the title was not reached. The final native sample has164 presented frames. Its interval FPS includes loading; it is not a steady menu or gameplay benchmark.

At the last native sample: all29 wrapped pthread creations succeed, with no attr/mutex/condition-init failures; six affinity bits are allowed, Java uses4 processors, Java thread stacks are2MiB. The requested4MiB internal thread-object pool is not directly measured. The1.5GiB heap admission succeeds and Java reports maximum1,556,938,752 bytes. Last flexible availability is300,941,312 bytes and direct largest-free span1,782,579,200 bytes. This is startup evidence, not a safe gameplay heap maximum. No heap increase is made in1.74.

At the only actual HotSpot game sample:4,294 nmethods and3,790 completed compilations, zero bailouts; the observed render method has not yet acquired an entry/OSR C1 method. This demonstrates VM compilation activity, not a new actual-game C1/performance milestone. Prior1.71 actual game C1 evidence remains preserved. No PCM port is opened before the crash. Sound is not proven.

## Bundled correction

1. Replace both platform versions of OpenAL's optional local search with `fs::current_path(error_code)`. If cwd is unavailable, log the real error and skip that optional directory. Continue configured/global HRTF discovery normally. No fabricated cwd, successful filesystem response, HRTF count or audio result.
2. Set `ALSOFT_LOCAL_PATH=/app0/runtime` before OpenAL initialization. This is an actual absolute packaged directory, independent of process cwd and Java `user.dir`.
3. Preserve HRTF extension queries, real OpenAL initialization, playback and cleanup. The target archive has one changed member, `helpers.cpp.o#1`; every other payload and its order is preserved. Copyright/license files accompany the patch.
4. Keep all568 C1 VM archive members, signed game/launch files and actual Java bridge unchanged from1.73. Preserve AMD Zink/RADV/GNM rendering, visible cursor, USB input, normal-mode status fix, conservative resource settings, audio provider lifetime and existing saves.

Related search/config paths were inspected: `DirectorySearch` already catches enumeration errors; binary-location fallback catches symlink errors; config input streams test open state; absolute configured search remains supported. The general native `getcwd` remains unsupported and is not changed to lie about process state. The existing Java explicit-directory policy remains unchanged.

## Host verification and delivery

`native/minecraft-c1-v174/openal_build.py` builds the private target helper and two host libraries. Only the optional directory helper changes in each archive. One host variant supplies a controlled cwd-unavailable response to the error-code call; its real HRTF enumerator, mixer and JNI are otherwise unchanged. These are explicitly injected host responses, not PS4 evidence.

`AudioHrtfReference.java` calls actual LWJGL `alcGetIntegerv(...0x1994...)` four times per case, reads any returned real profile names, creates a real context, plays a source through the actual mixer and checks cleanup. Six cases cover normal/unavailable cwd with unset, existing absolute and missing optional directory. All24 queries and real nonzero PCM/cleanup cases pass. The host AudioOut responses are typed fixtures; audibility is not measured. No fake positive profile count is required: zero discovered profiles is a valid real result.

`verify.py` reruns retained C1 arithmetic/objects/exceptions/GC/workers under batch and background compilation; heap guard/failure cases and actual host1.5/2GiB pages; raw thread-error preservation; config validation; audio provider lifetime; and interactive recovery. It also tests the actual1.74 worker body with26 cases/78 checks, preserving the1.72 regression guard. Three reader tests retain malformed-output, identity and skipped-vs-passed rejection.

Key receipts:

- `artifacts/minecraft-c1-1.73-outcome-v1.json`
- `artifacts/openal-cwd-{build,reference}-1.74-v1.json`
- `artifacts/minecraft-c1-{build,reference,package,delivery,handoff}-1.74-v1.json`

1.74 build UUID: `3633277b-0f55-4e9c-a363-f1ec215e8eef`. Package location: `/data/pkg/PS4-Java-Minecraft-JIT-1.74.pkg`. Read the delivery receipt for its full-file readback hash and completion status. The package remains a private development test, not a public redistributable release. Whole-binary historical reproducibility limitations remain documented.

Package SHA256: `a61d9fdaddf660cc4f9fffa66633d2de387e20305663f0d1b195a21d545a2003`. All617 payloads were compared with extracted bytes; target ELF/SELF lifecycle, TLS and package cryptographic validation passed. These checks establish integrity, not a successful console run.

Next console test: manually install and launch OrbisCraft Minecraft JIT1.74. Check that it passes the Mojang screen to the real title, then existing Demo World without resetting, movement/sound, Save and Quit, reload and normal Quit Game. A freeze should remain open for live FTP inspection. On a crash, preserve the error screen and collect project logs with `collect.py`, then read-only kernel evidence with `collect-klog.py`. No controller automation, firmware/account/system-DNS changes, save overwrites or certificate bypass. Stability, audio and new performance remain unverified until actual hardware results.
