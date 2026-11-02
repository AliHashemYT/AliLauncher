#!/usr/bin/env python3
"""Check source-image provenance and independent byte-for-byte reproduction."""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import shlex

ROOT = Path(__file__).resolve().parents[2]
PIN = "4393b4c31a406bdf46aea1c092c1828846a5b962"


@lru_cache(maxsize=None)
def digest(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def valid(report):
    try:
        if report["status"] != "built_candidate" or report["sourceCommit"] != PIN:
            return False
        if any(report[key] for key in ("orbisRuntimeCompatible", "javaExecutedOnPs4", "hostClassesCopied", "nativeLibrariesIncluded")):
            return False
        evidence = report["imageClassVerification"]
        if evidence["status"] != "passed" or evidence["candidateClassesExecuted"]:
            return False
        if evidence["imageClassByteComparisons"] != report["classCount"] or evidence["java17Headers"] != report["classCount"]:
            return False
        if evidence["windowsClassesAbsent"] != 3 or evidence["requiredBootstrapAndBsdClasses"] < 22:
            return False
        if report["selectedSourceCount"] != len(report["javaSources"]) or report["classCount"] != len(report["classFiles"]):
            return False
        commands = {command["name"]: command for command in report["commands"]}
        if any(command["exitCode"] for command in commands.values()):
            return False
        link = commands["link-bytecode-image"]["command"]
        if not all(token in link for token in ("little", "generate-jli-classes", "system-modules")):
            return False
        jmod = commands["create-java-base-jmod"]["command"]
        if jmod[jmod.index("--target-platform") + 1] != "freebsd-amd64":
            return False
        compile_command = commands["compile-java-base"]["command"]
        args_file = Path(next(argument[1:] for argument in compile_command if argument.startswith("@")))
        arguments = shlex.split(args_file.read_text(encoding="utf-8"))
        if arguments[arguments.index("--system") + 1] != "none":
            return False
        records = [report["runtimeImage"], report["javaBaseJmod"], report["builder"], report["imageVerifier"], report["targetConstantCompiler"]]
        records += [entry for key in ("javaSources", "classFiles", "generatedSources", "sourceGenerationInputs", "targetConstantInputs",
                                     "licenseInputs", "generatedData", "hostTools") for entry in report[key]]
        for entry in records:
            if digest(entry["path"]) != entry["sha256"] or Path(entry["path"]).stat().st_size != entry["bytes"]:
                return False
        if Path(report["runtimeImage"]["path"]).read_bytes()[:4] != bytes.fromhex("dadafeca"):
            return False
        return True
    except (OSError, KeyError, ValueError, TypeError, StopIteration):
        return False


def main():
    current_path = ROOT / "artifacts/openjdk-runtime-image.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    first_path = Path("D:/PS4-Java-Builds/runtime-image-repro/verified-first-build-report.json")
    first = json.loads(first_path.read_text(encoding="utf-8"))
    checks = {"current_source_image_inputs_match": valid(current)}
    mutations = {
        "reject_wrong_source_commit": lambda data: data.update(sourceCommit="0" * 40),
        "reject_host_classes_claim": lambda data: data.update(hostClassesCopied=True),
        "reject_native_runtime_claim": lambda data: data.update(orbisRuntimeCompatible=True),
        "reject_console_execution_claim": lambda data: data.update(javaExecutedOnPs4=True),
        "reject_class_count_mismatch": lambda data: data.update(classCount=data["classCount"] + 1),
        "reject_forged_image_hash": lambda data: data["runtimeImage"].update(sha256="0" * 64),
        "reject_forged_source_hash": lambda data: data["javaSources"][0].update(sha256="0" * 64),
        "reject_forged_class_hash": lambda data: data["classFiles"][0].update(sha256="0" * 64),
        "reject_forged_target_header_hash": lambda data: data["targetConstantInputs"][0].update(sha256="0" * 64),
        "reject_unverified_image_bytes": lambda data: data["imageClassVerification"].update(status="not_run"),
        "reject_failed_generator": lambda data: data["commands"][0].update(exitCode=1),
    }
    for name, mutation in mutations.items():
        candidate = deepcopy(current)
        mutation(candidate)
        checks[name] = not valid(candidate)
    first_image = Path(first["runtimeImage"]["path"])
    current_image = Path(current["runtimeImage"]["path"])
    checks["distinct_independent_build_directories"] = Path(first["directory"]).resolve() != Path(current["directory"]).resolve()
    checks["first_image_hash_matches_immutable_receipt"] = digest(str(first_image)) == first["runtimeImage"]["sha256"]
    checks["current_image_hash_matches_receipt"] = digest(str(current_image)) == current["runtimeImage"]["sha256"]
    checks["independent_jimage_bytes_identical"] = first_image.read_bytes() == current_image.read_bytes()
    old_classes = {Path(entry["path"]).relative_to(Path(first["directory"]) / "classes/java.base").as_posix(): entry["sha256"]
                   for entry in first["classFiles"]}
    new_classes = {Path(entry["path"]).relative_to(Path(current["directory"]) / "classes/java.base").as_posix(): entry["sha256"]
                   for entry in current["classFiles"]}
    checks["independent_class_sets_and_bytes_identical"] = old_classes == new_classes
    result = {"schema": 1, "status": "passed" if all(checks.values()) else "failed", "checks": checks,
              "checkCount": len(checks), "firstBuildReport": {"path": str(first_path), "sha256": digest(str(first_path))},
              "currentBuildReport": {"path": str(current_path), "sha256": digest(str(current_path))},
              "runtimeImageSha256": current["runtimeImage"]["sha256"], "imageBytesCompared": current["runtimeImage"]["bytes"],
              "classCount": current["classCount"], "candidateBytecodeExecuted": False, "ps4RuntimeCompatible": False}
    target = ROOT / "artifacts/openjdk-runtime-image-reference.json"
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
