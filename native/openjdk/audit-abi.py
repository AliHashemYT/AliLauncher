#!/usr/bin/env python3
"""Record declarations, not console ABI compatibility, from the pinned SDK."""
import hashlib
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
sdk = ROOT / ".deps/openorbis-0.5.4"
out = ROOT / "build/openjdk-ps4/abi"
out.mkdir(parents=True, exist_ok=True)
clang = ROOT / ".deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang.exe"
base = [str(clang), "--target=x86_64-pc-freebsd12-elf", "-std=c99", "-isysroot", str(sdk),
        "-isystem", str(sdk / "include")]
ir = out / "declared-layout.ll"
result = subprocess.run(base + ["-S", "-emit-llvm", str(ROOT / "native/openjdk/abi_declared.c"),
                               "-o", str(ir)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace")
(out / "declared-layout.log").write_text(result.stdout, encoding="utf-8")
if result.returncode:
    raise SystemExit("SDK declaration inventory failed; see declared-layout.log")
values = {name: int(value) for name, value in re.findall(
    r"@ps4j_abi_(\w+) = .*?constant i64 (\d+)", ir.read_text(encoding="utf-8"))}
expectation = subprocess.run(base + ["-fsyntax-only", str(ROOT / "native/openjdk/abi_bsd_expectations.c")],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace")
(out / "bsd-register-expectation.log").write_text(expectation.stdout, encoding="utf-8")
header_files = ("bits/signal.h", "bits/alltypes.h", "bits/mman.h", "pthread.h", "ucontext.h", "signal.h")
report = {"schema": 1, "target": "OpenOrbis 0.5.4 sysroot, Clang FreeBSD12 ELF target",
          "declaredValues": values, "headers": [{"path": name, "sha256": hashlib.sha256(
              (sdk / "include" / name).read_bytes()).hexdigest()} for name in header_files],
          "bsdX86RegisterMembersAvailable": expectation.returncode == 0,
          "bsdX86CompileExitCode": expectation.returncode,
          "bsdX86CompileLog": str(out / "bsd-register-expectation.log"),
          "freebsd9Comparison": {"SIGBUS": 10, "SIGSYS": 12, "SIGUSR1": 30, "SIGUSR2": 31,
              "SA_SIGINFO": 64, "SA_ONSTACK": 1,
              "source": "https://github.com/freebsd/freebsd-src/blob/release/9.0.0/sys/sys/signal.h"},
          "pthreadNativeImplementationComparison": {
              "source": "https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/core/libraries/kernel/threads/pthread.h",
              "pointerHandleBytes": 8,
              "mutexattrDeclaredBytes": values["pthread_mutexattr_size"],
              "condattrDeclaredBytes": values["pthread_condattr_size"],
              "mutexattrStorageUndersized": values["pthread_mutexattr_size"] < 8,
              "condattrStorageUndersized": values["pthread_condattr_size"] < 8,
              "storageAdapter": "Aligned 8-byte backing buffers in recorded POSIX overlay; canary-bound real-import synchronization probe",
              "hardwareVerified": False,
              "onceNote": "SDK declares four bytes; emulator header models state plus mutex pointer, but its implementation currently accesses only state. HotSpot selected sources do not invoke pthread_once; do not infer native compatibility."},
          "consoleAbiVerified": False,
          "interpretation": "SDK mutexattr and condattr declarations are too small for native pointer handles; the port provides aligned 8-byte backing storage without replacing signal layouts. The SDK also mixes BSD-style signal structures and MUSL-style signal numbers/context declarations. Stock BSD register access does not compile. This inventory does not establish the kernel ABI or whether libc adapts every signal call; real synchronization, signal and GC probes remain required."}
(out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
(ROOT / "artifacts/openjdk-native-abi.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"declaredValues": values, "bsdX86RegisterMembersAvailable": report["bsdX86RegisterMembersAvailable"]}, indent=2))
