"""Local pairing and reviewed, bounded PS4 inputs using pinned Chiaki-NG."""
import argparse
import base64
import binascii
from datetime import datetime, timezone
from ftplib import FTP
import getpass
import importlib.util
import json
import math
from pathlib import PureWindowsPath
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / 'launcher-data/remote-private'
PAIR = PRIVATE / 'pairing.dpapi'
EXE = ROOT / 'build/chiaki-session/ps4-remote.exe'
REVIEW_MAX_AGE_SECONDS = 90  # Capture/view tool round trips can exceed 30 seconds.
COMPUTER_VIEW_APPS = frozenset(('obs64.exe', 'splitcam.exe'))
spec = importlib.util.spec_from_file_location('capture', ROOT / 'scripts/ps4-capture.py')
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)


def account():
    data = bytearray()
    def receive(chunk):
        if len(data) + len(chunk) > 8:
            raise ValueError('account_size_invalid')
        data.extend(chunk)
    with FTP(timeout=10) as ftp:
        ftp.connect('192.168.1.15', 2121)
        ftp.login()
        ftp.retrbinary('RETR /data/ps4java/remote-account.bin', receive)
    if len(data) != 8 or data == bytes(8) or data == bytes([255]) * 8:
        raise ValueError('existing_account_unavailable; retain manual launching')
    return data


def parse_account(value):
    """Convert Apollo's uint64 hex display or Chiaki Base64 to wire bytes."""
    value = value.strip()
    if len(value) == 16 and all(c in '0123456789abcdefABCDEF' for c in value):
        data = int(value, 16).to_bytes(8, 'little')
    else:
        try:
            data = base64.b64decode(value, validate=True)
        except (ValueError, binascii.Error):
            raise ValueError('invalid_account_format') from None
    if len(data) != 8 or data in (bytes(8), bytes([255]) * 8):
        raise ValueError('existing_account_unavailable')
    return bytearray(data)


class Session:
    def __init__(self):
        self.process = subprocess.Popen([str(EXE), 'session', str(PAIR)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.responses = queue.Queue()
        def reader():
            for line in self.process.stdout:
                try:
                    self.responses.put(json.loads(line))
                except ValueError:
                    self.responses.put({'status': 'failed', 'error': 'malformed_helper_output'})
            self.responses.put({'status': 'failed', 'error': 'helper_disconnected'})
        threading.Thread(target=reader, daemon=True).start()
        ready = self.read(25)
        if ready.get('status') != 'connected':
            self.close()
            raise RuntimeError(ready.get('error', 'connection_failed'))

    def read(self, timeout=5):
        try:
            return self.responses.get(timeout=timeout)
        except queue.Empty:
            self.close()
            raise RuntimeError('helper_timeout')

    def command(self, request):
        if self.process.poll() is not None:
            raise RuntimeError('helper_disconnected')
        self.process.stdin.write(json.dumps(request) + '\n')
        self.process.stdin.flush()
        return self.read()

    def close(self):
        if self.process.poll() is None:
            try:
                self.process.stdin.write('{"command":"release"}\n{"command":"disconnect"}\n')
                self.process.stdin.flush()
                self.process.stdin.close()
                self.process.wait(timeout=8)
            except (OSError, subprocess.TimeoutExpired):
                self.process.kill()
                self.process.wait()


def approval_valid(frame, requested, now=None):
    if not frame or requested != frame['sha256']:
        raise ValueError('fresh_frame_review_required')
    age = ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(frame['capturedAt'])).total_seconds()
    if age < 0 or age > REVIEW_MAX_AGE_SECONDS:
        raise ValueError('stale_video; capture and review again')


def saved_capture_allowed(preference=None):
    path = Path(preference) if preference else PRIVATE / 'observation.json'
    if not path.exists():
        return True
    policy = json.loads(path.read_text(encoding='utf-8'))
    return policy.get('allowSavedCaptures') is True


def reviewed_observation(request, now=None):
    if request.get('reviewed') is not True:
        raise ValueError('reviewed_view_required')
    screenshot_id = request.get('screenshotId')
    if not isinstance(screenshot_id, str) or \
            not screenshot_id.strip() or len(screenshot_id) > 256:
        raise ValueError('successful_computer_view_required')
    observed_at = request.get('observedAt')
    try:
        observed = datetime.fromisoformat(observed_at)
        if observed.tzinfo is None:
            raise ValueError()
        age = ((now or datetime.now(timezone.utc)) - observed).total_seconds()
    except (ValueError, TypeError):
        raise ValueError('invalid_observation_time') from None
    if age < 0 or age > REVIEW_MAX_AGE_SECONDS:
        raise ValueError('stale_computer_view; observe the PS4 feed again')
    return {'observationId': screenshot_id, 'observedAt': observed_at}


def computer_observation(request, now=None):
    """Accept a reviewed, successful Computer tool result; never capture here."""
    window = request.get('window')
    if not isinstance(window, dict):
        raise ValueError('reviewed_computer_observation_required')
    app = window.get('app', '')
    if not isinstance(app, str) or not app.startswith('process:') or \
            PureWindowsPath(app[8:]).name.lower() not in COMPUTER_VIEW_APPS:
        raise ValueError('ps4_view_window_required')
    window_id = window.get('id')
    if type(window_id) is not int or window_id <= 0:
        raise ValueError('successful_computer_view_required')
    return {**reviewed_observation(request, now), 'windowId': window_id,
            'viewApp': PureWindowsPath(app[8:]).name.lower()}


def computer_approval_valid(observation, requested, now=None):
    if not observation or requested != observation['observationId']:
        raise ValueError('fresh_computer_review_required')
    approval_valid({'sha256': observation['observationId'],
                    'capturedAt': observation['observedAt']}, requested, now)


def browser_observation(request, browser_id, tab_id, url, previous_time=None, now=None):
    """Validate operator-reviewed video metadata from the pinned browser tab."""
    browser = request.get('browser')
    if not isinstance(browser, dict) or browser != {
            'family': 'edge', 'id': browser_id, 'tabId': tab_id, 'url': url}:
        raise ValueError('pinned_edge_feed_required')
    video = request.get('video')
    if not isinstance(video, dict) or video.get('paused') is not False or \
            video.get('readyState') != 4 or any(type(video.get(k)) is not int or
                video[k] <= 0 for k in ('width', 'height')):
        raise ValueError('live_video_required')
    current = video.get('currentTime')
    if type(current) not in (int, float) or not math.isfinite(current) or current < 0 or \
            (previous_time is not None and current <= previous_time):
        raise ValueError('video_not_advancing')
    # Reuse the same review/freshness gate; no image data is captured or saved here.
    checked = reviewed_observation(request, now)
    return {'observationId': checked['observationId'], 'observedAt': checked['observedAt'],
            'browserId': browser_id, 'tabId': tab_id, 'videoTime': current}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('pair', 'session', 'account-check'))
    parser.add_argument('--source', choices=('browser', 'computer', 'card', 'obs'), default='computer')
    parser.add_argument('--feed-browser', help='Browser ID returned by browser discovery')
    parser.add_argument('--feed-tab', help='Exact user-authorized Edge feed tab ID')
    parser.add_argument('--feed-url', help='Exact URL of the user-authorized feed tab')
    parser.add_argument('--manual-account', action='store_true',
                        help='Pair using an existing Apollo account ID entered at a hidden prompt')
    args = parser.parse_args()
    if args.manual_account and args.mode != 'pair':
        raise ValueError('manual_account_requires_pair_mode')
    if args.source == 'browser' and (args.mode != 'session' or not all(
            (args.feed_browser, args.feed_tab, args.feed_url))):
        raise ValueError('browser_session_requires_pinned_feed')
    PRIVATE.mkdir(parents=True, exist_ok=True)
    if args.mode == 'account-check':
        existing = account()
        existing[:] = bytes(8)
        print(json.dumps({'status': 'existing_account_available'}))
        return
    if args.mode == 'pair':
        if PAIR.exists():
            raise ValueError('already_paired; preserve existing credentials')
        existing = (parse_account(getpass.getpass('Existing Apollo Account-ID (hex or Base64): '))
                    if args.manual_account else account())
        pin = getpass.getpass('PS4 Add Device PIN: ')
        if len(pin) != 8 or not pin.isascii() or not pin.isdigit():
            raise ValueError('invalid_pin')
        result = subprocess.run([str(EXE), 'pair', str(PAIR)],
            input=json.dumps({'account': list(existing), 'pin': pin}) + '\n',
            capture_output=True, text=True, timeout=30)
        existing[:] = bytes(8)
        pin = None
        print(result.stdout.strip())
        if result.returncode:
            raise RuntimeError('pairing_failed; check user/account prerequisites without changing accounts')
        return
    session = Session()
    commands = ('observe with reviewed view result; press with approvedObservationId; release; disconnect'
                if args.source in ('computer', 'browser') else 'capture; press with approvedFrameSha256; release; disconnect')
    print(json.dumps({'status': 'connected', 'source': args.source, 'commands': commands}), flush=True)
    frame = None
    observed_ids = set()
    previous_video_time = None
    try:
        for line in sys.stdin:
            request = json.loads(line)
            command = request.get('command')
            if command == 'disconnect':
                break
            if command == 'capture':
                if args.source in ('computer', 'browser') or not saved_capture_allowed():
                    raise ValueError('saved_capture_disabled; Computer plugin observation required')
                frame = capture.snapshot(capture.executable(), source=args.source)
                print(json.dumps({key: frame[key] for key in ('path', 'sha256', 'capturedAt', 'evidence')}), flush=True)
            elif command == 'observe':
                if args.source not in ('computer', 'browser'):
                    raise ValueError('reviewed_view_source_required')
                if frame is not None:
                    raise ValueError('previous_review_pending')
                observation = (browser_observation(request, args.feed_browser, args.feed_tab,
                    args.feed_url, previous_video_time) if args.source == 'browser'
                    else computer_observation(request))
                if observation['observationId'] in observed_ids:
                    raise ValueError('computer_observation_already_used')
                observed_ids.add(observation['observationId'])
                if args.source == 'browser':
                    previous_video_time = observation['videoTime']
                frame = observation
                print(json.dumps({'status': 'observation_reviewed', **frame}), flush=True)
            elif command == 'press':
                if args.source in ('computer', 'browser'):
                    computer_approval_valid(frame, request.get('approvedObservationId'))
                else:
                    approval_valid(frame, request.get('approvedFrameSha256'))
                response = session.command({'command': 'press', 'button': request.get('button'),
                                            'durationMs': request.get('durationMs', 120)})
                frame = None  # One review permits one bounded input only.
                print(json.dumps(response), flush=True)
                if response.get('status') != 'pressed_and_released':
                    raise RuntimeError('input_or_release_failed')
            elif command == 'release':
                print(json.dumps(session.command({'command': 'release'})), flush=True)
            else:
                raise ValueError('unknown_command')
    finally:
        session.close()
    print(json.dumps({'status': 'disconnected'}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'status': 'failed', 'error': str(error)}))
        sys.exit(1)
