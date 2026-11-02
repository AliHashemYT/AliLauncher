# Native GPU and Java audio1.21

Three GPU1.20 traces completed real source playback/pause/resume/stop, source deletion, buffer deletion and current-context clearing, then entered alcDestroyContext without returning. Five or six additional PCM writes followed that entry. No PCM close, Java audio return or JVM destruction was recorded.

The1.21 candidate privately replaces only OpenAL alsem.cpp.o, al/event.cpp.o and alc/context.cpp.o. Its five semaphore lifecycle operations all use the already-linked, guarded native PS4 kernel adapter previously verified by the JVM probes. Global SDK sem_* functions remain untouched. All other94 archive payloads, the GPU driver, Java fixtures, JVM, typed AL/ALC observers and AudioOut adapter are preserved.

The likely failure boundary is the event-thread shutdown path: its SDK semaphore post could throw into noexcept alcDestroyContext. Existing evidence does not prove that return/error, so1.21 also traces context removal, mixer synchronization, event kill/post/wait, thread exit/join, backend stop and native semaphore return/errno. Real shutdown remains required; the candidate does not omit cleanup.

PC tests execute the actual scoped wrappers and unchanged adapter with explicitly supplied native API responses, including failures and a logger that changes errno. These tests establish routing and error preservation, not console success. Native compilation and the final ELF are checked separately. Source/member/patch identities and LGPL notices are retained.

The new packager uses bounded ELF name extraction with unchanged validation conditions; complete actual symbol tables are compared with LLVM and historical lifecycle results. The original full legacy parser timed out during the reference run; no complete legacy equivalence or measured speedup is claimed. Older package sources remain frozen.

Native Play and Minecraft gameplay remain unavailable until their required execution gates pass. This candidate awaits a manual console launch and FTP evidence.
