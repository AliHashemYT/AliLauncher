#!/usr/bin/env python3
"""Freeze hash-bound diagnostic inputs after a verified package delivery.

Creation refuses any existing destination. --dry-run validates without copying.
--inspect-index validates historical copies without reading current native sources.
Bare hashes without a recorded path are provenance labels, not copy bindings.
"""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(value):
    require(type(value) is str and SHA256.fullmatch(value) is not None,
            "Invalid SHA-256: " + repr(value))
    return value


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path, expected=None):
    raw = Path(path).read_bytes()
    if expected is not None:
        require(hashlib.sha256(raw).hexdigest() == sha(expected),
                "JSON changed: " + str(path))
    value = json.loads(raw.decode("utf-8-sig"))
    require(type(value) is dict, "Expected JSON object: " + str(path))
    return value, hashlib.sha256(raw).hexdigest()


def reference(value, label):
    require(type(value) is dict and type(value.get("path")) is str and value["path"],
            "Missing reference path: " + label)
    return Path(value["path"]).resolve(), sha(value.get("sha256"))


class Inputs:
    """Collect distinct original paths, checking every binding before any copy."""

    def __init__(self, workspace):
        self.workspace = Path(workspace).resolve()
        self.files = {}
        self.expanded = set()

    def bind(self, path, expected, expand=False):
        path, expected = Path(path).resolve(), sha(expected)
        if path in self.files:
            require(self.files[path] == expected, "Conflicting hashes: " + str(path))
        else:
            require(path.is_file(), "Missing bound file: " + str(path))
            require(digest(path) == expected, "Hash mismatch: " + str(path))
            self.files[path] = expected
        if expand and path.suffix.lower() == ".json" and path not in self.expanded:
            self.expanded.add(path)
            value, _ = read_json(path, expected)
            self.tree(value)
        return path

    def tree(self, value):
        if type(value) is list:
            for child in value:
                self.tree(child)
            return
        if type(value) is not dict:
            return
        for key, expected in value.items():
            path_key = key[:-6] if key.endswith("Sha256") else None
            if key == "sha256":
                choices = [name for name in ("path", "archive")
                           if type(value.get(name)) is str and value[name]]
                require(len(choices) <= 1, "Ambiguous path/archive SHA binding")
                path_key = choices[0] if choices else None
            if path_key and type(value.get(path_key)) is str and value[path_key]:
                self.bind(value[path_key], expected)
            # Some reports use absolute paths as map keys instead of path/sha256 rows.
            if (type(expected) is str and SHA256.fullmatch(expected)
                    and Path(key).is_absolute()):
                self.bind(key, expected)
        if "nativeStatHeaderSha256" in value:
            self.bind(self.workspace / "native/openjdk/orbis_file_stat.h",
                      value["nativeStatHeaderSha256"])
        overrides = value.get("vmStartupOverrides")
        if overrides is not None:
            require(type(overrides) is list, "Invalid VM startup overrides")
            for override in overrides:
                require(type(override) is dict and type(override.get("source")) is str,
                        "Invalid VM startup override")
                relative = Path(override["source"])
                require(not relative.is_absolute() and ".." not in relative.parts,
                        "Unsafe pinned VM source path")
                self.bind(self.workspace / ".deps/openjdk17-bsd" / relative,
                          override.get("originalSha256"))
        for key, child in value.items():
            if key not in ("vmStartupOverrides", "vmStartupTracePhases"):
                self.tree(child)


def validate_delivery(delivery, build, upload, emulator, version, package_path=None):
    require(type(delivery.get("schema")) is int and delivery["schema"] == 1
            and delivery.get("appVersion") == version
            and delivery.get("transferVerified") is True,
            "Delivery is not verified for the requested version")
    require(all(delivery.get(key) is False for key in
                ("consoleStartupVerified", "javaExecutedOnPs4", "nativePlay")),
            "Delivery exceeds the pending-console preservation scope")
    package_sha = sha(delivery.get("packageSha256"))
    size = delivery.get("packageBytes")
    require(type(size) is int and size > 0, "Invalid package byte count")
    require(type(delivery.get("package")) is str and delivery["package"],
            "Missing delivery package path")
    package = Path(delivery["package"]).resolve()
    if package_path is not None:
        require(package == Path(package_path).resolve() and package.stat().st_size == size
                and digest(package) == package_sha, "Delivered package hash/bytes mismatch")
    require(type(build.get("schema")) is int and build["schema"] == 1
            and build.get("appVersion") == version and build.get("target") == "ps4"
            and build.get("probe") == "diagnostic" and build.get("titleId") == "PSJV00001"
            and build.get("firmwareTarget") == "11.00"
            and build.get("packageValidation") == "passed"
            and build.get("zeroBootstrap") is True and build.get("jniExecuted") is False
            and build.get("javaExecuted") is False and build.get("sha256") == package_sha
            and build.get("pkg") == package.name, "Build/package identity mismatch")
    require(type(upload.get("schema")) is int and upload["schema"] == 1
            and upload.get("appVersion") == version
            and upload.get("status") == "uploaded_and_readback_verified"
            and upload.get("sha256") == package_sha and type(upload.get("bytes")) is int
            and upload["bytes"] == size and type(upload.get("local")) is str
            and Path(upload["local"]).resolve() == package
            and upload.get("remote") == delivery.get("remote")
            == "/data/pkg/PS4-Java-Diagnostics-" + version + ".pkg",
            "Upload/readback receipt does not bind the delivered package")
    require(type(emulator.get("schema")) is int and emulator["schema"] == 1
            and emulator.get("evidence") == "emulator-only"
            and emulator.get("consoleValidated") is False and emulator.get("status") == "passed"
            and emulator.get("naturalExit") is True and type(emulator.get("exitCode")) is int
            and emulator["exitCode"] == 0 and emulator.get("zeroBootstrap") is True,
            "Missing passed emulator guard evidence")


def prepare(delivery_path, version, workspace=ROOT, runtime_report=None):
    delivery_path = Path(delivery_path).resolve()
    delivery, delivery_sha = read_json(delivery_path)
    version = version or delivery.get("appVersion")
    require(type(version) is str and re.fullmatch(r"[0-9]+\.[0-9]+", version),
            "Invalid diagnostic version")
    build_path, build_sha = reference(delivery.get("buildEvidence"), "build evidence")
    upload_path, upload_sha = reference(delivery.get("uploadReceipt"), "upload receipt")
    emulator_path, emulator_sha = reference(delivery.get("emulatorReport"), "emulator report")
    build, _ = read_json(build_path, build_sha)
    upload, _ = read_json(upload_path, upload_sha)
    emulator, _ = read_json(emulator_path, emulator_sha)
    validate_delivery(delivery, build, upload, emulator, version,
                      package_path=delivery.get("package"))
    inputs = Inputs(workspace)
    for path, expected in ((delivery_path, delivery_sha), (build_path, build_sha),
                           (upload_path, upload_sha), (emulator_path, emulator_sha)):
        inputs.bind(path, expected)
    report_path = inputs.bind(runtime_report or Path(workspace) / "artifacts/openjdk-zero-runtime-build.json",
                             build.get("zeroBuildReportSha256"))
    runtime, _ = read_json(report_path, build["zeroBuildReportSha256"])
    require(runtime == build.get("zeroBuild"), "Runtime report differs from build evidence")
    require(type(build.get("zeroAddedReferences")) is list,
            "Missing diagnostic reference receipts")
    inputs.tree(build)
    # These diagnostic references have the same absolute-path binding contract
    # as build evidence. Other JSON inputs are frozen as reports; their own
    # schemas can contain relative provenance labels rather than copy paths.
    for receipt in build["zeroAddedReferences"]:
        path, expected = reference(receipt, "diagnostic reference")
        inputs.bind(path, expected, expand=True)
    if build.get("nioNativeMetadataProbe") is True:
        for key in ("reference", "targetBuild"):
            path, expected = reference(build["nioMetadataInputs"][key], "NIO " + key)
            inputs.bind(path, expected, expand=True)
    index = {
        "schema": 1, "appVersion": version, "packageSha256": delivery["packageSha256"],
        "buildEvidence": str(build_path), "buildEvidenceSha256": build_sha,
        "deliveryReceipt": str(delivery_path), "deliveryReceiptSha256": delivery_sha,
        "uploadReceipt": {"path": str(upload_path), "sha256": upload_sha},
        "emulatorReport": {"path": str(emulator_path), "sha256": emulator_sha},
        "scope": "Historical " + version + " hash-bound sources, headers, reports, objects, archives "
                 "and reference receipts; never current-source or console success proof.",
        "consoleStartupVerified": False, "javaExecutedOnPs4": False, "nativePlay": False,
        "files": [],
    }
    return inputs, index, build_path.parent / "preserved-inputs"


def freeze(inputs, index, destination):
    destination = Path(destination).resolve()
    require(not destination.exists(), "Preservation destination already exists: " + str(destination))
    # Recheck the entire closure before creating any output, including reports
    # parsed during discovery. Copies are checked again to detect a later race.
    for path, expected in inputs.files.items():
        require(digest(path) == expected, "Input changed before copying: " + str(path))
    destination.mkdir(parents=True, exist_ok=False)
    created = []
    try:
        for ordinal, (original, expected) in enumerate(sorted(inputs.files.items(), key=lambda row: str(row[0]))):
            name = re.sub(r"[^A-Za-z0-9._-]", "_", original.name)[:120]
            target = destination / (f"{ordinal:04d}-{expected[:16]}-" + name)
            with original.open("rb") as source, target.open("xb") as output:
                created.append(target)
                shutil.copyfileobj(source, output, 1024 * 1024)
            copied = digest(target)
            require(copied == expected, "Copied hash mismatch: " + str(original))
            index["files"].append({"originalPath": str(original), "expectedSha256": expected,
                                   "preservedPath": str(target), "preservedSha256": copied,
                                   "bytes": target.stat().st_size, "binding": "frozen_build_evidence"})
        index_path = destination / "index.json"
        with index_path.open("x", encoding="utf-8", newline="\n") as output:
            created.append(index_path)
            output.write(json.dumps(index, indent=2, allow_nan=False) + "\n")
        return index_path
    except Exception:
        for path in reversed(created):
            path.unlink()
        destination.rmdir()
        index["files"].clear()
        raise


def inspect_index(index_path, expected):
    index_path = Path(index_path).resolve()
    index, index_sha = read_json(index_path, expected)
    require(type(index.get("schema")) is int and index["schema"] == 1
            and type(index.get("files")) is list and index["files"], "Invalid preservation index")
    originals, targets = {}, set()
    for row in index["files"]:
        require(type(row) is dict and type(row.get("originalPath")) is str
                and row["originalPath"] and type(row.get("preservedPath")) is str
                and row["preservedPath"], "Invalid preservation file row")
        original, target = Path(row["originalPath"]).resolve(), Path(row["preservedPath"]).resolve()
        expected_sha = sha(row.get("expectedSha256"))
        require(original not in originals and target not in targets
                and target.is_relative_to(index_path.parent) and target != index_path,
                "Duplicate or unsafe preservation path")
        require(row.get("binding") == "frozen_build_evidence"
                and sha(row.get("preservedSha256")) == expected_sha
                and type(row.get("bytes")) is int and row["bytes"] >= 0
                and target.stat().st_size == row["bytes"] and digest(target) == expected_sha,
                "Preserved file hash/bytes mismatch: " + str(original))
        originals[original] = (target, expected_sha)
        targets.add(target)

    def historical(path, expected_sha):
        original = Path(path).resolve()
        target, frozen_sha = originals.get(original, (original, expected_sha))
        require(frozen_sha == sha(expected_sha), "Historical binding conflicts: " + str(original))
        return read_json(target, expected_sha)[0]

    delivery = historical(index.get("deliveryReceipt", ""), index.get("deliveryReceiptSha256"))
    build = historical(index.get("buildEvidence", ""), index.get("buildEvidenceSha256"))
    upload_path, upload_sha = reference(index.get("uploadReceipt"), "index upload receipt")
    emulator_path, emulator_sha = reference(index.get("emulatorReport"), "index emulator report")
    upload, emulator = historical(upload_path, upload_sha), historical(emulator_path, emulator_sha)
    require(index.get("packageSha256") == delivery.get("packageSha256")
            and delivery.get("buildEvidence") == {"path": index["buildEvidence"], "sha256": index["buildEvidenceSha256"]}
            and delivery.get("uploadReceipt") == index["uploadReceipt"]
            and delivery.get("emulatorReport") == index["emulatorReport"],
            "Preservation/delivery bindings differ")
    validate_delivery(delivery, build, upload, emulator, index.get("appVersion"))
    return {"status": "historical_copies_verified", "index": str(index_path),
            "sha256": index_sha, "appVersion": index["appVersion"], "files": len(originals)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--delivery", type=Path)
    mode.add_argument("--inspect-index", type=Path)
    parser.add_argument("--index-sha256", help="Required pinned index hash for inspection")
    parser.add_argument("--version")
    parser.add_argument("--workspace", type=Path, default=ROOT)
    parser.add_argument("--runtime-report", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.inspect_index:
        if not args.index_sha256:
            parser.error("--inspect-index requires --index-sha256")
        result = inspect_index(args.inspect_index, args.index_sha256)
    else:
        inputs, index, default_destination = prepare(args.delivery, args.version, args.workspace, args.runtime_report)
        destination = (args.output or default_destination).resolve()
        require(not destination.exists(), "Preservation destination already exists: " + str(destination))
        if args.dry_run:
            result = {"status": "inputs_verified_no_copies_created", "appVersion": index["appVersion"],
                      "files": len(inputs.files), "bytes": sum(path.stat().st_size for path in inputs.files),
                      "destination": str(destination)}
        else:
            index_path = freeze(inputs, index, destination)
            result = {"status": "inputs_preserved", "index": str(index_path), "sha256": digest(index_path),
                      "appVersion": index["appVersion"], "files": len(index["files"])}
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
