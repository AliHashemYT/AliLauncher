#!/usr/bin/env python3
"""Validate image provenance, exact class comparison, and malformed-input rejection."""
from __future__ import annotations
import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "artifacts/openjdk-runtime-system-modules.json"
PIN = "4393b4c31a406bdf46aea1c092c1828846a5b962"
JDK = ROOT / ".deps/jdk-17.0.16+8"

def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def validate(report, check_files=False):
    if report.get("status") != "built_candidate" or report.get("sourceCommit") != PIN:
        raise ValueError("Wrong image build status/source")
    if report.get("hostClassesCopied") is not False or report.get("javaExecutedOnPs4") is not False or report.get("orbisRuntimeCompatible") is not False:
        raise ValueError("Unproved runtime/host-class claim")
    audit = report["imageClassVerification"]
    exact = {"status": "passed", "imageSourceClassByteComparisons": 6422,
             "addedMetadataClasses": 1, "replacedMetadataClasses": 1,
             "generatedMetadataClassMajor": 52, "sourceClassMajor": 61,
             "descriptorBytesPreserved": True, "moduleTarget": "freebsd-amd64",
             "generatedMetadataDiffersFromHost": True, "candidateClassesExecuted": False}
    for key, value in exact.items():
        if type(audit.get(key)) is not type(value) or audit.get(key) != value:
            raise ValueError("Wrong class audit: " + key)
    if type(audit.get("unchangedBaselineResources")) is not int or audit["unchangedBaselineResources"] < 6422:
        raise ValueError("Incomplete resource audit")
    plugin = report["systemModulesPlugin"]
    if plugin.get("normalizedPinnedSourceIdentical") is not True or plugin.get("generatedClassMajor") != 52:
        raise ValueError("Plugin source parity unverified")
    rep = report["reproduction"]
    if rep.get("status") != "passed" or rep.get("independentJlinkRuns") != 2 or rep.get("identicalSha256") is not True or rep.get("structuralAuditsIdentical") is not True:
        raise ValueError("Independent image reproduction failed")
    first, second = rep["firstImage"], rep["secondImage"]
    if Path(first["path"]).resolve() == Path(second["path"]).resolve() or first["sha256"] != second["sha256"] or first["bytes"] != second["bytes"]:
        raise ValueError("Independent reproduction images not identical")
    if report["runtimeImage"] != first or first["sha256"] == report["baseRuntimeImage"]["sha256"]:
        raise ValueError("Variant image provenance invalid")
    if report["jlinkPluginPolicy"]["generate-jli-classes"] != "disabled" or report["jlinkPluginPolicy"]["system-modules"] != "enabled" or report["jlinkPluginPolicy"]["modules"] != ["java.base"]:
        raise ValueError("Unexpected link policy")
    if len(report["sourceClassFiles"]) != 6423 or len(report["generatedMetadata"]) != 2:
        raise ValueError("Incomplete class provenance")
    if check_files:
        def files(obj):
            if isinstance(obj, dict):
                if "path" in obj and "sha256" in obj and "bytes" in obj:
                    p = Path(obj["path"])
                    if p.stat().st_size != obj["bytes"] or sha(p) != obj["sha256"]:
                        raise ValueError("Changed image provenance input: " + str(p))
                for x in obj.values(): files(x)
            elif isinstance(obj, list):
                for x in obj: files(x)
        files(report)

def main():
    report = json.loads(REPORT.read_text())
    validate(report, True)
    results = [{"case": "current-image-provenance-and-all-file-hashes", "status": "passed"}]
    failures = {
        "host-core-class-claim": lambda r: r.update(hostClassesCopied=True),
        "false-console-java-claim": lambda r: r.update(javaExecutedOnPs4=True),
        "false-runtime-readiness-claim": lambda r: r.update(orbisRuntimeCompatible=True),
        "wrong-source-pin": lambda r: r.update(sourceCommit="0" * 40),
        "missing-plugin-parity": lambda r: r["systemModulesPlugin"].update(normalizedPinnedSourceIdentical=False),
        "wrong-generated-version": lambda r: r["imageClassVerification"].update(generatedMetadataClassMajor=61),
        "changed-descriptor": lambda r: r["imageClassVerification"].update(descriptorBytesPreserved=False),
        "missing-core-class-audit": lambda r: r["imageClassVerification"].update(imageSourceClassByteComparisons=6421),
        "borrowed-host-metadata": lambda r: r["imageClassVerification"].update(generatedMetadataDiffersFromHost=False),
        "enabled-host-jli-generation": lambda r: r["jlinkPluginPolicy"].update({"generate-jli-classes": "enabled"}),
        "single-image-passed-off-as-two": lambda r: r["reproduction"].update(secondImage=copy.deepcopy(r["reproduction"]["firstImage"])),
        "changed-reproduction-hash": lambda r: r["reproduction"]["secondImage"].update(sha256="0" * 64),
    }
    for name, mutate in failures.items():
        r = copy.deepcopy(report); mutate(r)
        try: validate(r)
        except (ValueError, KeyError): results.append({"case": name, "status": "rejected"})
        else: raise AssertionError("Malformed report accepted: " + name)
    run = Path(report["directory"])
    classes = Path(json.loads(Path(report["baseImageBuildReport"]["path"]).read_text())["directory"]) / "classes/java.base"
    exports = ["--add-exports", "java.base/jdk.internal.jimage=ALL-UNNAMED", "--add-exports", "java.base/jdk.internal.module=ALL-UNNAMED"]
    with tempfile.TemporaryDirectory(prefix="system-module-negative-", dir=run) as tmp:
        tmp = Path(tmp).resolve()
        if not tmp.is_relative_to(run.resolve()):
            raise ValueError("Temporary test directory outside owned build run")
        baseline_copy = tmp / "original-modules-copy"
        shutil.copyfile(report["baseRuntimeImage"]["path"], baseline_copy)
        corrupt_classes = tmp / "classes/java.base"
        corrupt = corrupt_classes / "java/lang/Object.class"
        corrupt.parent.mkdir(parents=True)
        original = (classes / "java/lang/Object.class").read_bytes()
        corrupt.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        cases = [("original-image-missing-generated-metadata", str(baseline_copy), classes),
                 ("host-image-unexpected-platform-resources", str(JDK / "lib/modules"), classes),
                 ("changed-pinned-source-class", report["runtimeImage"]["path"], corrupt_classes)]
        for name, image, input_classes in cases:
            command = [str(JDK / "bin/java.exe"), *exports, "-cp", str(run / "tools"), "SystemModuleImageVerifier",
                       image, report["baseRuntimeImage"]["path"], str(input_classes), report["javaBaseJmod"]["path"],
                       str(JDK / "lib/modules"), str(tmp / name)]
            env = os.environ.copy()
            for key in ("_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "CLASSPATH"):
                env.pop(key, None)
            result = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if result.returncode == 0 or "AssertionError" not in result.stdout:
                raise AssertionError("Malformed actual image/class input not rejected: " + name)
            results.append({"case": name, "status": "rejected", "actualVerifierExitCode": result.returncode})
    output = {"schema": 1, "status": "passed", "testsPassed": len(results),
              "buildReport": {"path": str(REPORT), "sha256": sha(REPORT), "bytes": REPORT.stat().st_size},
              "verifierSource": report["verificationSource"], "tests": results,
              "testSource": {"path": str(Path(__file__).resolve()), "sha256": sha(__file__), "bytes": Path(__file__).stat().st_size},
              "candidateClassesExecuted": False, "consoleTested": False,
              "generatedAtUtc": dt.datetime.now(dt.UTC).isoformat()}
    (ROOT / "artifacts/openjdk-runtime-system-modules-reference.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({"status": "passed", "testsPassed": len(results), "buildReportSha256": sha(REPORT)}))

if __name__ == "__main__": main()
