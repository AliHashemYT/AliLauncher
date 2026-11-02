#!/usr/bin/env python3
"""Compile real pinned OpenJDK units with Orbis headers; never claim a JVM image."""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import time
import importlib.util
from concurrent.futures import ThreadPoolExecutor

COMMIT = "4393b4c31a406bdf46aea1c092c1828846a5b962"
ROOT = pathlib.Path(__file__).resolve().parents[2]
_overlay_spec = importlib.util.spec_from_file_location("prepare_source", ROOT / "native/openjdk/prepare-source.py")
_overlay = importlib.util.module_from_spec(_overlay_spec)
_overlay_spec.loader.exec_module(_overlay)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(command, log):
    result = subprocess.run([str(x) for x in command], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace")
    log.write_text(result.stdout, encoding="utf-8")
    return result.returncode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=pathlib.Path, default=ROOT / ".deps/openjdk17-bsd")
    parser.add_argument("--sdk", type=pathlib.Path, default=ROOT / ".deps/openorbis-0.5.4")
    parser.add_argument("--llvm", type=pathlib.Path, default=ROOT / ".deps/llvm-mingw-20250709-ucrt-x86_64/bin")
    parser.add_argument("--output", type=pathlib.Path, default=ROOT / "build/openjdk-ps4")
    parser.add_argument("--scope", choices=("foundation", "extended", "zero-core"), default="foundation")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--skip-math", action="store_true", help="Retain the already built fdlibm archive/probe without recompiling it")
    args = parser.parse_args()
    src, sdk, out = args.source.resolve(), args.sdk.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    generated = out / "generated"
    generated.mkdir(exist_ok=True)
    objects = out / "objects"
    objects.mkdir(exist_ok=True)
    commit = subprocess.check_output(["git", "-c", f"safe.directory={src.as_posix()}",
                                      "-C", str(src), "rev-parse", "HEAD"], text=True).strip()
    if commit != COMMIT:
        raise SystemExit(f"Source must be pinned to {COMMIT}; found {commit}")
    source_lock = json.loads((ROOT / "native/openjdk/source.lock.json").read_text(encoding="utf-8"))
    for locked in source_lock["files"]:
        if digest(src / locked["path"]) != locked["sha256"]:
            raise SystemExit(f"Pinned source hash differs: {locked['path']}")
    source_diff = subprocess.run(["git", "-c", f"safe.directory={src.as_posix()}", "-C", str(src),
                                  "diff", "--quiet", "HEAD", "--", "src", "make"])
    if source_diff.returncode:
        raise SystemExit("Pinned upstream source has tracked modifications; do not mix it with port adapters.")
    clang = args.llvm / "clang.exe"
    clangpp = args.llvm / "clang++.exe"
    ar = args.llvm / "llvm-ar.exe"
    common = ["--target=x86_64-pc-freebsd12-elf", "-O1", "-g", "-fPIC", "-isysroot", sdk,
              "-isystem", sdk / "include"]
    defines = ["__ORBIS__", "_GNU_SOURCE", "_ALLBSD_SOURCE", "_BSDONLY_SOURCE", "ZERO", 'ZERO_LIBARCH="amd64"', "AMD64",
               "_LP64", "VM_LITTLE_ENDIAN", "BSD", "TARGET_OS_FAMILY_bsd", "TARGET_ARCH_zero",
               "TARGET_COMPILER_gcc", "TARGET_OS_ARCH_bsd_zero", "TARGET_OS_CPU_bsd_zero",
               "INCLUDE_SUFFIX_COMPILER=_gcc", "INCLUDE_SUFFIX_OS=_bsd", "INCLUDE_SUFFIX_CPU=_zero",
               "PRODUCT", "DONT_USE_PRECOMPILED_HEADER", "INCLUDE_JVMTI=0", "INCLUDE_JVMCI=0",
               "INCLUDE_CDS=0", "INCLUDE_JFR=0", "INCLUDE_AOT=0", "INCLUDE_NMT=0",
               "INCLUDE_G1GC=0", "INCLUDE_PARALLELGC=0", "INCLUDE_ZGC=0", "INCLUDE_SHENANDOAHGC=0",
               "INCLUDE_EPSILONGC=0", "INCLUDE_SERVICES=0", "INCLUDE_MANAGEMENT=0", "INCLUDE_VM_STRUCTS=0"]
    defines += ["INCLUDE_JNI_CHECK=0"]
    includes = [generated, ROOT / "native/openjdk", ROOT / "native/openjdk/include", src / "src/hotspot/share", src / "src/hotspot/share/precompiled",
                src / "src/hotspot/os/bsd", src / "src/hotspot/os/posix",
                src / "src/hotspot/os_cpu/bsd_zero", src / "src/hotspot/cpu/zero",
                src / "src/hotspot/share/include",
                src / "src/hotspot/os/posix/include",
                src / "src/java.base/share/native/libjimage",
                src / "src/java.base/share/native/include", src / "src/java.base/unix/native/include",
                ROOT / "build/libffi-ps4/include"]
    version_text = (src / "make/conf/version-numbers.conf").read_text(encoding="utf-8")
    major = re.search(r"^DEFAULT_VERSION_CLASSFILE_MAJOR=(\d+)", version_text, re.M).group(1)
    minor = re.search(r"^DEFAULT_VERSION_CLASSFILE_MINOR=(\d+)", version_text, re.M).group(1)
    version_numbers = {name: re.search(rf"^DEFAULT_VERSION_{name}=(\d+)", version_text, re.M).group(1)
                       for name in ("FEATURE", "INTERIM", "UPDATE", "PATCH")}
    research_version = ".".join(version_numbers[name] for name in ("FEATURE", "INTERIM", "UPDATE")) + "-orbis-research"
    defines += [f"VERSION_{name}={value}" for name, value in version_numbers.items()]
    defines += ["VERSION_BUILD=0", f'VERSION_STRING="{research_version}"',
                f'HOTSPOT_VERSION_STRING="{research_version}"', 'DEBUG_LEVEL="release"',
                'HOTSPOT_VM_DISTRO="OpenJDK Orbis Research"', 'HOTSPOT_BUILD_USER="ps4java"',
                'HOTSPOT_BUILD_TIME="source-pinned"', 'HOTSPOT_LIB_ARCH="amd64"',
                'VERSION_VM_INFO="Zero research components"', 'JDK_ARCH_ABI_PROP_NAME=""',
                'ELF_ST_TYPE=ELF64_ST_TYPE']
    template = src / "src/java.base/share/native/include/classfile_constants.h.template"
    (generated / "classfile_constants.h").write_text(
        template.read_text(encoding="utf-8").replace("@@VERSION_CLASSFILE_MAJOR@@", major)
        .replace("@@VERSION_CLASSFILE_MINOR@@", minor), encoding="utf-8")
    jvmti = generated / "jvmtifiles"
    jvmti.mkdir(exist_ok=True)
    tool = out / "host-tools"
    tool.mkdir(exist_ok=True)
    boot = ROOT / ".deps/jdk-17.0.16+8/bin"
    prims = src / "src/hotspot/share/prims"
    subprocess.run([str(boot / "javac.exe"), "-d", str(tool), str(prims / "jvmtiGen.java")], check=True)
    for filename, stylesheet in (("jvmti.h", "jvmtiH.xsl"), ("jvmtiEnv.hpp", "jvmtiHpp.xsl")):
        subprocess.run([str(boot / "java.exe"), "-cp", str(tool), "jvmtiGen", "-IN", str(prims / "jvmti.xml"),
                        "-XSL", str(prims / stylesheet), "-OUT", str(jvmti / filename),
                        "-PARAM", "majorversion", "17"], check=True)
    jfr_tool = src / "make/src/classes/build/tools/jfr/GenerateJfrFiles.java"
    jfr_output = generated / "jfrfiles"
    jfr_output.mkdir(exist_ok=True)
    metadata = src / "src/hotspot/share/jfr/metadata"
    subprocess.run([str(boot / "javac.exe"), "-d", str(tool), str(jfr_tool)], check=True)
    subprocess.run([str(boot / "java.exe"), "-cp", str(tool), "build.tools.jfr.GenerateJfrFiles",
                    "--mode", "headers", "--xml", str(metadata / "metadata.xml"),
                    "--xsd", str(metadata / "metadata.xsd"), "--output", str(jfr_output)], check=True)
    cxxflags = common + ["-std=c++14", "-fno-exceptions", "-fno-rtti", "-nostdinc++",
                         "-isystem", sdk / "include/c++/v1", "-include",
                         ROOT / "native/openjdk/include/orbis_declared_compat.h"]
    cxxflags += [f"-D{x}" for x in defines]
    for include in includes:
        cxxflags += ["-I", include]
    units = ["src/hotspot/cpu/zero/assembler_zero.cpp",
             "src/hotspot/cpu/zero/bytecodeInterpreter_zero.cpp",
             "src/hotspot/cpu/zero/zeroInterpreter_zero.cpp",
             "src/hotspot/os_cpu/bsd_zero/os_bsd_zero.cpp",
             "src/hotspot/os/bsd/os_bsd.cpp",
             "src/hotspot/share/utilities/utf8.cpp",
             "src/hotspot/share/utilities/bitMap.cpp"]
    if args.scope in ("extended", "zero-core"):
        # Actual Zero, shared runtime and SerialGC source units. This deliberately
        # does not include other CPU backends, C1/C2, JVMTI, CDS, JFR or other GCs.
        directories = ["cpu/zero", "share/utilities", "share/memory", "share/oops",
                       "share/interpreter", "share/runtime", "share/gc/serial", "share/gc/shared"]
        if args.scope == "zero-core":
            directories += ["share/asm", "share/classfile", "share/ci", "share/code", "share/compiler",
                            "share/logging", "share/prims", "share/services", "os/posix", "os/bsd", "os_cpu/bsd_zero"]
        exclude = {"templateInterpreter.cpp", "templateInterpreterGenerator.cpp",
                   "javaFrameAnchor.cpp", "heapInspection.cpp", "vmStructs.cpp", "compilerEvent.cpp",
                   "bcEscapeAnalyzer.cpp", "ciTypeFlow.cpp", "classLoaderDataShared.cpp", "classLoaderExt.cpp",
                   "systemDictionaryShared.cpp", "jvmtiExport.cpp", "evmCompat.cpp", "jniCheck.cpp",
                   "heapDumper.cpp", "attachListener.cpp", "attachListener_bsd.cpp", "memBaseline.cpp",
                   "memReporter.cpp", "mallocTracker.cpp", "virtualMemoryTracker.cpp", "nmtCommon.cpp",
                   "memTracker.cpp", "nmtDCmd.cpp", "mallocSiteTable.cpp", "threadStackTracker.cpp"}
        exclude.update(name + ".cpp" for name in (
            "jvmtiGetLoadedClasses", "jvmtiThreadState", "jvmtiExtensions", "jvmtiImpl",
            "jvmtiManageCapabilities", "jvmtiRawMonitor", "jvmtiUtil", "jvmtiTrace", "jvmtiCodeBlobEvents",
            "jvmtiEnv", "jvmtiRedefineClasses", "jvmtiEnvBase", "jvmtiEnvThreadState", "jvmtiTagMap",
            "jvmtiEventController", "jvmtiClassFileReconstituter", "jvmtiTagMapTable"))
        for directory in directories:
            units.extend(path.relative_to(src).as_posix()
                         for path in (src / "src/hotspot" / directory).rglob("*.cpp")
                         if path.name not in exclude and not any(pattern in path.as_posix()
                            for pattern in ("/jvmci/", "/c1/", "/c2/", "/gc/z/", "/gc/g1/",
                                            "/gc/parallel/", "/gc/shenandoah/", "/gc/epsilon/")))
        units = sorted(set(units))
    thread_overlay, thread_details = _overlay.prepare_threads(src / "src/hotspot/os/bsd/os_bsd.cpp", out)
    units += ["native/openjdk/orbis_hotspot_primitives.cpp", "native/openjdk/orbis_module_bridge.cpp",
              "native/openjdk/orbis_memory.cpp", "native/libjava/orbis_io.cpp", "native/openjdk/orbis_signal_context.cpp",
              "generated/orbis_threads.cpp"]
    def compile_unit(unit):
        source = thread_overlay if unit.startswith("generated/") else (ROOT if unit.startswith("native/") else src) / unit
        compiled_source, overlay_details = (thread_overlay, thread_details) if unit.startswith("generated/") else _overlay.prepare_source(source, out)
        name = source.stem
        unique = unit.removeprefix("src/hotspot/").removesuffix(".cpp").replace("/", "-")
        target = objects / f"{unique}.o"
        log = out / f"{unique}.log"
        command = [clangpp] + cxxflags + ["-c", compiled_source, "-o", target]
        code = execute(command, log)
        errors = [line for line in log.read_text(encoding="utf-8").splitlines()
                  if "error:" in line]
        result = {"source": unit, "sourceSha256": digest(source), "exitCode": code,
                        "compiled": code == 0, "object": str(target) if code == 0 else None,
                        "log": str(log), "errors": errors, "command": [str(x) for x in command],
                        "overlay": overlay_details}
        print(f"HotSpot {name}: {'compiled' if code == 0 else 'blocked'}", flush=True)
        return result
    with ThreadPoolExecutor(max_workers=max(1, min(args.jobs, 8))) as pool:
        records = list(pool.map(compile_unit, units))
    partial_archive = out / "libhotspot-orbis-components.a"
    if partial_archive.is_file():
        partial_archive.unlink()
    compiled_objects = [record["object"] for record in records if record["compiled"]]
    archive_response = out / "hotspot-archive.rsp"
    archive_response.write_text("\n".join('"' + pathlib.Path(obj).as_posix() + '"'
                                        for obj in compiled_objects) + "\n", encoding="utf-8")
    partial_archive_built = bool(compiled_objects) and execute([ar, "rcs", partial_archive, "@" + str(archive_response)],
                                                               out / "hotspot-archive.log") == 0
    unresolved = []
    if partial_archive_built:
        nm = args.llvm / "llvm-nm.exe"
        def symbols(arguments):
            result = subprocess.run([str(nm)] + arguments + [str(partial_archive)], stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, encoding="utf-8", check=True)
            return {line for line in result.stdout.splitlines() if line and not line.endswith(":")}
        unresolved = sorted(symbols(["--undefined-only", "--just-symbol-name"]) -
                            symbols(["--defined-only", "--just-symbol-name"]))
        (out / "hotspot-unresolved-symbols.txt").write_text("\n".join(unresolved) + "\n", encoding="utf-8")
    math_units = sorted((src / "src/java.base/share/native/libfdlibm").glob("*.c"))
    math_objects = []
    math_records = []
    for source in ([] if args.skip_math else math_units):
        target = objects / f"fdlibm-{source.stem}.o"
        command = [clang] + common + ["-std=c99", "-fno-strict-aliasing", "-ffp-contract=off",
                                      "-D_LITTLE_ENDIAN", "-I", source.parent,
                                      "-c", source, "-o", target]
        log = out / f"fdlibm-{source.stem}.log"
        code = execute(command, log)
        math_records.append({"source": source.relative_to(src).as_posix(), "sha256": digest(source),
                             "exitCode": code, "log": str(log)})
        if code == 0:
            math_objects.append(target)
    archive = out / "libfdlibm.a"
    math_complete = len(math_objects) == len(math_units) and bool(math_units)
    if math_complete:
        math_complete = execute([ar, "rcs", archive] + math_objects, out / "fdlibm-archive.log") == 0
    if math_complete:
        code = execute([clang] + common + ["-std=c99", "-c", ROOT / "native/openjdk/fdlibm_probe.c",
                        "-o", out / "fdlibm_probe.o"], out / "fdlibm-probe.log")
        if code: raise RuntimeError("fdlibm probe compilation failed")
    if args.skip_math:
        math_complete = archive.is_file() and (out / "fdlibm_probe.o").is_file()
        math_objects = [objects / f"fdlibm-{unit.stem}.o" for unit in math_units]
        math_records = [{"source": source.relative_to(src).as_posix(), "sha256": digest(source),
                         "exitCode": None, "retainedPreviousBuild": True} for source in math_units]
    bridge_object = out / "orbis_os_bridge.o"
    bridge_command = [clangpp] + common + ["-std=c++14", "-fno-exceptions", "-fno-rtti", "-nostdinc++",
        "-isystem", sdk / "include/c++/v1", "-c", ROOT / "native/openjdk/orbis_os_bridge.cpp", "-o", bridge_object]
    bridge_code = execute(bridge_command, out / "orbis-os-bridge.log")
    bridge_archive = out / "liborbis-vm-platform.a"
    bridge_built = bridge_code == 0 and execute([ar, "rcs", bridge_archive, bridge_object],
                                               out / "orbis-os-bridge-archive.log") == 0
    subprocess.run(["python", str(ROOT / "native/openjdk/audit-abi.py")], check=True,
                   stdout=subprocess.PIPE, text=True, encoding="utf-8")
    generated_hashes = {path.relative_to(generated).as_posix(): {"sha256": digest(path)}
                        for path in generated.rglob("*") if path.is_file()}
    generated_hashes["classfile_constants.h"].update({"major": int(major), "minor": int(minor)})
    report = {"schema": 1, "createdUnix": int(time.time()), "sourceCommit": COMMIT,
              "sourceTree": source_lock["tree"], "sourceLockSha256": digest(ROOT / "native/openjdk/source.lock.json"),
              "target": "x86_64-pc-freebsd12-elf / OpenOrbis 0.5.4", "buildMethod": "direct component compile",
              "generatedHeaders": generated_hashes,
              "forcedIncludeInputs": [{"path": str(path), "sha256": digest(path)} for path in (
                  ROOT / "native/openjdk/include/orbis_declared_compat.h",
                  ROOT / "native/openjdk/include/orbis_hotspot_signal_abi.h")],
              "orbisOsBridge": {"compiled": bridge_built, "archive": str(bridge_archive) if bridge_built else None,
                  "sha256": digest(bridge_archive) if bridge_built else None,
                  "command": [str(x) for x in bridge_command], "consoleTested": False,
                  "scope": "Current pthread stack bounds plus heap mapping through existing runtime_host; signal ABI and JVM OS integration pending"},
              "scope": args.scope, "hotspot": records,
              "hotspotComponentArchive": {"built": partial_archive_built, "compiled": len(compiled_objects),
                  "selected": len(records), "sha256": digest(partial_archive) if partial_archive_built else None,
                  "archive": str(partial_archive) if partial_archive_built else None,
                  "externalSymbolCount": len(unresolved), "externalSymbols": unresolved},
              "fdlibm": {"compiled": len(math_objects), "total": len(math_units),
              "archiveBuilt": math_complete, "archive": str(archive) if math_complete else None,
              "sha256": digest(archive) if math_complete else None, "sources": math_records},
              "jvmLibraryBuilt": False, "java17Available": False, "consoleTested": False,
              "warning": "Component compilation is not a linked JVM, Java execution, or console validation."}
    report_path = out / "compile-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (ROOT / "artifacts/openjdk-native-compile.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"fdlibm: {len(math_objects)}/{len(math_units)}; archive={math_complete}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
