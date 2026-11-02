#!/usr/bin/env python3
"""Compile the real Orbis synchronization probe without claiming execution."""
import hashlib
import json
import pathlib
import subprocess

root = pathlib.Path(__file__).resolve().parents[2]
sdk = root / ".deps/openorbis-0.5.4"
llvm = root / ".deps/llvm-mingw-20250709-ucrt-x86_64/bin"
out = root / "build/openjdk-ps4"
out.mkdir(parents=True, exist_ok=True)
source = root / "native/openjdk/orbis_sync_probe.cpp"
target = out / "orbis_sync_probe.o"
command = [str(llvm / "clang++.exe"), "--target=x86_64-pc-freebsd12-elf", "-std=c++17", "-O2", "-g",
    "-fPIC", "-fno-exceptions", "-fno-rtti", "-fno-stack-protector", "-nostdinc++", "-isysroot", str(sdk),
    "-isystem", str(sdk / "include"), "-isystem", str(sdk / "include/c++/v1"), "-c", str(source), "-o", str(target)]
result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                        encoding="utf-8", errors="replace")
(out / "orbis-sync-probe.log").write_text(result.stdout, encoding="utf-8")
report = {"schema": 1, "target": "OpenOrbis 0.5.4 x86-64 ELF", "command": command,
          "exitCode": result.returncode, "sourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
          "object": str(target) if result.returncode == 0 else None,
          "objectSha256": hashlib.sha256(target.read_bytes()).hexdigest() if result.returncode == 0 else None,
          "nativeHandleStorageBytes": 8, "sdkMutexattrBytes": 4, "sdkCondattrBytes": 4,
          "emulatorTested": False, "consoleTested": False,
          "signalHandlersInstalled": False, "javaExecuted": False,
          "reference": "https://github.com/shadps4-emu/shadPS4/blob/v.0.19.0/src/core/libraries/kernel/threads/pthread.h",
          "scope": "Canary-bound native attribute/mutex/condition handles, current stack, recursive and normal mutex types, timed condition signal/join, pthread TLS and cleanup"}
(root / "artifacts/openjdk-native-sync-probe.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"compiled": result.returncode == 0, "consoleTested": False, "javaExecuted": False}, indent=2))
raise SystemExit(result.returncode)
