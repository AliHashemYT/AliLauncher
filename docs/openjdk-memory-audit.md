# Independent Orbis memory audit

The production adapter is in `native/openjdk/orbis_memory_audit.cpp`. Its independent build does not change the frozen Diagnostics 1.18 package, HotSpot startup gate, or the existing physical-memory adapter.

`ps4jvm_audit_numeric_memory` calls the SDK's exported `sysctl` function with the read-only FreeBSD 9 candidate MIBs `{6,7}` (page size), `{6,5}` (physical bytes), and `{6,12}` (real bytes). It records each native return, errno, output width and validation code. Adjacent canaries guard both the eight-byte output and its length. Four- and eight-byte counters are accepted; zero totals, non-page-aligned totals, malformed widths, changed canaries, and disagreement with `getpagesize()` cannot become valid physical-memory values. The numbers are candidates for Orbis testing; none is currently console verified.

`ps4jvm_audit_bounded_mapping(32*1024*1024, &report)` compares two sequential anonymous mapping cases using the same exported `mmap`, `mprotect` and `munmap` functions. The SDK-header case uses anonymous bit `0x20`; the BSD case uses `0x1000`. Both use private bit `2`. Each successful reservation is made with `PROT_NONE`, committed read/write, filled and checked across all 32 MiB, protected with `PROT_NONE` without dereferencing it, replaced at its own address with a fixed anonymous `PROT_NONE` mapping, recommitted, checked across all bytes for zero contents, and released. Only an internally owned reservation is replaced. No executable permission is requested and no intentional fault is raised. Each result exposes every call's error separately, and reset false success fails the zero-content check.

This comparison addresses a concrete ABI mismatch: the pinned SDK's `sys/mman.h` defines `MAP_ANON` as `0x20`, while the FreeBSD 9 header defines it as `0x1000`. OpenOrbis musl's PS4 mmap wrapper forwards flags to the exported function without translating them. The SDK import library contains `sysctl`, `getpagesize`, `mmap`, `mprotect` and `munmap`. This source evidence justifies the bounded comparison; the actual hardware result must decide which path works. The existing runtime adapter is not silently changed.

The adapter compiles for the actual Orbis SDK target and links strictly with zero undefined imports. There are 31 PC checks of the production adapter, including an actual 32 MiB Windows reserve/commit/protect/decommit/recommit/release cycle, injected unsupported queries, canary corruption, malformed output widths, allocation and commit errors, and false-success reset rejection. Windows tests do not measure PS4 memory.

```powershell
python native/openjdk/build-memory-audit.py
python native/openjdk/test-memory-audit-reference.py
```

Build evidence is in `build/openjdk-memory-audit/build-evidence.json`, `artifacts/openjdk-memory-audit-build.json`, and `artifacts/openjdk-memory-audit-reference.json`. The static archive can be linked into a new diagnostic package after its input hashes and corresponding emulator results are recorded.

## Bounded Zero startup policy

Missing system-memory counters need not be replaced with a fake RAM measurement. The pinned OpenJDK arguments code uses explicitly supplied `MaxRAM` as its sizing input, and skips maximum-heap ergonomics when `-Xmx` is supplied. For a future diagnostic bootstrap, a distinct explicit-memory policy can require `-Xms8m`, `-Xmx32m`, `-XX:MaxRAM=128m`, Serial GC and a bounded successful mapping audit. `os::physical_memory()` and `os::available_memory()` can retain zero/unsupported results in this mode. The configured 128 MiB sizing input must be reported as configuration, and the observed 32 MiB allocation must be reported as a point-in-time mapping result. Neither is a physical-RAM value or a general process limit.

The system-counter startup gate could then be replaced with an explicit policy validation gate for that narrowly configured probe, while missing-image and signal gates remain closed. This does not yet authorize Java execution: heap, metaspace, thread stacks, interpreter/native code, and library allocations must succeed through their real production paths. No Minecraft performance claim follows from a 32 MiB allocation. A successful syscall at reserve time also does not guarantee that a later page fault or allocation cannot fail.

Primary sources:

- [FreeBSD 9 numeric MIB definitions](https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/sys/sysctl.h)
- [FreeBSD 9 counter implementations and width](https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/kern/kern_mib.c)
- [FreeBSD 9 mapping flags](https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/sys/mman.h)
- [OpenOrbis musl mmap forwarding](https://raw.githubusercontent.com/OpenOrbis/musl/master/src/mman/mmap.c)
- [Pinned OpenJDK heap sizing](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/src/hotspot/share/runtime/arguments.cpp)
