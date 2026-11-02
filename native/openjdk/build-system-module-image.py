#!/usr/bin/env python3
"""Link an audited java.base system-metadata variant without importing host classes."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PIN = "4393b4c31a406bdf46aea1c092c1828846a5b962"
JDK = ROOT / ".deps/jdk-17.0.16+8"
SRC = ROOT / ".deps/openjdk17-bsd"
PLUGIN = "src/jdk.jlink/share/classes/jdk/tools/jlink/internal/plugins/SystemModulesPlugin.java"
HOST_PLUGIN = "jdk.jlink/jdk/tools/jlink/internal/plugins/SystemModulesPlugin.java"

def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def item(path):
    path = Path(path).resolve()
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": digest(path)}

def verify(record):
    actual = item(record["path"])
    if actual["sha256"] != record["sha256"] or actual["bytes"] != record["bytes"]:
        raise ValueError("Changed source-image input: " + record["path"])
    return actual

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-report", type=Path, default=ROOT / "artifacts/openjdk-runtime-image.json")
    ap.add_argument("--output", type=Path, default=Path("D:/PS4-Java-Builds/system-module-image"))
    ap.add_argument("--report", type=Path, default=ROOT / "artifacts/openjdk-runtime-system-modules.json")
    args = ap.parse_args()
    run = args.output.resolve() / dt.datetime.now(dt.UTC).strftime("run-%Y%m%dT%H%M%S%fZ")
    run.mkdir(parents=True)
    report = {"schema": 1, "sourceCommit": PIN, "status": "building", "directory": str(run),
              "scope": "source-built BSD java.base with jlink-generated system-module metadata",
              "hostClassesCopied": False, "nativeLibrariesIncluded": False,
              "orbisRuntimeCompatible": False, "javaExecutedOnPs4": False,
              "commands": [], "blockers": []}
    env = os.environ.copy()
    for key in ("_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "CLASSPATH"):
        env.pop(key, None)
    report["javaEnvironmentPolicy"] = "Ambient Java options/classpath removed from child processes"
    def execute(name, command):
        log = run / (name + ".log")
        with log.open("w", encoding="utf-8") as f:
            result = subprocess.run([str(x) for x in command], cwd=ROOT, env=env,
                                    stdout=f, stderr=subprocess.STDOUT, text=True)
        report["commands"].append({"name": name, "command": [str(x) for x in command],
                                   "exitCode": result.returncode, "log": str(log)})
        print(name + ": " + str(result.returncode), flush=True)
        if result.returncode:
            raise RuntimeError(name + " failed: " + log.read_text(encoding="utf-8")[-4000:])
        return log
    try:
        base = json.loads(args.base_report.read_text(encoding="utf-8-sig"))
        if base.get("status") != "built_candidate" or base.get("sourceCommit") != PIN or base.get("hostClassesCopied") is not False:
            raise ValueError("Source-image report is not a pinned source-built candidate")
        report["builder"] = item(__file__)
        report["baseImageBuildReport"] = item(args.base_report)
        report["baseRuntimeImage"] = verify(base["runtimeImage"])
        report["javaBaseJmod"] = verify(base["javaBaseJmod"])
        report["sourceClassFiles"] = [verify(x) for x in base["classFiles"]]
        if len(report["sourceClassFiles"]) != 6423:
            raise ValueError("Unexpected source class count")
        git = ["git", "-c", "safe.directory=" + str(SRC), "-C", str(SRC)]
        if subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip() != PIN:
            raise ValueError("Pinned source commit mismatch")
        if subprocess.check_output([*git, "status", "--porcelain", "--untracked-files=no"], text=True).strip():
            raise ValueError("Pinned source contains tracked changes")
        with zipfile.ZipFile(JDK / "lib/src.zip") as z:
            host_source = z.read(HOST_PLUGIN)
        pinned_source = (SRC / PLUGIN).read_bytes()
        normalize = lambda b: b.replace(b"\r\n", b"\n")
        if normalize(host_source) != normalize(pinned_source):
            raise ValueError("Executed host jlink plugin source differs from pinned plugin")
        (run / "host-SystemModulesPlugin.java").write_bytes(host_source)
        report["systemModulesPlugin"] = {
            "pinnedSource": item(SRC / PLUGIN), "hostSourceArchive": item(JDK / "lib/src.zip"),
            "hostSourceEntry": HOST_PLUGIN, "hostSource": item(run / "host-SystemModulesPlugin.java"),
            "normalizedSourceSha256": hashlib.sha256(normalize(host_source)).hexdigest(),
            "normalizedPinnedSourceIdentical": True, "generatedClassMajor": 52,
            "generatedResourcePolicy": "Only SystemModulesMap.class replaced and SystemModules$all.class added; all other resources byte-identical",
            "sourceBehavior": {"passesOtherResourcesUnchanged": True, "mayAddModulePackages": True,
                               "defaultUsesAllWhenAllModulesResolved": True}}
        report["hostTools"] = [item(JDK / "bin" / name) for name in ("java.exe", "javac.exe", "jlink.exe", "jimage.exe", "javap.exe")]
        report["hostToolRelease"] = item(JDK / "release")
        report["executedHostModules"] = item(JDK / "lib/modules")
        report["verificationSource"] = item(ROOT / "native/openjdk/system-module-image-verify.java")
        jmod = Path(report["javaBaseJmod"]["path"])
        if sorted(p.name for p in jmod.parent.glob("*.jmod")) != ["java.base.jmod"]:
            raise ValueError("Module path must contain only the source-built java.base jmod")
        report["jlinkPluginPolicy"] = {"system-modules": "enabled", "generate-jli-classes": "disabled",
                                       "compression": "default-uncompressed", "endian": "little", "modules": ["java.base"]}
        for suffix in ("a", "b"):
            image = run / ("image-" + suffix)
            execute("link-system-metadata-" + suffix, [JDK / "bin/jlink.exe", "--module-path", jmod.parent,
                "--add-modules", "java.base", "--output", image, "--endian", "little",
                "--disable-plugin", "generate-jli-classes", "--no-man-pages", "--no-header-files"])
            execute("verify-jimage-" + suffix, [JDK / "bin/jimage.exe", "verify", image / "lib/modules"])
        first = item(run / "image-a/lib/modules")
        second = item(run / "image-b/lib/modules")
        if first["bytes"] != second["bytes"] or first["sha256"] != second["sha256"]:
            raise ValueError("Independent jlink runs produced different module image bytes")
        exports = ["--add-exports", "java.base/jdk.internal.jimage=ALL-UNNAMED",
                   "--add-exports", "java.base/jdk.internal.module=ALL-UNNAMED"]
        execute("compile-structural-verifier", [JDK / "bin/javac.exe", *exports,
                "-d", run / "tools", ROOT / "native/openjdk/system-module-image-verify.java"])
        classes = Path(base["directory"]) / "classes/java.base"
        if not classes.exists():
            classes = Path(base["classFiles"][0]["path"]).parents[3]
        # Existing source-image builder records class output as directory/classes.
        if not (classes / "module-info.class").exists():
            classes = Path(base["directory"]) / "classes"
        if not (classes / "module-info.class").exists():
            raise ValueError("Cannot find original pinned-source class tree")
        audits = []
        for suffix in ("a", "b"):
            log = execute("audit-image-" + suffix, [JDK / "bin/java.exe", *exports, "-cp", run / "tools",
                "SystemModuleImageVerifier", run / ("image-" + suffix) / "lib/modules",
                report["baseRuntimeImage"]["path"], classes, jmod, JDK / "lib/modules", run / ("generated-" + suffix)])
            audits.append(json.loads(log.read_text(encoding="utf-8")))
        if audits[0] != audits[1]:
            raise ValueError("Independent structural audits differ")
        report["imageClassVerification"] = audits[0]
        report["generatedMetadata"] = [item(p) for p in sorted((run / "generated-a").rglob("*.class"))]
        execute("disassemble-generated-metadata", [JDK / "bin/javap.exe", "-v", "-p", "-c", "-classpath", run / "generated-a",
                "jdk.internal.module.SystemModulesMap", "jdk.internal.module.SystemModules$all"])
        report["generatedMetadataDisassembly"] = item(run / "disassemble-generated-metadata.log")
        report["runtimeImage"] = first
        report["reproduction"] = {"status": "passed", "identicalSha256": True, "independentJlinkRuns": 2,
                                  "firstImage": first, "secondImage": second, "structuralAuditsIdentical": True}
        report["status"] = "built_candidate"
        report["blockers"] = [{"phase": "native_runtime", "reason": "Java VM creation, bytecode/JNI execution and Orbis native dependencies remain unverified; java.base only is not a complete Minecraft runtime."}]
    except Exception as exc:
        report["status"] = "failed"
        report["blockers"].append({"phase": "build_or_audit", "reason": str(exc)})
        raise
    finally:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "report": str(args.report), "runtimeImage": report["runtimeImage"]}), flush=True)

if __name__ == "__main__":
    main()
