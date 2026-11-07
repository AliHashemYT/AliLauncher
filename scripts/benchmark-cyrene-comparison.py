#!/usr/bin/env python3
"""Compare explicitly paired console samples; never turn unmatched runs into a speedup.

AliLauncher — created and maintained by AliHashemYT.
Original measurement tooling. No Cyrene implementation is incorporated.
Input is a small sanitized measurement document, not account/console log text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


class EvidenceError(ValueError):
    pass


MATCH_KEYS = (
    "deviceId", "firmware", "minecraft", "loader", "clientSha1", "worldSnapshotSha256",
    "seed", "routeId", "difficulty", "renderDistance", "simulationDistance",
    "width", "height", "graphics", "vsync", "fpsLimit", "viewId", "workload",
)
HEX = set("0123456789abcdef")


def digest(value, length, label):
    if not isinstance(value, str) or len(value) != length or not set(value) <= HEX:
        raise EvidenceError(f"{label} requires a lowercase {length}-digit digest")


def number(value, label, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise EvidenceError(f"{label} must be finite")
    if value < 0 or (positive and value == 0):
        raise EvidenceError(f"{label} must be {'positive' if positive else 'nonnegative'}")
    return value


def integer(value, label):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise EvidenceError(f"{label} must be a nonnegative integer")
    return value


def validate(document):
    if document.get("schema") != 1:
        raise EvidenceError("Unsupported measurement schema")
    if document.get("evidenceKind") not in {"physical_ps4", "pc_fixture"}:
        raise EvidenceError("Declare physical_ps4 or pc_fixture evidenceKind")
    if document.get("launcher") not in {"AliLauncher", "CyreneLauncher"}:
        raise EvidenceError("Unsupported launcher label")
    context = document.get("context", {})
    for key in MATCH_KEYS:
        if key not in context:
            raise EvidenceError("Missing pairing field: " + key)
    if context["minecraft"] != "1.20.1" or context["loader"] != "vanilla":
        raise EvidenceError("This comparison requires Minecraft 1.20.1 Vanilla on both sides")
    for key in ("deviceId", "firmware", "seed", "routeId", "difficulty", "viewId", "graphics"):
        if not isinstance(context[key], str) or not context[key] or len(context[key]) > 128:
            raise EvidenceError("Invalid context field: " + key)
    if context["workload"] not in {"saved_cold", "saved_repeat", "fresh_generation", "exploration"}:
        raise EvidenceError("Declare a specific saved/fresh/exploration workload")
    for key in ("width", "height", "renderDistance", "simulationDistance", "fpsLimit"):
        integer(context[key], key)
    if context["width"] == 0 or context["height"] == 0 or context["renderDistance"] == 0:
        raise EvidenceError("Resolution and render distance must be positive")
    if not isinstance(context["vsync"], bool):
        raise EvidenceError("vsync must be boolean")
    digest(context["clientSha1"], 40, "clientSha1")
    digest(context["worldSnapshotSha256"], 64, "worldSnapshotSha256")
    sources = document.get("sourceSha256", [])
    if not isinstance(sources, list) or not sources or len(sources) > 16:
        raise EvidenceError("Provide 1–16 source evidence digests, without personal paths")
    for value in sources:
        digest(value, 64, "sourceSha256")
    window = document.get("window", {})
    number(window.get("elapsedMs"), "window.elapsedMs", positive=True)
    frames = window.get("frameIntervalsUs")
    if not isinstance(frames, list) or len(frames) > 200000:
        raise EvidenceError("frameIntervalsUs must be a bounded list")
    for value in frames:
        number(value, "frame interval", positive=True)
    latencies = window.get("requestToActivationUs", [])
    if not isinstance(latencies, list) or len(latencies) > 200000:
        raise EvidenceError("requestToActivationUs must be a bounded list")
    for value in latencies:
        number(value, "request-to-activation latency")
    for key in ("generatedUniqueChunks", "loadedUniqueChunks", "meshedSections", "uploadedSections"):
        value = window.get(key)
        if value is not None:
            integer(value, key)
    for key in ("gcPauseMs", "worldEntryMs", "hookOverheadMs"):
        value = window.get(key)
        if value is not None:
            number(value, key)
    # Rendering frame intervals cannot claim a longer sample than the entire measured window.
    if sum(frames) / 1000 > window["elapsedMs"] * 1.02:
        raise EvidenceError("Frame intervals exceed declared measurement window")
    return document


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * fraction) - 1)]


def summarize(document):
    window = document["window"]
    frames = sorted(window["frameIntervalsUs"])
    count = len(frames)
    worst_count = max(1, math.ceil(count / 100))
    result = {
        "launcher": document["launcher"],
        "frameSamples": count,
        "averageFps": 1e6 * count / sum(frames) if count else None,
        "onePercentLowFps": 1e6 * worst_count / sum(frames[-worst_count:]) if count >= 100 else None,
        "frameP95Ms": percentile(frames, .95) / 1000 if count else None,
        "worstFrameMs": max(frames) / 1000 if count else None,
        "chunkLatencySamples": len(window.get("requestToActivationUs", [])),
        "requestToActivationP50Ms": None,
        "requestToActivationP95Ms": None,
        "requestToActivationP99Ms": None,
    }
    for fraction, label in ((.5, "P50"), (.95, "P95"), (.99, "P99")):
        value = percentile(window.get("requestToActivationUs", []), fraction)
        result["requestToActivation" + label + "Ms"] = value / 1000 if value is not None else None
    for key in ("generatedUniqueChunks", "loadedUniqueChunks", "meshedSections", "uploadedSections"):
        value = window.get(key)
        result[key + "PerSecond"] = value * 1000 / window["elapsedMs"] if value is not None else None
    for key in ("gcPauseMs", "worldEntryMs", "hookOverheadMs"):
        result[key] = window.get(key)
    return result


def compare(first, second):
    first, second = validate(first), validate(second)
    if {first["launcher"], second["launcher"]} != {"AliLauncher", "CyreneLauncher"}:
        raise EvidenceError("Pair one AliLauncher run with one CyreneLauncher run")
    differences = [key for key in MATCH_KEYS if first["context"][key] != second["context"][key]]
    if differences:
        raise EvidenceError("Unmatched workload; no speedup permitted: " + ", ".join(differences))
    if first["evidenceKind"] != second["evidenceKind"]:
        raise EvidenceError("PC and physical-console samples cannot be compared")
    rows = sorted((summarize(first), summarize(second)), key=lambda row: row["launcher"])
    return {
        "schema": 1,
        "status": "paired_physical_evidence_declared" if first["evidenceKind"] == "physical_ps4" else "pc_fixture_only",
        "physicalEvidenceIndependentlyVerifiedByThisTool": False,
        "sourceSha256": {d["launcher"]: d["sourceSha256"] for d in (first, second)},
        "matchedContext": first["context"],
        "measurements": rows,
        "limitations": [
            "Input evidence declarations and digests require independent console-log review.",
            "Chunk activation followed by a frame is not proof of on-screen terrain visibility.",
            "No GPU-busy percentage is inferred from frame intervals.",
            "Overlapping stage CPU totals and async latency are not critical-path elapsed time.",
            "A single paired run cannot establish a stable performance improvement; repeat both runs.",
        ],
    }


def load(path):
    data = Path(path).read_bytes()
    if len(data) > 8 * 1024 * 1024:
        raise EvidenceError("Measurement document exceeds 8 MiB")
    document = json.loads(data.decode("utf-8"), parse_constant=lambda value: (_ for _ in ()).throw(EvidenceError("Nonfinite JSON value")))
    return document, hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alilauncher")
    parser.add_argument("cyrene")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        ali, a_sha = load(args.alilauncher)
        cyrene, c_sha = load(args.cyrene)
        result = compare(ali, cyrene)
        result["measurementDocumentSha256"] = [a_sha, c_sha]
        output = Path(args.output)
        if output.exists():
            raise EvidenceError("Refusing to overwrite an existing comparison")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
        print(result["status"] + "; comparison written")
    except (EvidenceError, OSError, json.JSONDecodeError) as error:
        parser.exit(2, "Comparison refused: " + str(error) + "\n")


if __name__ == "__main__":
    main()
