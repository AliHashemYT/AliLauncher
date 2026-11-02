#!/usr/bin/env python3
"""Validate component ELF linkage and record a real, strict libjvm link attempt."""
import hashlib
import json
import pathlib
import subprocess
import struct

ROOT = pathlib.Path(__file__).resolve().parents[2]
out = ROOT / "build/openjdk-ps4"
llvm = ROOT / ".deps/llvm-mingw-20250709-ucrt-x86_64/bin"
sdk = ROOT / ".deps/openorbis-0.5.4"
report = json.loads((out / "compile-report.json").read_text(encoding="utf-8"))
archive = out / "libhotspot-orbis-components.a"
if hashlib.sha256(archive.read_bytes()).hexdigest() != report["hotspotComponentArchive"]["sha256"]:
    raise SystemExit("Component archive differs from its compile report")


def run(arguments, logfile):
    result = subprocess.run([str(x) for x in arguments], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    logfile.write_text(result.stdout, encoding="utf-8")
    return {"exitCode": result.returncode, "command": [str(x) for x in arguments], "log": str(logfile)}


combined = out / "hotspot-components-relocatable.o"
relocatable = run([llvm / "ld.lld.exe", "-m", "elf_x86_64", "-r", "--whole-archive", archive,
                   "--no-whole-archive", "-o", combined], out / "hotspot-relocatable-link.log")
ffi = ROOT / "build/libffi-ps4/libffi.a"
jimage_report = json.loads((ROOT / "build/jimage-ps4/build-evidence.json").read_text())
jimage = pathlib.Path(jimage_report['archive'])
if jimage_report['status'] != 'compiled_and_strict_linked' or hashlib.sha256(jimage.read_bytes()).hexdigest() != jimage_report['archiveSha256']:
    raise SystemExit('Pinned jimage archive is missing or differs from its build evidence')
zlib = ROOT / 'build/zlib-ps4/libz.a'
if hashlib.sha256(zlib.read_bytes()).hexdigest() != jimage_report['zlibSha256']:
    raise SystemExit('jimage zlib dependency differs from its build evidence')
candidate = out / "libjvm-link-attempt.so"
runtime_host = out / "orbis-runtime-host.o"
runtime_compile = run([llvm / "clang++.exe", "--target=x86_64-pc-freebsd12-elf", "-std=c++17", "-O2", "-g",
    "-fPIC", "-fno-exceptions", "-fno-rtti", "-nostdinc++", "-isysroot", sdk, "-isystem", sdk / "include",
    "-isystem", sdk / "include/c++/v1", "-c", ROOT / "native/ps4/runtime_host.cpp", "-o", runtime_host],
    out / "runtime-host-compile.log")
if runtime_compile["exitCode"]:
    raise SystemExit("Native runtime_host bridge failed to compile")
arguments = [llvm / "ld.lld.exe", "-m", "elf_x86_64", "-shared", "--no-undefined", "--error-limit=0",
             "--eh-frame-hdr", "-T", ROOT / "native/openjdk/orbis-unwind.ld",
             "--whole-archive", archive, "--no-whole-archive", runtime_host, "-L" + str(sdk / "lib"),
             jimage, zlib, ffi, "-lc++", "-lc++abi", "-lc", "-lkernel", sdk / "lib/libclang_rt.builtins-x86_64.a",
             "-o", candidate]
strict = run(arguments, out / "libjvm-strict-link.log")
strict_text = (out / "libjvm-strict-link.log").read_text(encoding="utf-8")
errors = [line.split("undefined symbol: ", 1)[1] for line in strict_text.splitlines()
          if "undefined symbol: " in line]
unwind_check = out / "orbis-unwind-link-check.so"
unwind_link = run([llvm / "ld.lld.exe", "-m", "elf_x86_64", "-shared", "--no-undefined",
    "--eh-frame-hdr", "-T", ROOT / "native/openjdk/orbis-unwind.ld",
    "--undefined=__gxx_personality_v0", runtime_host, "-L" + str(sdk / "lib"),
    "-lc++", "-lc++abi", "-lc", "-lkernel", sdk / "lib/libclang_rt.builtins-x86_64.a",
    "-o", unwind_check], out / "orbis-unwind-link-check.log")
if unwind_link["exitCode"]:
    raise SystemExit("Strict SDK unwind link check failed")


def audit_unwind(path):
    data = path.read_bytes()
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', data)
    if header[0][:7] != b'\x7fELF\x02\x01\x01' or header[2] != 62 or header[11] != 64:
        raise ValueError('Unwind check requires x86-64 ELF64')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, header[6] + i * 64)
                for i in range(header[12])]
    strings = sections[header[13]]
    names = data[strings[4]:strings[4] + strings[5]]
    by_name = {names[s[0]:].split(b'\0', 1)[0].decode(): (i, s)
               for i, s in enumerate(sections)}
    symbols = {}
    for section in sections:
        if section[1] != 2:
            continue
        strings = sections[section[6]]
        table = data[strings[4]:strings[4] + strings[5]]
        for position in range(section[4], section[4] + section[5], 24):
            name, info, other, index, value, size = struct.unpack_from('<IBBHQQ', data, position)
            symbols[table[name:].split(b'\0', 1)[0].decode()] = (index, value)
    ranges = {}
    for name in ('.eh_frame', '.eh_frame_hdr'):
        index, section = by_name[name]
        start, end = symbols['__' + name[1:] + '_start'], symbols['__' + name[1:] + '_end']
        if section[5] == 0 or not section[2] & 2 or start != (index, section[3]) or end != (index, section[3] + section[5]):
            raise ValueError('Unwind boundaries do not describe the real allocated section: ' + name)
        ranges[name] = {'start': hex(start[1]), 'end': hex(end[1]), 'bytes': section[5]}
    if symbols.get('__gxx_personality_v0', (0, 0))[0] == 0:
        raise ValueError('SDK C++ personality was not linked')
    return {'status': 'passed', 'scope': 'Strict SDK ELF link and real section/symbol bounds only; no console unwinding executed',
            'sections': ranges, 'sha256': hashlib.sha256(data).hexdigest()}


unwind_audit = audit_unwind(unwind_check)
link_report = {"schema": 1, "sourceCommit": report["sourceCommit"],
               "componentArchiveSha256": report["hotspotComponentArchive"]["sha256"],
               "jimageArchiveSha256": jimage_report['archiveSha256'], "zlibArchiveSha256": jimage_report['zlibSha256'],
               "relocatableLink": relocatable, "strictSharedLibraryLink": strict,
               "strictSharedLibraryCandidate": str(candidate),
               "strictSharedLibraryCandidateSha256": hashlib.sha256(candidate.read_bytes()).hexdigest() if strict['exitCode'] == 0 else None,
               "runtimeHostCompile": runtime_compile,
               "runtimeHostSourceSha256": hashlib.sha256((ROOT / "native/ps4/runtime_host.cpp").read_bytes()).hexdigest(),
               "unwindLinkScript": str(ROOT / "native/openjdk/orbis-unwind.ld"),
               "unwindLinkScriptSha256": hashlib.sha256((ROOT / "native/openjdk/orbis-unwind.ld").read_bytes()).hexdigest(),
               "unwindLinkCheck": unwind_link, "unwindBoundaryAudit": unwind_audit,
               "undefinedSymbols": errors, "jvmLibraryUsable": False, "javaExecuted": False,
               "osInitializationPolicy": "JNI_ERR while native signal ABI and runtime-image integration remain unverified",
               "physicalMemoryQueriesImplemented": any(unit["source"] == "native/openjdk/orbis_memory.cpp" and unit["compiled"] for unit in report["hotspot"]),
               "memoryQueriesConsoleVerified": False,
               "memoryQueryPolicy": "Real read-only sysctlbyname physical/page counters; unsupported or malformed values report errors, never estimated RAM",
               "threadPriorityPolicy": "Upstream disabled OS priority mode only; native mapping and scheduling changes unsupported",
               "threadLifecycleExecuted": False,
               "synchronizationStorageAdapter": "8-byte aligned mutexattr/condattr backing storage; real-import canary probe compiled separately",
               "consoleTested": False,
               "interpretation": "Strict ELF linkage validates symbol resolution only. It does not supply a verified signal ABI, runtime image, class-library integration or a loadable JVM PRX; native memory queries still require console evidence."}
(out / "link-report.json").write_text(json.dumps(link_report, indent=2) + "\n", encoding="utf-8")
(ROOT / "artifacts/openjdk-native-link.json").write_text(json.dumps(link_report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"relocatableExitCode": relocatable["exitCode"], "strictLinkExitCode": strict["exitCode"],
                  "undefinedSymbolCount": len(errors), "jvmLibraryUsable": False}, indent=2))
