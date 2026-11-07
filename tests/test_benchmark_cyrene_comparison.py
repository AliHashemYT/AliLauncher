"""AliLauncher — created and maintained by AliHashemYT.

Tests enforce honest benchmark pairing and units; synthetic data is never PS4 evidence.
"""
import copy
import importlib.util
import math
from pathlib import Path
import unittest


PATH = Path(__file__).resolve().parents[1] / "scripts/benchmark-cyrene-comparison.py"
SPEC = importlib.util.spec_from_file_location("cyrene_comparison", PATH)
BENCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BENCH)


def fixture(launcher):
    return {
        "schema": 1, "evidenceKind": "pc_fixture", "launcher": launcher,
        "sourceSha256": ["a" * 64],
        "context": {
            "deviceId": "same-private-ps4", "firmware": "11.00", "minecraft": "1.20.1",
            "loader": "vanilla", "clientSha1": "b" * 40, "worldSnapshotSha256": "c" * 64,
            "seed": "1234", "routeId": "straight-route-A", "difficulty": "normal",
            "renderDistance": 16, "simulationDistance": 10, "width": 1920, "height": 1080,
            "graphics": "fancy", "vsync": False, "fpsLimit": 120, "viewId": "view-A",
            "workload": "exploration",
        },
        "window": {
            "elapsedMs": 3000, "frameIntervalsUs": [10000] * 99 + [100000],
            "requestToActivationUs": [1000, 2000, 5000, 20000],
            "generatedUniqueChunks": 9, "loadedUniqueChunks": 3,
            "meshedSections": 30, "uploadedSections": 24,
            "gcPauseMs": 20, "worldEntryMs": None, "hookOverheadMs": 2,
        },
    }


class PairingTests(unittest.TestCase):
    def setUp(self):
        self.ali, self.cyrene = fixture("AliLauncher"), fixture("CyreneLauncher")

    def test_fixture_is_not_physical(self):
        result = BENCH.compare(self.ali, self.cyrene)
        self.assertEqual(result["status"], "pc_fixture_only")
        self.assertFalse(result["physicalEvidenceIndependentlyVerifiedByThisTool"])

    def test_metrics_have_correct_units_and_slow_one_percent(self):
        value = BENCH.summarize(self.ali)
        self.assertAlmostEqual(value["averageFps"], 100000000 / 1090000)
        self.assertEqual(value["onePercentLowFps"], 10)
        self.assertEqual(value["generatedUniqueChunksPerSecond"], 3)
        self.assertEqual(value["requestToActivationP95Ms"], 20)

    def test_every_matched_field_is_required(self):
        for key in BENCH.MATCH_KEYS:
            other = copy.deepcopy(self.cyrene)
            del other["context"][key]
            with self.subTest(key=key), self.assertRaises(BENCH.EvidenceError):
                BENCH.compare(self.ali, other)

    def test_changed_seed_route_resolution_or_graphics_refused(self):
        for key, value in (("seed", "4321"), ("routeId", "other"), ("width", 1280),
                           ("renderDistance", 10), ("viewId", "other"), ("worldSnapshotSha256", "d" * 64)):
            other = copy.deepcopy(self.cyrene)
            other["context"][key] = value
            with self.subTest(key=key), self.assertRaises(BENCH.EvidenceError):
                BENCH.compare(self.ali, other)

    def test_latest_version_cannot_be_passed_off_as_same_game(self):
        self.cyrene["context"]["minecraft"] = "26.3"
        with self.assertRaises(BENCH.EvidenceError):
            BENCH.compare(self.ali, self.cyrene)

    def test_loader_mismatch_refused(self):
        self.cyrene["context"]["loader"] = "fabric"
        with self.assertRaises(BENCH.EvidenceError):
            BENCH.compare(self.ali, self.cyrene)

    def test_pc_and_physical_refused(self):
        self.cyrene["evidenceKind"] = "physical_ps4"
        with self.assertRaises(BENCH.EvidenceError):
            BENCH.compare(self.ali, self.cyrene)

    def test_no_nonfinite_metrics(self):
        for value in (math.nan, math.inf, -1, True):
            self.ali["window"]["frameIntervalsUs"] = [value]
            with self.subTest(value=value), self.assertRaises(BENCH.EvidenceError):
                BENCH.compare(self.ali, self.cyrene)

    def test_window_cannot_contain_more_frame_time_than_elapsed(self):
        self.ali["window"]["elapsedMs"] = 10
        with self.assertRaises(BENCH.EvidenceError):
            BENCH.compare(self.ali, self.cyrene)

    def test_missing_samples_are_unknown_not_zero(self):
        self.ali["window"]["frameIntervalsUs"] = []
        self.ali["window"]["requestToActivationUs"] = []
        self.ali["window"]["generatedUniqueChunks"] = None
        value = BENCH.summarize(self.ali)
        self.assertIsNone(value["averageFps"])
        self.assertIsNone(value["onePercentLowFps"])
        self.assertIsNone(value["requestToActivationP95Ms"])
        self.assertIsNone(value["generatedUniqueChunksPerSecond"])

    def test_source_digest_required(self):
        self.ali["sourceSha256"] = []
        with self.assertRaises(BENCH.EvidenceError):
            BENCH.compare(self.ali, self.cyrene)

    def test_unique_counters_cannot_be_fractional(self):
        self.ali["window"]["generatedUniqueChunks"] = 1.5
        with self.assertRaises(BENCH.EvidenceError):
            BENCH.compare(self.ali, self.cyrene)


if __name__ == "__main__":
    unittest.main()
