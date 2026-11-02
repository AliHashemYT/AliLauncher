#!/usr/bin/env python3
"""Rebuild Orbis HotSpot methods while retaining verified upstream objects."""
import hashlib
import json
import pathlib
import subprocess
import importlib.util

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("prepare_source", ROOT / "native/openjdk/prepare-source.py")
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)
out = ROOT / "build/openjdk-ps4"
report_path = out / "compile-report.json"
report = json.loads(report_path.read_text(encoding="utf-8"))
for item in report.get('forcedIncludeInputs', []):
    if hashlib.sha256(pathlib.Path(item['path']).read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit('Forced HotSpot ABI include changed; recompile all selected units first')
archive = out / "libhotspot-orbis-components.a"
if hashlib.sha256(archive.read_bytes()).hexdigest() != report["hotspotComponentArchive"]["sha256"]:
    raise SystemExit("Component archive no longer matches its compile report")
unit = "native/openjdk/orbis_hotspot_primitives.cpp"
source = ROOT / unit
records = [record for record in report["hotspot"] if record["source"] not in
           (unit, "native/openjdk/orbis_module_bridge.cpp", "native/openjdk/orbis_memory.cpp", "native/libjava/orbis_io.cpp", "generated/orbis_threads.cpp")]
for record in records:
    if record["compiled"] and not pathlib.Path(record["object"]).is_file():
        raise SystemExit("Upstream object is missing: " + record["source"])
command = list(records[0]["command"])
if "-D__ORBIS__" not in command:
    command.insert(1, "-D__ORBIS__")
command[1:1] = ["-I", str(ROOT / "native/openjdk")]
target = out / "objects/native-openjdk-orbis_hotspot_primitives.o"
command[command.index("-c") + 1] = str(source)
command[command.index("-o") + 1] = str(target)
result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace")
log = out / "native-openjdk-orbis_hotspot_primitives.log"
log.write_text(result.stdout, encoding="utf-8")
if result.returncode:
    raise SystemExit("Orbis HotSpot primitive compilation failed; see " + str(log))
record = {"source": unit, "sourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
          "exitCode": 0, "compiled": True, "object": str(target), "log": str(log),
          "errors": [], "command": command, "objectSha256": hashlib.sha256(target.read_bytes()).hexdigest()}
records.append(record)
module_source = ROOT / "native/openjdk/orbis_module_bridge.cpp"
module_target = out / "objects/native-openjdk-orbis_module_bridge.o"
module_command = list(command)
module_command[module_command.index("-c") + 1] = str(module_source)
module_command[module_command.index("-o") + 1] = str(module_target)
module_result = subprocess.run(module_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace")
module_log = out / "native-openjdk-orbis_module_bridge.log"
module_log.write_text(module_result.stdout, encoding="utf-8")
if module_result.returncode:
    raise SystemExit("Orbis module bridge compilation failed; see " + str(module_log))
records.append({"source": "native/openjdk/orbis_module_bridge.cpp",
                "sourceSha256": hashlib.sha256(module_source.read_bytes()).hexdigest(),
                "exitCode": 0, "compiled": True, "object": str(module_target), "log": str(module_log),
                "errors": [], "command": module_command,
                "objectSha256": hashlib.sha256(module_target.read_bytes()).hexdigest()})
memory_source = ROOT / "native/openjdk/orbis_memory.cpp"
memory_target = out / "objects/native-openjdk-orbis_memory.o"
memory_command = list(command)
memory_command[memory_command.index("-c") + 1] = str(memory_source)
memory_command[memory_command.index("-o") + 1] = str(memory_target)
memory_result = subprocess.run(memory_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace")
memory_log = out / "native-openjdk-orbis_memory.log"
memory_log.write_text(memory_result.stdout, encoding="utf-8")
if memory_result.returncode:
    raise SystemExit("Orbis memory-query adapter failed to compile; see " + str(memory_log))
records.append({"source": "native/openjdk/orbis_memory.cpp",
                "sourceSha256": hashlib.sha256(memory_source.read_bytes()).hexdigest(),
                "exitCode": 0, "compiled": True, "object": str(memory_target), "log": str(memory_log),
                "errors": [], "command": memory_command,
                "objectSha256": hashlib.sha256(memory_target.read_bytes()).hexdigest()})
io_source = ROOT / "native/libjava/orbis_io.cpp"
io_target = out / "objects/native-libjava-orbis_io.o"
io_command = list(command)
io_command[io_command.index("-c") + 1] = str(io_source)
io_command[io_command.index("-o") + 1] = str(io_target)
io_result = subprocess.run(io_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, encoding="utf-8", errors="replace")
io_log = out / "native-libjava-orbis_io.log"
io_log.write_text(io_result.stdout, encoding="utf-8")
if io_result.returncode:
    raise SystemExit("Orbis file metadata adapter failed; see " + str(io_log))
records.append({"source": "native/libjava/orbis_io.cpp", "sourceSha256": hashlib.sha256(io_source.read_bytes()).hexdigest(),
                "compiled": True, "exitCode": 0, "object": str(io_target), "log": str(io_log), "errors": [],
                "command": io_command, "objectSha256": hashlib.sha256(io_target.read_bytes()).hexdigest()})
thread_source, thread_details = overlay.prepare_threads(ROOT / ".deps/openjdk17-bsd/src/hotspot/os/bsd/os_bsd.cpp", out)
thread_target = out / "objects/generated-orbis_threads.o"
thread_command = list(command)
thread_command[thread_command.index("-c") + 1] = str(thread_source)
thread_command[thread_command.index("-o") + 1] = str(thread_target)
thread_result = subprocess.run(thread_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace")
thread_log = out / "generated-orbis_threads.log"
thread_log.write_text(thread_result.stdout, encoding="utf-8")
if thread_result.returncode:
    raise SystemExit("Orbis pthread lifecycle overlay failed to compile; see " + str(thread_log))
records.append({"source": "generated/orbis_threads.cpp",
                "sourceSha256": hashlib.sha256(thread_source.read_bytes()).hexdigest(),
                "exitCode": 0, "compiled": True, "object": str(thread_target), "log": str(thread_log),
                "errors": [], "command": thread_command, "overlay": thread_details,
                "objectSha256": hashlib.sha256(thread_target.read_bytes()).hexdigest()})
for upstream in records:
    if upstream["source"] not in ("src/hotspot/os/posix/os_posix.cpp", "src/hotspot/share/classfile/classLoader.cpp"):
        continue
    compiled_source, details = overlay.prepare_source(ROOT / ".deps/openjdk17-bsd" / upstream["source"], out)
    patched_command = list(upstream["command"])
    if "-D__ORBIS__" not in patched_command:
        patched_command.insert(1, "-D__ORBIS__")
    patched_command[1:1] = ["-I", str(ROOT / "native/openjdk")]
    patched_command[patched_command.index("-c") + 1] = str(compiled_source)
    patched_result = subprocess.run(patched_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace")
    pathlib.Path(upstream["log"]).write_text(patched_result.stdout, encoding="utf-8")
    if patched_result.returncode:
        raise SystemExit("Orbis upstream overlay failed; see " + upstream["log"])
    upstream.update({"command": patched_command, "overlay": details,
                     "objectSha256": hashlib.sha256(pathlib.Path(upstream["object"]).read_bytes()).hexdigest()})
response = out / "hotspot-archive.rsp"
response.write_text("\n".join('"' + pathlib.Path(record["object"]).as_posix() + '"'
                             for record in records if record["compiled"]) + "\n", encoding="utf-8")
archive.unlink()
llvm = ROOT / ".deps/llvm-mingw-20250709-ucrt-x86_64/bin"
subprocess.run([str(llvm / "llvm-ar.exe"), "rcs", str(archive), "@" + str(response)], check=True)


def symbols(flag):
    text = subprocess.check_output([str(llvm / "llvm-nm.exe"), flag, "--just-symbol-name", str(archive)],
                                   text=True, encoding="utf-8")
    return {line for line in text.splitlines() if line and not line.endswith(":")}


unresolved = sorted(symbols("--undefined-only") - symbols("--defined-only"))
(out / "hotspot-unresolved-symbols.txt").write_text("\n".join(unresolved) + "\n", encoding="utf-8")
report["hotspot"] = records
report["hotspotComponentArchive"].update({"compiled": sum(record["compiled"] for record in records),
    "selected": len(records), "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    "externalSymbols": unresolved, "externalSymbolCount": len(unresolved)})
text = json.dumps(report, indent=2) + "\n"
report_path.write_text(text, encoding="utf-8")
(ROOT / "artifacts/openjdk-native-compile.json").write_text(text, encoding="utf-8")
print("Compiled actual HotSpot Orbis primitives; native JVM remains unavailable.")
