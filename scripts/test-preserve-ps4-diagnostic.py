#!/usr/bin/env python3
"""Integrity, immutability, recursive closure, and historical-copy regressions."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("preserve", Path(__file__).with_name("preserve-ps4-diagnostic.py"))
P = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


class PreservationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def file(self, name, value=b"bound bytes"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)
        return path

    def document(self, name, value):
        return self.file(name, (json.dumps(value) + "\n").encode())

    def pair(self, path):
        return {"path": str(path), "sha256": P.digest(path)}

    def delivery(self):
        source = self.file("native/source.cpp")
        header = self.file("native/openjdk/orbis_file_stat.h", b"stat declaration")
        pinned = self.file(".deps/openjdk17-bsd/src/hotspot/share/memory/metaspace.cpp", b"pinned source")
        object_path = self.file("objects/metaspace.o", b"compiled object")
        generated = self.file("generated/metaspace.cpp", b"generated source")
        receipt_input = self.file("reference-input.h", b"reference header")
        child = self.document("reference-child.json", {"archive": str(receipt_input), "sha256": P.digest(receipt_input)})
        reference = self.document("reference.json", {"input": self.pair(child),
            "nested": [{"archive": str(receipt_input), "sha256": P.digest(receipt_input)}]})
        runtime = {"objects": [{"source": str(generated), "sourceSha256": P.digest(generated),
                                "object": str(object_path), "objectSha256": P.digest(object_path)}],
                   "vmStartupOverrides": [{"source": "src/hotspot/share/memory/metaspace.cpp",
                                           "generated": str(generated), "object": str(object_path),
                                           "originalSha256": P.digest(pinned)}]}
        report = self.document("artifacts/openjdk-zero-runtime-build.json", runtime)
        package = self.file("build/IV0000.pkg", b"package")
        build = self.document("build/build-evidence.json", {
            "schema": 1, "appVersion": "1.24", "target": "ps4", "probe": "diagnostic",
            "titleId": "PSJV00001", "firmwareTarget": "11.00", "packageValidation": "passed",
            "zeroBootstrap": True, "jniExecuted": False, "javaExecuted": False,
            "pkg": package.name, "sha256": P.digest(package), "zeroBuild": runtime,
            "zeroBuildReportSha256": P.digest(report), "zeroAddedReferences": [self.pair(reference)],
            "mainInputs": {"source": str(source), "sourceSha256": P.digest(source)},
            "libjavaIoBuild": {"adapter": {"nativeStatHeaderSha256": P.digest(header)}}})
        upload = self.document("upload.json", {"schema": 1, "appVersion": "1.24",
            "status": "uploaded_and_readback_verified", "local": str(package),
            "sha256": P.digest(package), "bytes": package.stat().st_size,
            "remote": "/data/pkg/PS4-Java-Diagnostics-1.24.pkg"})
        emulator = self.document("emulator.json", {"schema": 1, "evidence": "emulator-only",
            "consoleValidated": False, "status": "passed", "naturalExit": True,
            "exitCode": 0, "zeroBootstrap": True})
        delivery = self.document("delivery.json", {"schema": 1, "appVersion": "1.24",
            "package": str(package), "packageSha256": P.digest(package), "packageBytes": package.stat().st_size,
            "remote": "/data/pkg/PS4-Java-Diagnostics-1.24.pkg", "buildEvidence": self.pair(build),
            "uploadReceipt": self.pair(upload), "emulatorReport": self.pair(emulator),
            "transferVerified": True, "consoleStartupVerified": False, "javaExecutedOnPs4": False,
            "nativePlay": False})
        return delivery, source, pinned, receipt_input

    def test_recursive_closure_and_historical_inspection(self):
        delivery, source, pinned, receipt_input = self.delivery()
        inputs, index, destination = P.prepare(delivery, "1.24", self.root)
        self.assertTrue({source, pinned, receipt_input}.issubset(inputs.files))
        self.assertIn(self.root / "native/openjdk/orbis_file_stat.h", inputs.files)
        index_path = P.freeze(inputs, index, destination)
        index_sha = P.digest(index_path)
        for original in inputs.files:
            original.unlink()
        verified = P.inspect_index(index_path, index_sha)
        self.assertEqual(verified["files"], len(inputs.files))
        self.assertEqual(verified["status"], "historical_copies_verified")

    def test_changed_input_never_creates_destination(self):
        delivery, source, _, _ = self.delivery()
        inputs, index, destination = P.prepare(delivery, "1.24", self.root)
        source.write_bytes(b"changed after preflight")
        with self.assertRaisesRegex(ValueError, "Input changed before copying"):
            P.freeze(inputs, index, destination)
        self.assertFalse(destination.exists())

    def test_existing_destination_is_not_adopted_or_overwritten(self):
        delivery, _, _, _ = self.delivery()
        inputs, index, destination = P.prepare(delivery, "1.24", self.root)
        destination.mkdir()
        marker = destination / "index.json"
        marker.write_bytes(b"historical index")
        with self.assertRaisesRegex(ValueError, "already exists"):
            P.freeze(inputs, index, destination)
        self.assertEqual(marker.read_bytes(), b"historical index")

    def test_conflicting_or_invalid_input_binding_rejected(self):
        source = self.file("source.cpp")
        inputs = P.Inputs(self.root)
        inputs.bind(source, P.digest(source))
        with self.assertRaisesRegex(ValueError, "Conflicting hashes"):
            inputs.bind(source, "0" * 64)
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            inputs.tree({"path": str(source), "archive": str(source), "sha256": P.digest(source)})

    def test_verified_delivery_and_scope_required(self):
        delivery, _, _, _ = self.delivery()
        value = json.loads(delivery.read_text())
        value["transferVerified"] = False
        delivery.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "Delivery is not verified"):
            P.prepare(delivery, "1.24", self.root)

    def test_preserved_tampering_rejected(self):
        delivery, _, _, _ = self.delivery()
        inputs, index, destination = P.prepare(delivery, "1.24", self.root)
        index_path = P.freeze(inputs, index, destination)
        index_sha = P.digest(index_path)
        Path(index["files"][0]["preservedPath"]).write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "Preserved file hash/bytes mismatch"):
            P.inspect_index(index_path, index_sha)


if __name__ == "__main__":
    unittest.main()
