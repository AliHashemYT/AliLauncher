#!/usr/bin/env python3
"""Compile probe against verified source-built java.base classes, without executing it."""
import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def record(p):
    return {"path": str(p), "sha256": sha(p), "bytes": p.stat().st_size}


def validate_gc_proof_source(source_text):
    if re.search(r"\.\s*(?:clear|enqueue)\s*\(", source_text):
        raise RuntimeError("GC proof must not clear or enqueue a reference manually")


def main():
    image_report = ROOT / "artifacts/openjdk-runtime-image.json"
    data = json.loads(image_report.read_text(encoding="utf-8"))
    if data["status"] != "built_candidate" or not data.get("imageClassVerification", {}).get("status") == "passed":
        raise RuntimeError("Require a verified source-built bytecode image candidate")
    modules = Path(data["runtimeImage"]["path"])
    if sha(modules) != data["runtimeImage"]["sha256"]:
        raise RuntimeError("Candidate runtime image hash mismatch")
    out = ROOT / "build/openjdk-runtime-image" / dt.datetime.now(dt.UTC).strftime("probe-%Y%m%dT%H%M%S%fZ")
    out.mkdir()
    source = ROOT / "native/openjdk/image-bootstrap.java"
    source_text = source.read_text(encoding="utf-8")
    validate_gc_proof_source(source_text)
    jdk = ROOT / ".deps/jdk-17.0.16+8"
    env = os.environ.copy()
    for key in ("_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "CLASSPATH"):
        env.pop(key, None)
    classes = out / "classes"
    command = [str(jdk / "bin/javac.exe"), "--system", "none", "--module-path", str(Path(data["directory"]) / "classes"),
               "--add-modules", "java.base", "-source", "17", "-target", "17",
               "-encoding", "UTF-8", "-XDstringConcat=inline", "-d", str(classes), str(source)]
    compile_result = subprocess.run(command, env=env, capture_output=True, text=True)
    (out / "compile.log").write_text(compile_result.stdout + compile_result.stderr, encoding="utf-8")
    if compile_result.returncode:
        raise RuntimeError("Probe javac failed: " + compile_result.stderr)
    classfile = classes / "Ps4JavaBootstrapProbe.class"
    raw = classfile.read_bytes()
    if raw[:8] != bytes.fromhex("cafebabe0000003d"):
        raise RuntimeError("Unexpected Java 17 class header")
    archive = out / "ps4-java-bootstrap-probe.jar"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as jar:
        for p in sorted(classes.rglob("*.class")):
            info = zipfile.ZipInfo(p.relative_to(classes).as_posix(), (2026, 7, 21, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            jar.writestr(info, p.read_bytes())
    signatures = subprocess.run([str(jdk / "bin/javap.exe"), "-classpath", str(classes), "-p", "-s", "Ps4JavaBootstrapProbe"],
                               env=env, capture_output=True, text=True, check=True)
    (out / "signatures.log").write_text(signatures.stdout + signatures.stderr, encoding="utf-8")
    expected = {"runArithmetic": "()I", "runThreadAndGc": "()I", "runFileRoundTrip": "(Ljava/lang/String;)I",
                "runNativeRoundTrip": "()J", "nativeRoundTrip": "(IJ[B)J", "runGcProof": "()I",
                "runSynchronizationStress": "()J", "nativeStressRoundTrip": "(IIJ[B)J", "runZipRoundTrip": "()I"}
    for method, descriptor in expected.items():
        declaration = next((line for line in signatures.stdout.splitlines() if method + "(" in line), None)
        if declaration is None or "descriptor: " + descriptor not in signatures.stdout.split(declaration, 1)[1].split("\n", 3)[1]:
            raise RuntimeError("Method descriptor mismatch: " + method)
    accumulator = 17
    for value in range(4096):
        accumulator = (accumulator * 31 + value) & 0x7fffffff
    value = 0x123456789abcdef
    stress_result = sum(((0x102030400 + iteration) ^ ((worker + 1) << 20) ^ iteration) +
                        worker + iteration + 255 for worker in range(4) for iteration in range(64))
    report = {"schema": 1, "status": "compiled", "sourceCommit": data["sourceCommit"], "builder": record(Path(__file__)),
              "source": record(source), "runtimeImage": data["runtimeImage"], "runtimeImageBuildReport": record(image_report),
              "javac": record(jdk / "bin/javac.exe"), "compileCommand": command, "archive": record(archive),
              "systemModulePolicy": "--system none; java.base supplied only by source-built exploded classes whose image bytes were verified",
              "classFiles": [record(p) for p in sorted(classes.rglob("*.class"))], "methods": expected,
              "expectedArithmeticReturn": accumulator, "expectedThreadAndGcReturn": 524288,
              "gcMeaning": "524288 allocated bytes verified; System.gc is a request, not proof of collection",
              "expectedGcProofReturn": 7, "expectedSynchronizationStressReturn": stress_result,
              "expectedStressCallbackCalls": 256, "expectedStressCallbackThreadMask": 15,
              "expectedZipRoundTripReturn": 127,
              "zipProofPolicy": {"payloadBytes": 4096, "maximumStepsPerStream": 16, "repetitionsPerStream": 2,
                  "checks": ["CRC32 array and byte/reset", "Adler32 array and byte/reset", "zlib wrapper roundtrip", "raw DEFLATE roundtrip", "preset dictionary roundtrip", "native reset and end", "malformed bytes rejected"],
                  "jarClasspathLoaded": False, "javaNioMetadataVerified": False},
              "gcProofPolicy": {"targetAllocatedOnlyInHelper": True, "manualReferenceClearOrEnqueue": False,
                  "requiredObservations": ["same WeakReference dequeued", "referent get is null", "strong sentinel identity and contents unchanged"],
                  "maximumAttempts": 12, "pressureBytesPerAttempt": 1048576, "deadlineMillis": 6000},
              "synchronizationStressPolicy": {"workers": 4, "roundsPerWorker": 64, "daemonWorkers": True,
                  "monitorWaitNotify": True, "deadlineMillis": 8000, "cleanupDeadlineMillis": 1000},
              "expectedFileRoundTripReturn": 8, "expectedNativeRoundTripReturn": (value ^ 17) + 110,
              "jniRegistration": {"class": "Ps4JavaBootstrapProbe", "name": "nativeRoundTrip", "signature": "(IJ[B)J",
                                  "contract": "Return (jlong_value XOR jint_seed) + sum of unsigned payload bytes; preserve payload bytes. Register through JNI RegisterNatives before runNativeRoundTrip."},
              "stressJniRegistration": {"class": "Ps4JavaBootstrapProbe", "name": "nativeStressRoundTrip", "signature": "(IIJ[B)J",
                  "contract": "Return value XOR ((worker+1)<<20) XOR iteration plus unsigned payload bytes; verify worker0..3, iteration0..63 and payload[worker,iteration,85,170]; independent RegisterNatives before stress stage."},
              "candidateBytecodeExecuted": False, "orbisRuntimeCompatible": False, "ps4Executed": False}
    target = ROOT / "artifacts/openjdk-runtime-image-bootstrap-probe.json"
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (out / "build-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "archive": report["archive"], "report": str(target)}))


if __name__ == "__main__":
    main()
