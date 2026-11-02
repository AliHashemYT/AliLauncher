"""Capture the explicitly selected PS4 HDMI card; never select a default camera."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FRAME_FILTER = 'select=gte(n\\,15),blackframe=amount=99:threshold=24'


def blank_frame(stderr):
    return any(int(value) >= 99 for value in re.findall(r'\bpblack:(\d+)', stderr))


def executable(explicit=None):
    if explicit:
        return Path(explicit).resolve()
    candidates = list((ROOT / '.deps/ffmpeg-capture').glob('*/bin/ffmpeg.exe'))
    if len(candidates) != 1:
        raise RuntimeError('Install the pinned FFmpeg capture dependency or supply --ffmpeg')
    return candidates[0]


def run(ffmpeg, arguments, timeout=12):
    try:
        return subprocess.run([str(ffmpeg), '-hide_banner', *arguments],
                              capture_output=True, text=True, errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError('capture_timeout: no usable frame arrived; check HDMI signal and device ownership')


def devices(text):
    result = []
    current = None
    for line in text.splitlines():
        match = re.search(r'"([^"]+)" \((video|audio)\)', line)
        if match:
            current = {'name': match[1], 'kind': match[2]}
            result.append(current)
        alias = re.search(r'Alternative name "([^"]+)"', line)
        if alias and current:
            current['identity'] = alias[1]
    return result


def select_device(entries, source='card'):
    candidates = [d for d in entries if d['kind'] == 'video' and
                  ((source == 'card' and d['name'] == 'USB2 Video' and
                    'vid_345f&pid_2131' in d.get('identity', '').lower()) or
                   (source == 'obs' and d['name'] == 'OBS Virtual Camera' and
                    '{a3fce0f5-3493-419f-958a-aba1250ec20b}' in d.get('identity', '').lower()))]
    if len(candidates) != 1:
        raise RuntimeError('device_disconnected_or_ambiguous: expected exactly one selected ' + source + ' device')
    return candidates[0]


def modes(text):
    result = []
    for line in text.splitlines():
        match = re.search(r'(pixel_format|vcodec)=([\w]+).*?min s=(\d+)x(\d+) fps=([\d.]+).*?max s=(\d+)x(\d+) fps=([\d.]+)', line)
        if match and (match[3], match[4]) == (match[6], match[7]):
            result.append({'option': match[1], 'format': match[2], 'width': int(match[3]),
                           'height': int(match[4]), 'minFps': float(match[5]), 'maxFps': float(match[8])})
    return result


def select_mode(entries, source='card'):
    usable = [m for m in entries if m['minFps'] <= 30 <= m['maxFps']]
    if not usable and source == 'obs':
        usable = [m for m in entries if 0 < m['minFps'] <= m['maxFps'] <= 61]
    if not usable:
        raise RuntimeError('unsupported_format: device exposes no fixed-size 30 FPS capture mode')
    return min(usable, key=lambda m: (0 if (m['width'], m['height']) == (1280, 720) else 1,
                                     abs(m['height'] - 720), 0 if m['format'] == 'mjpeg' else 1))


def inventory(ffmpeg, source='card'):
    listed = run(ffmpeg, ['-list_devices', 'true', '-f', 'dshow', '-i', 'dummy'])
    entries = devices(listed.stderr)
    selected = select_device(entries, source)
    options = run(ffmpeg, ['-list_options', 'true', '-f', 'dshow', '-i', 'video=' + selected['identity']])
    supported = modes(options.stderr)
    if not supported:
        raise RuntimeError('device_busy_or_unavailable: unable to enumerate formats; close other capture apps')
    chosen = select_mode(supported, source)
    chosen = {**chosen, 'fps': 30 if chosen['minFps'] <= 30 <= chosen['maxFps'] else chosen['minFps']}
    return {'device': selected, 'devices': entries, 'supportedModes': supported,
            'selectedMode': chosen}


def snapshot(ffmpeg, output=None, source='card'):
    info = inventory(ffmpeg, source)
    mode = info['selectedMode']
    target = Path(output) if output else ROOT / 'artifacts/capture' / (datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.png')
    target = target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError('Refusing to replace an existing capture')
    result = run(ffmpeg, ['-nostdin', '-f', 'dshow', '-rtbufsize', '64M',
                         '-video_size', f"{mode['width']}x{mode['height']}", '-framerate', str(mode['fps']),
                         '-' + mode['option'], mode['format'], '-i', 'video=' + info['device']['identity'],
                         '-an', '-vf', FRAME_FILTER, '-frames:v', '1', '-update', '1',
                         '-n', str(target)], timeout=15)
    if result.returncode or not target.is_file():
        if target.exists():
            target.unlink()
        raise RuntimeError('device_busy_or_no_signal: capture failed; close other apps using USB2 Video\n' + result.stderr[-2000:])
    if blank_frame(result.stderr):
        target.unlink()
        raise RuntimeError('blank_video: no visible PS4 screen; wait for the signal before sending input')
    info.update({'status': 'captured', 'evidence': 'capture-card-frame' if source == 'card' else 'obs-virtual-camera-frame', 'path': str(target),
                 'capturedAt': datetime.now(timezone.utc).isoformat(),
                 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                 'ffmpegSha256': hashlib.sha256(ffmpeg.read_bytes()).hexdigest()})
    target.with_suffix('.json').write_text(json.dumps(info, indent=2), encoding='utf-8')
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('inspect', 'snapshot'))
    parser.add_argument('--ffmpeg')
    parser.add_argument('--output')
    parser.add_argument('--source', choices=('card', 'obs'), default='card')
    args = parser.parse_args()
    try:
        ffmpeg = executable(args.ffmpeg)
        result = inventory(ffmpeg, args.source) if args.command == 'inspect' else snapshot(ffmpeg, args.output, args.source)
        print(json.dumps({key: value for key, value in result.items() if key not in ('devices', 'supportedModes')}, indent=2))
    except Exception as error:
        print(json.dumps({'status': 'failed', 'error': str(error)}))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
