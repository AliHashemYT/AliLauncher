"""Check device isolation, stale-video rejection, and helper failure handling."""
from datetime import datetime, timedelta, timezone
import contextlib
import io
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, root / 'scripts' / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

capture = module('capture_test', 'ps4-capture.py')
remote = module('remote_test', 'ps4-remote.py')


class Tests(unittest.TestCase):
    def test_browser_feed_is_pinned_live_and_advancing(self):
        now = datetime.now(timezone.utc)
        request = {'browser':{'family':'edge','id':'test-browser','tabId':'test-tab','url':'https://webcammictest.com/'},
                   'video':{'width':1920,'height':1080,'readyState':4,'paused':False,'currentTime':10.0},
                   'screenshotId':'browser-review-test','observedAt':now.isoformat(),'reviewed':True}
        check = lambda r, previous=None: remote.browser_observation(r,'test-browser','test-tab',
            'https://webcammictest.com/',previous,now)
        self.assertEqual(check(request, 9)['videoTime'], 10)
        invalid = [dict(request, browser={**request['browser'],'tabId':'other'}),
                   dict(request, browser={**request['browser'],'family':'chrome'}),
                   dict(request, reviewed=False),
                   dict(request, observedAt=(now-timedelta(seconds=91)).isoformat())]
        for patch_video in ({'paused':True},{'readyState':2},{'width':0},
                            {'currentTime':float('nan')},{'currentTime':float('inf')}):
            invalid.append(dict(request,video={**request['video'],**patch_video}))
        for candidate in invalid:
            with self.assertRaises(ValueError): check(candidate)
        with self.assertRaisesRegex(ValueError,'video_not_advancing'): check(request,10)

    def test_computer_observation_requires_real_review_metadata(self):
        now = datetime.now(timezone.utc)
        request = {'window': {'id': 330336, 'app': r'process:C:\Program Files\obs-studio\bin\64bit\obs64.exe'},
                   'screenshotId': 'test-observation', 'observedAt': now.isoformat(), 'reviewed': True}
        view = remote.computer_observation(request, now)
        remote.computer_approval_valid(view, 'test-observation', now)
        split_request = dict(request, window={'id':198436, 'app':r'process:C:\Program Files\SplitCam\10\splitcam.exe'})
        split_view = remote.computer_observation(split_request, now)
        self.assertEqual(split_view['viewApp'], 'splitcam.exe')
        remote.computer_approval_valid(split_view, 'test-observation', now)
        invalid = [dict(request, reviewed=False), dict(request, screenshotId=''),
                   dict(request, window={'id': 330336, 'app': 'process:C:\\Other.exe'}),
                   dict(request, window={'id':198436,'app':r'process:C:\Other\splitcam.exe.bak'}),
                   dict(request, observedAt=(now - timedelta(seconds=91)).isoformat()),
                   dict(request, observedAt=(now + timedelta(seconds=1)).isoformat()),
                   dict(request, observedAt='not-a-time'),
                   dict(request, observedAt=now.replace(tzinfo=None).isoformat())]
        for candidate in invalid:
            with self.assertRaises(ValueError):
                remote.computer_observation(candidate, now)
        with self.assertRaises(ValueError):
            remote.computer_approval_valid(view, 'different-view', now)
        with self.assertRaises(ValueError):
            remote.computer_approval_valid(None, 'test-observation', now)

    def test_computer_session_routes_input_without_capture_and_rejects_replay(self):
        now = datetime.now(timezone.utc).isoformat()
        observe = {'command':'observe', 'window':{'id':330336,'app':r'process:C:\Program Files\obs-studio\bin\64bit\obs64.exe'},
                   'screenshotId':'test-once','observedAt':now,'reviewed':True}
        requests = [observe, {'command':'press','button':'down','durationMs':120,'approvedObservationId':'test-once'}, observe]
        class FakeSession:
            def __init__(self): self.commands=[]; self.closed=False
            def command(self, request):
                self.commands.append(request)
                return {'status':'pressed_and_released'}
            def close(self): self.closed=True
        session = FakeSession()
        with patch.object(remote, 'Session', return_value=session), \
             patch.object(remote.capture, 'snapshot', side_effect=AssertionError('capture called')), \
             patch('sys.argv', ['ps4-remote.py','session']), \
             patch('sys.stdin', io.StringIO('\n'.join(json.dumps(r) for r in requests))), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, 'already_used'):
                remote.main()
        self.assertEqual(session.commands, [{'command':'press','button':'down','durationMs':120}])
        self.assertTrue(session.closed)

    def test_user_can_disable_saved_capture(self):
        with tempfile.TemporaryDirectory() as directory:
            preference = Path(directory) / 'observation.json'
            self.assertTrue(remote.saved_capture_allowed(preference))
            preference.write_text('{"mode":"computer-window","allowSavedCaptures":false}')
            self.assertFalse(remote.saved_capture_allowed(preference))
            preference.write_text('{"mode":"computer-window"}')
            self.assertFalse(remote.saved_capture_allowed(preference))

    def test_unreviewed_input_or_disabled_capture_closes_without_button(self):
        class FakeSession:
            def __init__(self): self.commands=[]; self.closed=False
            def command(self, request):
                self.commands.append(request)
                raise AssertionError('unreviewed native input')
            def close(self): self.closed=True
        for source, request in [
            ('computer', {'command':'press','button':'cross','durationMs':120}),
            ('obs', {'command':'capture'}),
        ]:
            session = FakeSession()
            with patch.object(remote, 'Session', return_value=session), \
                 patch.object(remote, 'saved_capture_allowed', return_value=False), \
                 patch.object(remote.capture, 'snapshot', side_effect=AssertionError('capture called')), \
                 patch('sys.argv', ['ps4-remote.py','session','--source',source]), \
                 patch('sys.stdin', io.StringIO(json.dumps(request))), \
                 contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(ValueError):
                    remote.main()
            self.assertEqual(session.commands, [])
            self.assertTrue(session.closed)

    def test_real_blank_and_visible_frame_filter(self):
        for color, expected in [('black', True), ('white', False)]:
            result = capture.run(capture.executable(), [
                '-nostdin', '-f', 'lavfi', '-i', f'color=c={color}:s=64x64:r=30',
                '-vf', capture.FRAME_FILTER, '-frames:v', '1', '-f', 'null', '-'])
            self.assertEqual(result.returncode, 0)
            self.assertEqual(capture.blank_frame(result.stderr), expected)

    def test_existing_account_conversion_and_rejection(self):
        expected = bytes.fromhex('0807060504030201')
        self.assertEqual(remote.parse_account('0102030405060708'), expected)
        self.assertEqual(remote.parse_account('CAcGBQQDAgE='), expected)
        for value in ('0000000000000000', 'ffffffffffffffff', 'AAAAAAAAAAA=',
                      'DO_NOT_LOG_THIS', 'AQID', 'AQIDBAUGBwg=extra'):
            with self.assertRaises(ValueError) as error:
                remote.parse_account(value)
            self.assertNotIn(value, str(error.exception))

    def test_device_identity_and_ambiguity(self):
        card = {'kind': 'video', 'name': 'USB2 Video', 'identity': 'usb#vid_345f&pid_2131#card'}
        webcam = {'kind': 'video', 'name': 'USB2 Video', 'identity': 'usb#vid_046d&pid_0893#webcam'}
        self.assertEqual(capture.select_device([webcam, card]), card)
        for entries in ([], [webcam], [card, card]):
            with self.assertRaises(RuntimeError):
                capture.select_device(entries)

    def test_enumerated_fixed_modes(self):
        parsed = capture.modes('pixel_format=yuyv422 min s=640x480 fps=30 max s=640x480 fps=30\n'
            'vcodec=mjpeg min s=1280x720 fps=15 max s=1280x720 fps=60\n'
            'pixel_format=nv12 min s=320x240 fps=1 max s=1920x1080 fps=60')
        self.assertEqual(len(parsed), 2)
        self.assertEqual(capture.select_mode(parsed)['format'], 'mjpeg')
        with self.assertRaises(RuntimeError):
            capture.select_mode([])

    def test_obs_requires_explicit_selection(self):
        obs = {'kind': 'video', 'name': 'OBS Virtual Camera',
               'identity': '@device_sw\\{A3FCE0F5-3493-419F-958A-ABA1250EC20B}'}
        with self.assertRaises(RuntimeError):
            capture.select_device([obs])
        self.assertEqual(capture.select_device([obs], 'obs'), obs)

    def test_stale_future_or_wrong_frame_denied(self):
        now = datetime.now(timezone.utc)
        frame = {'sha256': 'a' * 64, 'capturedAt': now.isoformat()}
        remote.approval_valid(frame, frame['sha256'], now)
        for approved, timestamp in [('b' * 64, now), (frame['sha256'], now - timedelta(seconds=91)),
                                    (frame['sha256'], now + timedelta(seconds=1))]:
            with self.assertRaises(ValueError):
                remote.approval_valid({**frame, 'capturedAt': timestamp.isoformat()}, approved, now)
        with self.assertRaises(ValueError):
            remote.approval_valid(None, frame['sha256'], now)

    def test_helper_missing_pairing_is_explicit(self):
        result = subprocess.run([str(remote.EXE), 'session', str(root / 'build/nonexistent-test-pairing.dpapi')],
                                capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)['status'], 'failed')

    def test_malformed_pairing_does_not_echo_secret(self):
        result = subprocess.run([str(remote.EXE), 'pair', str(root / 'build/unused-test-pairing.dpapi')],
            input='{"secret":"DO_NOT_LOG_THIS",\n', capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('DO_NOT_LOG_THIS', result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
