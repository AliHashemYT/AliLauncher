import copy
import importlib.util
import json
import pathlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('phase_evidence_analyze', pathlib.Path(__file__).with_name('analyze.py'))
analyze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze)


def metric(elapsed, title, fps=7, frame=137129000):
    return {'elapsedMs': elapsed, 'heapUsedBytes': 10, 'heapCommittedBytes': 20,
            'heapMaxBytes': 30, 'minecraftFps': fps, 'minecraftFrameTimeNs': frame,
            'worldAndPlayerPresent': False, 'titleObserved': title}


def line(m):
    return '[00:00:01] [observer/INFO]: REAL_MINECRAFT_METRIC ' + json.dumps(m)


def native(times_frames):
    return [dict(elapsedMs=t, frames=f, intervalMs=t-times_frames[i-1][0] if i else 0,
                 intervalFrames=f-times_frames[i-1][1] if i else 0,
                 worldAndPlayerObserved=False) for i, (t, f) in enumerate(times_frames)]


def game():
    return '\n'.join([line(metric(0, False)),
                      '[00:00:01] [observer/INFO]: REAL_MINECRAFT actual_title_first_seen_no_loading_overlay',
                      '[00:00:01] [observer/INFO]: REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay',
                      line(metric(100, True, 7)), line(metric(200, True, 8)),
                      line(metric(300, True)), line(metric(400, True)),
                      '[00:00:02] [observer/INFO]: REAL_MINECRAFT actual_screen_eub', line(metric(700, True, 2))])


class PhaseReaderTests(unittest.TestCase):
    def test_sticky_title_and_repeated_fps_do_not_enter_menu(self):
        g = analyze.parse_game_log(game())
        n = native([(50, 3), (150, 4), (250, 5), (350, 6), (450, 6), (550, 6), (650, 7), (750, 8)])
        analyze.validate_native(n)
        m = analyze.menu_samples(g, n)
        self.assertEqual([x['elapsedMs'] for x in m['samples']], [100, 200])
        self.assertEqual(m['meanReportedFps'], 7.5)
        self.assertEqual(g['metrics'][-1]['lastObservedScreen'], 'eub')
        self.assertTrue(g['metrics'][-1]['titleObserved'])

    def test_title_bounds_are_observer_intervals(self):
        b = analyze.title_bounds(analyze.parse_game_log(game())['metrics'])
        self.assertEqual((b['lastFalseElapsedMs'], b['firstTrueElapsedMs']), (0, 100))

    def test_screen_change_limits_menu_without_stall(self):
        m = analyze.menu_samples(analyze.parse_game_log(game()), native([(50, 1), (750, 9)]))
        self.assertEqual([x['elapsedMs'] for x in m['samples']], [100, 200, 300, 400])

    def test_native_counter_regression_rejects(self):
        n = native([(0, 1), (10, 0)])
        with self.assertRaisesRegex(ValueError, 'regression'):
            analyze.validate_native(n)

    def test_wrong_interval_delta_rejects(self):
        n = native([(0, 1), (10, 2)])
        n[-1]['intervalFrames'] = 8
        with self.assertRaisesRegex(ValueError, 'delta mismatch'):
            analyze.validate_native(n)

    def test_java_time_regression_rejects(self):
        with self.assertRaisesRegex(ValueError, 'nonmonotonic'):
            analyze.parse_game_log(line(metric(10, False)) + '\n' + line(metric(5, True)))

    def test_nonfinite_fps_rejects(self):
        with self.assertRaisesRegex(ValueError, 'FPS'):
            analyze.parse_game_log(line(metric(0, False, float('nan'))))

    def test_invalid_heap_rejects(self):
        m = metric(0, False)
        m['heapUsedBytes'] = 40
        with self.assertRaisesRegex(ValueError, 'heap'):
            analyze.parse_game_log(line(m))

    def test_native_delta_uses_differences_not_cumulative_average(self):
        n = native([(100, 1000), (300, 1002)])
        for i, r in enumerate(n):
            r['profileCpuWallCalls'] = {k: dict(calls=500+i*2, microseconds=8000000+i*4000) for k in analyze.PROFILE_KEYS}
        result = analyze.profile_delta(n, 100, 300)
        self.assertEqual(result['elapsedMsPerCompletedFrame'], 100)
        self.assertEqual(result['categories']['drawApi']['msPerCompletedFrame'], 2)
        self.assertIn('Not GPU busy', result['scope'])

    def test_profile_counter_regression_rejects(self):
        n = native([(100, 1), (300, 2)])
        for i, r in enumerate(n):
            r['profileCpuWallCalls'] = {k: dict(calls=500-i, microseconds=100-i) for k in analyze.PROFILE_KEYS}
        with self.assertRaisesRegex(ValueError, 'profile counter regression'):
            analyze.profile_delta(n, 100, 300)

    def fixture(self, folder):
        base = pathlib.Path(folder)
        def write(name, content):
            p = base / name
            p.write_text(content, encoding='utf-8')
            return analyze.digest(p)
        def js(name, obj):
            return write(name, json.dumps(obj))
        ident = dict(buildId='test-build', appVersion='1.63', runId='42')
        files = [write('v163-42-trace.jsonl', json.dumps(ident) + '\n'),
                 js('v163-42-pregame.json', ident), write('v163-42-minecraft.log', game()),
                 write('v163-42-telemetry.jsonl', '\n'.join(json.dumps(x) for x in native([(50, 1), (750, 9)]))),
                 write('v163-42-fault.json', '')]
        pkg = write('original.pkg', 'test package')
        readback = write('readback.pkg', 'test package')
        receiver = write('receiver.py', '# frozen test receiver')
        delivery = js('delivery.json', dict(buildId='test-build', appVersion='1.63', package=pkg, packageReadback=readback))
        receipt = dict(buildId='test-build', packageSha256=pkg['sha256'], files=files, receiver=receiver, delivery=delivery)
        path = base/'receipt.json'
        path.write_text(json.dumps(receipt), encoding='utf-8')
        return path, receipt

    def test_receipt_hashes_and_run_binding_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = self.fixture(tmp)
            r, _, _, _ = analyze.load_run(path)
            self.assertEqual(r['runId'], '42')
            self.assertEqual(r['faultFileBytes'], 0)
            self.assertFalse(r['savedExitRecordPresent'])

    def test_tampered_raw_file_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, receipt = self.fixture(tmp)
            pathlib.Path(receipt['files'][2]['path']).write_text('changed', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                analyze.load_run(path)

    def test_tampered_package_readback_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = self.fixture(tmp)
            (path.parent/'readback.pkg').write_text('changed', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                analyze.load_run(path)

    def test_mixed_run_header_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, receipt = self.fixture(tmp)
            trace = pathlib.Path(receipt['files'][0]['path'])
            trace.write_text(json.dumps(dict(buildId='test-build', appVersion='1.63', runId='99')) + '\n', encoding='utf-8')
            receipt['files'][0] = analyze.digest(trace)
            path.write_text(json.dumps(receipt), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'mixed run'):
                analyze.load_run(path)


if __name__ == '__main__':
    unittest.main()
