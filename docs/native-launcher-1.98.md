# OrbisCraft Launcher 1.98 — visible startup and native file copying

## Physical 1.97 diagnosis

The whitelisted sessions are archived individually under `H:/PS4-Java-Builds/native-launcher-console-1.97/all-20261023T172234926247Z`. `artifacts/native-launcher-1.97-outcome-v1.json` binds three runs and their separate logs. Runs1792775852357318 and1792776006327613 complete after40.93/40.83seconds; the third has the same captured exception.

**The 1.97 VM-policy repair is physically confirmed:** JNI_CreateJavaVM returns0 with valid VM/environment; initialization and genuine Fabric prelaunch run. The logs fail before Mojang with:

`java.nio.file.FileSystemException: game/config/NoChatReports/NCR-Client.json: Invalid argument`

The call is upstream YOSBR `YourOptionsShallBeRespected.applyDefaultOptions` → `Files.copy` → `UnixCopyFile.copyFile`, line246, creating the destination. The Java source passes `attrs.mode()`, which includes file-type bits such as S_IFREG. Our actual NIO adapter rejected every mode above07777 before calling the kernel. This explains EINVAL. Native fault files are empty; completed runs return bridge code92 and DestroyJavaVM returns0. This is a prelaunch Java exception, not measured GPU failure or exhausted heap. The legacy isolated-probe `javaExecuted` flag is not a reliable marker of normal game bridge execution; the actual Java stack and successful VM fields are decisive.

The black interval also hid this failure and the subsequent process handoff. 1.98 provides a native loading screen and an explicit native error prompt for failures while that screen still owns video.

## Changes

- `orbis_fs.cpp`: accept stat file-type bits in creation modes, discard those bits and pass the unchanged permission bits to the kernel. Negative/unknown high bits still fail. Open flags, including O_EXCL/O_NOFOLLOW, path checks, EINTR bounds and native errors remain unchanged. Source and target files are not silently overwritten.
- `core/copy_file.cpp`: implement the missing `sun.nio.fs.UnixCopyFile.transfer(IIJ)V` through bounded64KiB streaming. It handles short reads/writes, zero-write failure, cancellation, native errors and memory cleanup. Register the exact method before launcher/game Java executes. The JDK still owns exclusive target creation and rollback on failure; this is not a replacement world-saving implementation. YOSBR's actual unmodified bytecode uses an empty CopyOption array; all POSIX attribute-copy operations are not newly claimed supported.
- Only `orbis_fs.o` changes in the filesystem archive; its JNI and kernel members are content-identical. The physically successful1.97 VM archive/guard, module image, GPU/audio/network archives and2GiB heap are retained.
- `core/loading_screen.cpp`: native1280x720 temporary VideoOut scanout, reported startup stage, elapsed time, stage age and an indeterminate activity animation. Fonts load once; drawing is limited to4Hz and performs no per-frame disk logging. Stages come from vetted runtime markers, not arbitrary Java strings, paths or credentials. The animation is not a completion percentage or proof that Minecraft is progressing.
- The loading display uses raw real VideoOut calls, so its frames do not pollute Minecraft's present statistics or trigger its own handoff hook. The game's actual VideoOut wrapper must successfully close the loading display before opening its own handle. Closing precedes unmapping/releasing buffers; a failed close retains memory and blocks game video open rather than freeing a live scanout. No driver/renderer rewrite or gameplay timer is added. A short hardware transition gap may remain between releasing loading video and Minecraft's first frame; physical HDMI behavior needs testing.
- Failures before game video ownership show the existing native error screen until the user chooses return/close. The current startup recovery deadline remains; a responsive game has no new arbitrary gameplay deadline.
- Create Profile now also defaults to the real FO template. Existing FO remains selected first; its49 upstream JARs, genuine Controlify, configurations and experimental compatibility label remain. Original profiles/worlds/rescue are preserved.

## Tests and boundaries

| Area | PC evidence | Physical result |
|---|---|---|
| VM guard | Exact1.97 policy/archive retained | 1.97 VM creation0 confirmed |
| Copy failure | Old backend reproduces EINVAL for stat-mode0100644; new production backend preserves0644 and original flags | New repair pending1.98 |
| Transfer | Actual C++ implementation copies200,013bytes through partial reads/writes; EEXIST/EIO/ENOSPC, cancellation and zero writes checked. Exact API extracted from unchanged boot image confirms(IIJ)V | New JNI transfer execution pending1.98 |
| YOSBR | Genuine upstream prelaunch/reference and actual bytecode callsite retained; mod JAR unchanged | Original failing path confirmed; repaired path pending |
| Loading owner | Actual implementation with firmware doubles tests rate limit, filtered stages, concurrent draw/handoff, partial initialization and close-failure buffer retention; final generated wrapper order checked | HDMI/loading-to-Mojang handoff pending1.98 |
| Loading appearance | Actual native renderer produced and visually checked loading.png | Not a PS4 screenshot |
| Regression | Final native link, real Fabric/Knot/Mixin/resource/class references, native UI/isolation, TLS/auth/account/handoff/input/storage checks pass | Full FO title/world/Controlify still unverified |

Receipts: native build1.98-v3; filesystem-copy/loading/copy-callsite-v1; metadata-v2; core UI/preservation/directory-v3; boot/auth/review-v4; combined Fabric-v5; HTTP/resource/input/shared/storage/file-budget-v1. New source and corresponding old NIO headers/kernel source accompany the package. Package-v3/delivery-v1/handoff-v1 must exist and match before treating delivered. Historical whole-runtime provenance remains partial; no public redistribution-readiness claim.

## Console gate

Install only `/data/pkg/OrbisCraft-Launcher-1.98.pkg`, appPSJV00004. With FO selected and Safe Mode OFF, Play. Report whether the loading screen appears and its last stage/elapsed time, then whether Mojang/title/Controlify/world appears or an error prompt. If an existing disposable test world opens, briefly check controls/audio and normal Save and Quit. Do not reset/move original saves. Leave a failure visible with FTP192.168.1.18:2121 enabled for per-run collection. No PS4 remote input or credential collection is performed. Own-app SaveData key and rescuePSJV00003 remain preserved.
