# Java NIO selector adapter: source scope v1

The smallest useful next boundary is the pinned BSD `KQueue` JNI implementation **plus its real empty-selector lifecycle dependencies**. The SDK already supplies raw `kqueue`/`kevent` import symbols. That route preserves Java's integer queue descriptor and BSD `timespec` timeout contract and is smaller than translating the `sceKernel*Equeue` API. Import availability and matching declarations are source/link facts; neither route has been validated on PS4 by this audit.

This document is the only output of this scoping task. It implements no native methods, changes no dependency or frozen build, and makes no socket, asynchronous-channel, Netty, network, or game compatibility claim.

## Pinned sources and inspected baseline

- OpenJDK: [`battleblow/jdk17u` commit `4393b4c31a406bdf46aea1c092c1828846a5b962`](https://github.com/battleblow/jdk17u/tree/4393b4c31a406bdf46aea1c092c1828846a5b962), tree `ccbdd42b8a7fe46cb4d2719ef21d94c02c01b467`. The eight OpenJDK files listed below were checked against their pinned Git blobs with CRLF normalization. Their headers retain GPLv2 plus the Classpath Exception.
- OpenOrbis: the workspace lock selects release 0.5.4, repository commit `b458dfd9d2f5c40aa249b127c9b9b4488afdc686`, and [official LLVM 18 release archive](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/releases/download/v0.5.4/toolchain-llvm-18.tar.gz), SHA-256 `3c7cd5bb593ca74fa1c13fd59f3938dc0fc07985167f7275063019e63abe4526`. See `native/ps4/dependencies.lock.json`. The extracted SDK is not a Git checkout; the actual inspected headers/import libraries are separately hashed below. Do not assume every installed header byte equals the public release tree.
- ABI declarations: [pinned OpenOrbis libkernel header](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/b458dfd9d2f5c40aa249b127c9b9b4488afdc686/include/orbis/libkernel.h), [event types](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/b458dfd9d2f5c40aa249b127c9b9b4488afdc686/include/orbis/_types/kernel.h), and [FreeBSD 9 event header](https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/sys/event.h). The FreeBSD file is an ABI reference, not proof that Orbis implements every BSD behavior. If its macro/declaration text is copied, preserve its Jonathan Lemon copyright, two redistribution conditions, and disclaimer.
- SDK repository [license](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/b458dfd9d2f5c40aa249b127c9b9b4488afdc686/LICENSE) is GPLv3. Preserve original notices for any SDK-derived material; do not describe SDK headers as BSD-licensed merely because a structure resembles BSD. The existing libc archive has its own component provenance and notices. No Sony SDK implementation is proposed for copying.

The concrete runtime baseline inspected is `artifacts/gpu-java-window-build-1.32.json`: 4,347 static bindings. It points through `actualAudioRuntimeBuild` to the table at:

`D:/PS4-Java-Builds/hotspot-nio-init-v1/run-20261017T033658655300Z/zero-builtin-table.cpp`

That table's SHA-256 is `7a3166791525fbe3c0821950b8ef51d78ba7647acb93169b3f78206e441a5071`. This is the baseline evidence for absence/presence below, rather than an assertion about an uninspected later table.

## Exact seven KQueue native bindings

All seven are static methods in `sun/nio/ch/KQueue`; each C function receives `JNIEnv *` and `jclass` before the listed arguments. JNI names use the prefix `Java_sun_nio_ch_KQueue_`. All seven names are absent from the inspected table and from the baseline's defined ELF symbols.

| JNI suffix | Java/JVM descriptor | C return and arguments after `JNIEnv *, jclass` | Pinned behavior to retain |
| --- | --- | --- | --- |
| `keventSize` | `()I` | `jint`, none | `sizeof(struct kevent)` |
| `identOffset` | `()I` | `jint`, none | offset of `ident` |
| `filterOffset` | `()I` | `jint`, none | offset of `filter` |
| `flagsOffset` | `()I` | `jint`, none | offset of `flags` |
| `create` | `()I` | `jint`, none | real `kqueue()` result; IOException plus `IOS_THROWN` on failure |
| `register` | `(IIII)I` | `jint`, `jint kqfd, jint fd, jint filter, jint flags` | one change, no output events; retry EINTR; return positive `errno` on failure and zero on success |
| `poll` | `(IJIJ)I` | `jint`, `jint kqfd, jlong address, jint nevents, jlong timeout` | actual event count; `IOS_INTERRUPTED` on EINTR; IOException plus `IOS_THROWN` on other errors |

`IOS_INTERRUPTED` is `-3`, and `IOS_THROWN` is `-5`. `poll` takes **milliseconds**: negative means no BSD timeout pointer, zero means a zero `timespec`, and nonnegative milliseconds split into seconds and nanoseconds. Java's `KQueueSelectorImpl` caps the timeout at `Integer.MAX_VALUE` milliseconds, retries interrupted waits, and subtracts elapsed monotonic time on a timed retry. Do not turn every negative result into an empty successful poll.

The authoritative local files are `src/java.base/bsd/classes/sun/nio/ch/KQueue.java` and `src/java.base/bsd/native/libnio/ch/KQueue.c`. `KQueuePort` also shares this JNI class; it uses `EV_ONESHOT` and up to 512 events. A backend restricted to selector read/write add/delete must explicitly leave asynchronous channels outside its enabled scope.

## Event layout: what actually matches, and what does not

The installed SDK calls the types `OrbisKernelEvent`, `OrbisKernelEqueue`, and `OrbisKernelUseconds`; it does not declare a `SceKernelEqueue` typedef. `OrbisKernelEvent` aliases the SDK's `struct kevent`. A read-only Clang 20 compile to LLVM IR using `--target=x86_64-pc-freebsd12-elf`, the actual SDK sysroot, and `<orbis/_types/kernel.h>` yielded:

| Event member | SDK field type | Byte offset | Width on this target |
| --- | --- | --- | --- |
| `ident` | `uintptr_t` | 0 | 8 |
| `filter` | `short` | 8 | 2 |
| `flags` | `uint16_t` | 10 | 2 |
| `fflags` | `uint32_t` | 12 | 4 |
| `data` | `intptr_t` | 16 | 8 |
| `udata` | pointer | 24 | 8 |

The event size is 32 bytes with alignment 8. Java reads a **32-bit descriptor** at offset 0, then 16-bit filter and flags, and advances by the returned event size. Native descriptor identifiers must therefore remain valid signed Java `int` descriptors; a 64-bit queue handle is not a descriptor to place there. Add compile-time assertions for every size/offset and signed filter value in the new component, including C assertions because the existing signal ABI header's assertions are C++ only. Guard the complete event output buffer in reference tests.

Both SDK and pinned Java agree on read `-1`, write `-2`, add `0x0001`, delete `0x0002`, one-shot `0x0010`, and clear `0x0020`. The SDK also declares EOF `0x8000` and error `0x4000`. Java's selector currently processes read/write filters without inspecting those flags. Preserve event contents and test EOF/error delivery explicitly; do not manufacture an ordinary readiness event from an unrecognized kernel failure.

The **call interfaces** differ even though these event fields match:

| Property | BSD calls expected by pinned C | Public Sce API declaration |
| --- | --- | --- |
| Queue identity | `int` from `kqueue(void)` | creation writes an 8-byte `OrbisKernelEqueue`; return is a status |
| Registration | `kevent` change array, filters and flags | separate add/delete read/write functions; add has an anonymous `size_t` argument and user pointer |
| Wait count | returned directly by `kevent` | written through `int32_t *`; status returned separately |
| Timeout | optional 16-byte `timespec`, two 8-byte fields | optional pointer to 4-byte unsigned microseconds |
| Close | `close(int)` | `sceKernelDeleteEqueue(OrbisKernelEqueue)` |
| Errors | POSIX result plus thread-local errno | encoded libkernel status constants are declared separately |

The relevant Sce declarations are `sceKernelCreateEqueue`, `sceKernelDeleteEqueue`, `sceKernelAddReadEvent`, `sceKernelDeleteReadEvent`, `sceKernelAddWriteEvent`, `sceKernelDeleteWriteEvent`, and `sceKernelWaitEqueue`. User-event add/edge-add/trigger/delete functions also exist. The headers do not document the add function's `size_t` semantics, edge/level behavior, or complete wait timeout behavior. Matching names and constants are insufficient to assert those behaviors.

## Existing exports and the minimal code boundary

`llvm-nm -D --defined-only .deps/openorbis-0.5.4/lib/libkernel.so` confirms import stubs for raw `kqueue`, `kevent`, `pipe`, `read`, `write`, `close`, `fcntl`, `_fcntl`, `socketpair`, `__error`, and all the Sce functions listed above. `libc.a` supplies `fcntl` and `pipe2`; its `__errno_location` body jumps to imported `__error`. Thus these symbols are available to a strict target link. Stub addresses are not firmware implementations or execution receipts.

The SDK has no `sys/event.h` and no raw `kqueue`/`kevent` prototypes in its installed headers, despite the import symbols. A new **private** compatibility header can include the actual SDK event type, provide the BSD function declarations and `EV_SET`, and assert the measured layout. Compile the original pinned `KQueue.c` through that header in a new output tree. Do not redefine the SDK structure, add global syscall implementations, or alter `.deps`. A copied BSD macro must retain its source notice. Do not issue hard-coded syscall numbers merely because `bits/syscall.h` contains them.

The raw-import path is the recommended first backend candidate, subject to a real native queue/pipe/readiness/timeout/error probe before enabling a Java selector claim. It avoids a queue-handle table, a replacement close protocol, microsecond chunking, and emulation of BSD changes through the higher-level Sce registration calls.

Seven KQueue bindings alone do **not** implement `Selector.open() -> selectNow() -> wakeup() -> close()`. The pinned Java constructor creates a nonblocking pipe, registers its read end, and the close path initializes `FileDispatcherImpl`. Its class initializer first initializes `NativeThread`. The exact additional missing bindings are:

| Class and JNI suffix | JVM descriptor | Required work |
| --- | --- | --- |
| `IOUtil.makePipe` | `(Z)J` | real pipe; make both ends nonblocking when false; pack read fd in high 32 bits and write fd in low 32 bits; close both on configuration failure |
| `IOUtil.write1` | `(IB)I` | real one-byte write and upstream return/error conversion |
| `IOUtil.drain` | `(I)Z` | actual nonblocking reads until no immediately available bytes; preserve upstream exception semantics |
| `FileDispatcherImpl.init` | `()V` | real Unix socket pair for `preCloseFD`; retain one descriptor and close its peer; propagate failure |
| `FileDispatcherImpl.closeIntFD` | `(I)V` | actual descriptor close; upstream permits `-1` and ignores ECONNRESET only |
| `NativeThread.init` | `()V` | real null interrupt-signal handler installation with correct Orbis signal ABI |
| `NativeThread.supportPendingSignals0` | `()Z` | actual pinned non-AIX branch returns false |

This is **14 new JNI bindings** for the unchanged pinned empty-selector Java closure, not seven. `NativeThread.current/signal`, `IOUtil.configureBlocking/drain1`, and broader channel I/O natives are also absent from the table, but are not invoked by this narrow lifecycle. `IOUtil.makePipe` still needs the C `configureBlocking` helper. The existing `IOUtil.initIDs/iovMax/fdVal/setfdVal` bindings and net/NIO library loading are already present through `native/nio-init-v1`; reuse them without duplicate globals or table entries.

The syscall/helper closure is `kqueue`, `kevent`, `pipe`, `fcntl(F_GETFL/F_SETFL)`, `read`, `write`, `close`, `socketpair(PF_UNIX, SOCK_STREAM)`, error/exception helpers, and signal-mask/action operations for the `NativeThread` initializer. Installed SDK constants target-compiled as `O_NONBLOCK=4`, `F_GETFL=3`, `F_SETFL=4`, `EINTR=4`, `EAGAIN=35`, and `ETIMEDOUT=60`; do not substitute Windows/Linux host numbers in injected tests. `native/openjdk/include/orbis_hotspot_signal_abi.h` corrects SDK `SIGIO=29` to BSD `SIGIO=23` and corrects mask/action layout. New native signal code must explicitly use that established boundary and retain the VM's existing signal ownership; a successful no-op initializer is not acceptable.

## Wakeup, failure, close, and concurrency requirements

The pinned selector's `interruptLock` coalesces wakeups: one byte is written only while `interruptTriggered` is false. The poll loop recognizes the pipe read descriptor, drains it under the same lock, and clears the flag. Closing first marks that flag true, then closes queue, frees the poll array, and closes both pipe descriptors. The selector monitor serializes selecting, registration processing, and the close implementation; `wakeup()` uses its separate lock. Preserve this order and test races around every boundary.

There are source-level failure edges to account for before advertising robust cleanup. The constructor ignores the integer result of its initial pipe registration. Interest updates also ignore registration errno and then update Java's registered state. The poll allocation occurs outside the constructor's pipe exception cleanup. `wakeup()` ignores `write1`'s integer result, so its native EINTR return (`-3`) can set `interruptTriggered` without writing a byte; test and address this lost-wakeup path explicitly. `implClose` stops if its first native close throws, potentially skipping later frees/closes. `FileDispatcherImpl.init` intentionally retains its process-lifetime preclose descriptor. These are not repaired by exporting JNI names. An isolated Java error-check/cleanup delta or an explicitly narrower failure contract must be reviewed with the next component; do not silently change `register` to always return zero or invent a successful close.

For an eventual Sce backend, keep the full 64-bit queue handle in an owned, synchronized registry and establish a dedicated close protocol. Never cast it to `jint` or send a synthetic token to generic `closeIntFD`; an arbitrary token range can collide with real descriptors. A new dedicated close JNI and the associated Java call-site changes would expand the seven-method surface. `EV_ONESHOT/EV_CLEAR` support must be implemented and tested or rejected explicitly. User-event wakeups require a deliberate Java wakeup/drain replacement; they are not a transparent substitute for the current pipe.

Sce finite waits also require a deadline loop: unsigned microseconds max out at 4,294,967,295 microseconds, far below Java's maximum capped millisecond wait. Convert without overflow, repeat bounded chunks against a monotonic deadline, and do not return an intermediate chunk expiration as the full Java timeout. Establish null/zero timeout and status/count semantics by tests. Translate only recognized encoded kernel errors, preserve EINTR as `-3`, map a verified timeout to zero events, and reject unknown codes or success with an unwritten/invalid event count. The existing `native/libjava/orbis_io.cpp` demonstrates explicit encoded-status-to-errno handling; reuse the pattern, not an unchecked low-bits cast for arbitrary statuses.

## Proposed verification sequence

1. **Source/ABI and strict link:** generate all JNI headers from the pinned Java classes against the source-built module set; assert the seven descriptors and all lifecycle dependencies. Compile fresh objects twice with original notices. Check struct sizes/offsets, negative filter signedness, `timespec`, timeout widths, constants, no duplicate JNI definitions, exact table additions, no placeholder method bodies, and strict zero-undefined target linking. Keep VM/Java image changes explicit and isolated; the existing 4,347 mappings remain bound by hash.
2. **Actual bodies through host JNI:** execute the production C functions with an explicitly injected OS boundary and SDK-numbered errno. Cover create failure, register EINTR retry, EBADF/EINVAL and unsupported flags, one/multiple read/write events, separate read/write events for one fd, all event fields and output canaries, capacity 1/256 and rejected invalid capacities, unchanged memory on failure, and no writes beyond the returned count. These tests verify code behavior, not Orbis syscall execution.
3. **Timeout/error matrix:** negative, zero, 1, 999, 1000, `Integer.MAX_VALUE` milliseconds; exact seconds/nanoseconds; EINTR before/after elapsed time; real errors throwing IOException; no busy loop on empty readiness. For Sce only, also test 32-bit microsecond boundary/chunks, status/count disagreement, count outside `[0, capacity]`, timeout writeback, encoded EINTR/ETIMEDOUT, unknown status, invalid handle, and registry lifetime races.
4. **Pipe and cleanup faults:** inject failure in pipe creation, each `F_GETFL/F_SETFL`, wakeup registration, each read/write, and each close. Assert descriptor packing, both ends nonblocking, exact ownership, bounded drain, EAGAIN and EINTR handling, original errno preserved across cleanup, no double close, no unrelated descriptor closure, poll-array release, and the one intentional preclose descriptor distinguished from leaks. Test EOF, an empty pipe, partial drain, repeated writes, and false-success APIs that leave output poison intact.
5. **Pinned Java lifecycle and races:** on an applicable BSD host or target adapter, run empty open/selectNow/timed-select/wakeup/close, wakeup before select, repeated concurrent wakeups, wakeup while draining, thread interruption during a blocking select, close while selecting, repeated close, wakeup after close, construction failure at every allocation stage, and descriptor reuse after cancellation. Assert bounded completion, no lost wakeup, no event-buffer use after free, no leaks after repeated cycles, and correct closed-selector behavior. Reuse upstream `SelectTimeout`, `SelectNowWhenEmpty`, `Wakeup`, `WakeupNow`, `WakeupOverflow`, `SelectAndClose`, `WakeupAfterClose`, and cancellation/interest-update tests where their dependencies are implemented.
6. **New bounded target receipt:** first prove native queue creation, pipe nonblocking round trip, event filtering, zero/timed waits, cancellation, and cleanup. Then run the narrow Java lifecycle with exact build/hash identity and unchanged GPU/audio/shutdown gates. Only that receipt can establish target selector behavior. Channel registration/accept/connect/read/write, asynchronous channels, and Netty need their separate native closure and tests before any broader claim.

## Hashes of inspected local inputs

Paths below are relative to `.deps/openjdk17-bsd`, except SDK entries relative to `.deps/openorbis-0.5.4`. These are SHA-256 of the actual inspected checkout bytes.

| Input | SHA-256 |
| --- | --- |
| `src/java.base/bsd/classes/sun/nio/ch/KQueue.java` | `831af38e1c8e63199faf9222e2291f375710115f3ff8d4cf4b7afa129c2c9bcd` |
| `src/java.base/bsd/native/libnio/ch/KQueue.c` | `8735f928f2f96aab949942153454e6ca9d54fabe350f40731d4fc92887868f72` |
| `src/java.base/bsd/classes/sun/nio/ch/KQueueSelectorImpl.java` | `942863141aab63232495fc9a59b77d9ca797926215f518afebf3c307f9aac8ea` |
| `src/java.base/unix/native/libnio/ch/IOUtil.c` | `c6d0617eadaa0a978cd433bc908db14d6aa2c8cc047dabdc8e3a110044cfe1bb` |
| `src/java.base/unix/classes/sun/nio/ch/FileDispatcherImpl.java` | `695b0648aff574a286dab0fc4f71fc3010d3bbd5b9114bd188e59dd2d6f2431a` |
| `src/java.base/unix/native/libnio/ch/FileDispatcherImpl.c` | `ee3e89fa61497a763917e2098984285b05f1de531411235b8fedcba5bda9c1b7` |
| `src/java.base/unix/classes/sun/nio/ch/NativeThread.java` | `ad04f3689c312e298eeaf66424801d3211ff8e934ca6021e8438654fc555fd72` |
| `src/java.base/unix/native/libnio/ch/NativeThread.c` | `23919122ba9fd67ff06484b07c57f5eb416ffbe06a4c1803518d09924fd03a51` |
| SDK `include/orbis/_types/kernel.h` | `2f9c270f7b0cc626e85cf16d61d5a4fa459c4af1cba2c5617048b3660249ba91` |
| SDK `include/orbis/libkernel.h` | `3c9de7af9d0ec7227540fc2defbc5c08e3bcd7693caa6ff8088a125f7b35a4cf` |
| SDK `include/orbis/_types/errors.h` | `c02b9e5e48fc013abcd0c7eb650a57ea30df27f4abaf4a27ad528707e315407d` |
| SDK `include/bits/fcntl.h` | `7378a19206335494d34eecf4534b786975483c9373c9d5f3884c04659b02a85c` |
| SDK `include/bits/errno.h` | `dbe138bbfe8906c794aff99ed3f961e5eb5340c0e7767f6e7d826df48ad053fd` |
| SDK `lib/libkernel.so` | `0b52fd74a9ec02eed0e03a691b087cc2910f0901d0bcdd643c5d666aaa76d9c3` |
| SDK `lib/libc.a` | `dd3f25830490bc0aab6a87a1bce890a502e2ec874ac8c3169e37210c4e49aef7` |

Existing source boundaries also inspected: `native/nio-init-v1/{build.py,build-runtime.py,README.md}`, `native/libjava/orbis_io.cpp`, `native/openjdk/include/orbis_hotspot_signal_abi.h` (SHA-256 `61c362d2d1b3ae47dbc3faa9ef56e8d8d786c30134006427394919301df97598`), and `native/openjdk/orbis_zero_signals.cpp` (`9f6d2b24eb95ba8db6b9ea5582ab183b07a427af2cdf8d05fc2352c066e4c73a`). They supply precedent and constraints; this document does not change them.
