# Physical1.74 baseline and focused1.75 candidate

The user confirms real Minecraft Java1.20.1 gameplay with Fancy graphics, mouse/keyboard, audible audio and playable FPS on a base PS4/11.00. The supplied photo shows26FPS with F3,1280×720 internal framebuffer, Java17.0.20 and the Zink/Vulkan/PS4 Liverpool RADV ORBIS hardware path. The user's30–40FPS estimate without F3 is not a measured benchmark. D:10 in the photo precedes a possible settings change; no render-distance bug is established.

## Preserved evidence

`artifacts/minecraft-c1-1.74-outcome-v1.json` binds all four separate run receipts, the original working package, available photo and save backup. Collection aggregate: `D:/PS4-Java-Builds/minecraft-c1-console-1.74/all-20261022T114715851505Z/receipt.json`. Current profile backup contains30 files/24,137,668bytes, including saves, crash reports and options; remote reads only. Stable size/MDTM per file does not make FTP a transactional filesystem snapshot. No source/package/save from the working baseline was replaced.

| Run | Real result |
|---|---|
|2087678|Title/world/player observed; subsequent GL_OUT_OF_MEMORY in glGenVertexArrays; final clean exit not proven.|
|1730262|Original game reports joining, then native malloc32-byte AllocateHeap failure; its associated hs_err contains this run's class-log path.|
|1808123|Title/loading, RUNNABLE server doing method-handle/hash/codec work; available log stops early. No evidence establishes deadlock or a completed exit.|
|1719566|Title/gameplay and audible-audio baseline, then the exact Open to LAN exception; original Minecraft saved all dimensions before reporting the error.|

The shared `hs_err_gpu1.74.log` was fetched with each run. It belongs only to1730262; it must not be used as the cause of the other runs.

## Open to LAN: confirmed cause and implementation

Run1719566 starts the integrated-server TCP listener on64393 at11:24:14UTC. LAN-advertising initialization then fails with `java.lang.UnsatisfiedLinkError: 'int sun.nio.ch.NativeSocketAddress.AFINET()'`. Stack: NativeSocketAddress initialization → DatagramChannelImpl → DatagramSocket/MulticastSocket → Minecraft LAN pinger. Minecraft reports a mouseClicked handler failure at11:24:33UTC and takes its error exit. This is not evidence of DNS failure or failure to bind the TCP port. nanoDNS/system resolver settings remain unchanged.

Candidate1.75 adds all30 missing address-layout, datagram transport/dispatcher and multicast-interface bindings to the actual builtin JNI resolver before class initialization. Bodies come from the pinned OpenJDK source, retaining copyright and GPL2/Classpath notices. BSD send/disconnect addresses receive their required length byte. Vector datagrams use the already validated iovec readv/writev boundary, avoiding the SDK's Linux-padded msghdr at that boundary. IPv6 availability policy is unchanged. The host reference executes actual bodies with injected BSD OS/JNI-exception seams and verifies45 checks plus native names in the actual packaged Java classes. This does not prove PS4 multicast transmission, local discovery or a peer joining.

## What loading measurements establish

| Run | First sampled title after bridge entry | Loading→world/player observation | Original spawn-preparation timer |
|---|---:|---:|---:|
|2087678|28.155s|210.242s|183.008s|
|1730262|29.417s|No completed observer world phase before native abort|98.634s|
|1808123|29.412s|Incomplete|Not reached in available log|
|1719566|28.218s|110.613s|95.499s|

The observer samples every2seconds; these are not exact Play-click→first controllable-frame timings. In1719566, server startup begins11:13:59, spawn preparation11:14:14, completes11:15:50 and the player joins11:15:51. Spawn preparation dominates that observed entry. During96.6seconds of sampled loading, GC time grows13.272seconds. Stack samples show chunk-future/codec/method-handle computation and a waiting/sleeping client, rather than proof of a deadlock. Exclusive class-loading, region read and chunk-generation CPU times cannot be recovered from these logs.

The final1719566 totals include49 fsync calls taking146.330ms,198,219 trace calls taking290.598ms,21,553 swaps taking33.635s, Java-inclusive event polling129.078s and upload API47.274s. These overlap and cover the whole run, including loading/exit; they are not additive GPU busy time. Disabling save flushing is not supported by this evidence. The new candidate adds passive phase-classified region/save/runtime reads/writes and class counts to separate remaining costs on the next run. No measured1.75 loading speedup is claimed.

## CPU, GPU and memory

Actual affinity mask63 exposes six allowed cores; the retained JVM processor cap is four. No affinity is changed.1719566's final CPU interval is134.49% of one core (22.41% of six), not a sustained gameplay utilization measurement. The actual Minecraft method is C1 compiled (status31),15,353 nmethods exist, compiler stops/bailouts are zero and cumulative compiler time is16.678s. Code cache is26.90MB committed with40.25MB free; exhausting its64MiB limit is not established.

Java Xmx remains1536MiB, Xms128MiB, SerialGC,2MiB Java stacks and one background C1 compiler. Last native pool snapshot:4,831,838,208bytes direct capacity,952,107,008bytes largest free direct range and277,872,640bytes flexible available. These are not total free RAM or proof a4GiB heap is safe. Metaspace:89,668,336bytes used/91,029,504committed; Java stack reservations58,720,256bytes across25 Java threads. Actual reserved/committed heap is logged separately.

RADV logical allocation tracking peaks328,859,680bytes with no wrapped Vulkan-allocation failure in1719566. Fence waits total150.569ms/21,550calls with zero timeouts, queue-submission CPU wall time7.533s/29,431calls and graphics-pipeline CPU wall time6.608ms/four requests. This excludes some driver/native allocations and is not GPU utilization. Different runs still report native malloc and GL object allocation failure despite Java/pool headroom.

The previous CRT heap settings were local symbols; candidate1.75 explicitly exports the public application heap names and requests a bounded256MiB native arena with extended allocation enabled. This is a proposed correction to the native heap policy, not a confirmed explanation of all OOMs. Its actual libc limit and safety need console evidence. The idea is informed by the pinned public [orbis-compat heap source](https://github.com/orbis-ports/orbis-compat/blob/91732677835cbe35f6da1f35464a2fb0352996db/optional/orbis_bigheap.c); unlike its unlimited policy, this candidate keeps a finite request. The Java heap is unchanged.

## Display and optional overlay

The old adapter rejected non720p sizes and overwrote the requested EGL mode at initialization. Its inherited desktop null-monitor behavior could expose1920×1080 geometry while the actual framebuffer remained720p.1.75 exposes1280×720,1600×900 and1920×1080 console framebuffers, keeps720p default, admits higher sizes only with measured pool headroom and recreates just the EGL/WSI surface while retaining the GL context. Failure attempts to restore the old surface. Mouse positions and framebuffer callbacks use the actual size. Fullscreen does not invoke a desktop display-mode switch.

The actual upstream GLFW plus production adapter pass167 routing/lifecycle assertions,82 input assertions, fullscreen/coordinate/resize/rollback checks and close-failure quarantine on PC. EGL endpoints in this reference are supplied; native scanout resizing remains unverified. A read-only query of the existing driver-owned VideoOut handle records real output and scanout sizes. No system video setting is changed.1080p output with720p internal scaling,900p registration and native1080p performance require actual PS4 results.

F7 cycles off/current/current+average+1%low. Default off. The overlay uses a fixed600-interval ring, one-second calculation updates and no per-frame allocation/logging. The1%low uses the mean of the slowest ceil(N/100) frame times. Real desktop OpenGL pixel/state tests pass26 checks, including an alternate framebuffer, missing function and off toggle. It does not report GPU busy time; PS4 drawing overhead and FPS remain unmeasured.

## Delivery and continuation

Final build receipt: `artifacts/minecraft-c1-build-1.75-v4.json`; reference: `minecraft-c1-reference-1.75-v3.json`. LAN build/reference usev3/v2, displayv4, FPSv1. Earlier1.75 local receipts are superseded and are not the delivered candidate. All568 JVM archive members and the fixed1.74 OpenAL archive are unchanged; original signed Minecraft JAR/assets and all saves are untouched. This remains a private development package with inherited historical build-provenance limitations, not a public redistribution release.

Run `python native/minecraft-c1-v175/collect-all-v3.py` after the user's manual test, then `collect-klog.py` for a native crash. Collectors keep individual run IDs; do not overwrite an earlier session with the newest. No remote control. Preserve the working1.74 package as fallback. No Fabric/launcher feature work, heap enlargement, forced native1080p, unsafe save-I/O shortcut or renderer/JVM rewrite is part of this candidate.

Normal Quit Game is the preferred exit test after Save and Quit. Catchable SIGTERM still requests the original Minecraft stop. Forced system termination cannot guarantee Java/GPU/audio cleanup or completed world writes. The available four runs do not diagnose the separate PS4 Close Application error; it remains unresolved.


## Final pre-installation correction

The first staged candidate was held before asking for installation. Review found that the inherited VideoOut observer kept the previous surface's flip sequence across a new scanout handle; a newly created WSI starts its sequence again at1. The final candidate resets handle-local counters on a successful open, including reused integer handles, while preserving cumulative call totals and all real firmware results. The old observer fails the new fixture; the corrected observer passes86 checks across four generations. Surface recreation also reapplies the user's swap interval. These changes preserve the renderer; they do not fabricate a successful flip.

Use only `/data/pkg/PS4-Java-Minecraft-JIT-1.75-final.pkg` for the requested manual test. The preliminary `/data/pkg/PS4-Java-Minecraft-JIT-1.75.pkg` remains preserved and is superseded. Final package/delivery receipts are `minecraft-c1-package-1.75-v4.json` and `minecraft-c1-delivery-1.75-v3.json`; buildUUID `b0f1b22b-0672-4699-96d8-f27526fca4dc`. No preliminary candidate was requested for console testing. The final handoff receipt binds the exact full-file readback.

Captured relative mouse accumulators are preserved across a resize; normal cursor positions are scaled and an actual cursor callback keeps UI coordinates synchronized. Preliminary plain1.75 and -r2 packages are superseded; neither is the requested final test.


Final continuation entry points in `native/minecraft-c1-v175`: `display_build_v4.py`, `build_v4.py`, `verify_v3.py`, `package-with-runtime-v4.py`, `stage_v3.py`, `finalize_v3.py`. Completed scripts/receipts are additive and deliberately refuse to overwrite existing output. Component LAN build/reference remainv3/v2; video-generation referencev2; FPS referencev1. Preserve the inherited build trees/receipts when moving to another PC; this handoff does not claim a clean whole-binary rebuild from only the small root repository.
