#!/usr/bin/env python3
"""Offline, immutable, phase-aware analysis of the preserved 1.62/1.63 receipts.

This tool never contacts the console, runs game code, or promotes a receipt to a
gameplay pass. Its output paths must not already exist.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import re
import statistics
from datetime import datetime, timezone

DEFAULT_BASELINE = pathlib.Path('D:/PS4-Java-Builds/minecraft-console-1.62/run-20261021T094438970659Z/console-receipt.json')
DEFAULT_CANDIDATE = pathlib.Path('D:/PS4-Java-Builds/minecraft-console-1.63/run-20261021T172403805426Z/console-receipt.json')
MARKER = 'REAL_MINECRAFT_METRIC '
PROFILE_KEYS = ('swap', 'pollIncludingJavaCallbacks', 'drawApi', 'uploadApi', 'syncApi', 'cursor', 'trace', 'fsyncAllIncludingGameFiles')


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    path = pathlib.Path(path)
    h = hashlib.sha256()
    size = 0
    with path.open('rb') as stream:
        while data := stream.read(1024 * 1024):
            h.update(data)
            size += len(data)
    return {'path': str(path.resolve()), 'bytes': size, 'sha256': h.hexdigest()}


def checked_file(record):
    actual = digest(record['path'])
    require(actual['bytes'] == record['bytes'] and actual['sha256'] == record['sha256'], 'file identity mismatch: ' + record['path'])
    return actual


def read_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))


def json_lines(path):
    return [json.loads(s) for s in pathlib.Path(path).read_text(encoding='utf-8').splitlines() if s]


def parse_game_log(text):
    metrics, events, server = [], [], []
    screen = None
    for line, raw in enumerate(text.splitlines(), 1):
        timestamp = raw[1:9] if re.match(r'^\[\d\d:\d\d:\d\d\]', raw) else None
        prefix = {'line': line, 'timestamp': timestamp}
        match = re.search(r'REAL_MINECRAFT (actual_[A-Za-z0-9_]+)', raw)
        if match:
            event = match.group(1)
            if event.startswith('actual_screen_'):
                screen = event.removeprefix('actual_screen_')
            events.append(dict(prefix, event=event))
        if '[Server thread/' in raw:
            server.append(dict(prefix, text=raw))
        if MARKER in raw:
            m = json.loads(raw.split(MARKER, 1)[1])
            require(type(m.get('elapsedMs')) is int and m['elapsedMs'] >= 0, 'invalid Java elapsed time')
            require(not metrics or m['elapsedMs'] > metrics[-1]['elapsedMs'], 'nonmonotonic Java elapsed time')
            require(type(m.get('titleObserved')) is bool and type(m.get('worldAndPlayerPresent')) is bool, 'invalid Java phase flags')
            require(isinstance(m.get('minecraftFps'), (int, float)) and math.isfinite(m['minecraftFps']) and m['minecraftFps'] >= 0, 'invalid FPS')
            require(type(m.get('minecraftFrameTimeNs')) is int and m['minecraftFrameTimeNs'] >= 0, 'invalid frame time')
            require(0 <= m['heapUsedBytes'] <= m['heapCommittedBytes'] <= m['heapMaxBytes'], 'invalid heap counters')
            metrics.append(dict(m, **prefix, lastObservedScreen=screen))
    require(metrics, 'no Java metrics')
    return {'metrics': metrics, 'events': events, 'serverLogs': server}


def validate_native(rows):
    require(len(rows) >= 2, 'native samples absent')
    for previous, row in zip(rows, rows[1:]):
        require(row['elapsedMs'] > previous['elapsedMs'], 'native elapsed time regression')
        require(row['frames'] >= previous['frames'], 'native frame counter regression')
        require(row['frames'] - previous['frames'] == row['intervalFrames'], 'native frame delta mismatch')
        require(row['intervalMs'] > 0 and row['intervalFrames'] >= 0, 'invalid native interval')


def title_bounds(metrics):
    first = next(m for m in metrics if m['titleObserved'])
    earlier = [m for m in metrics if m['elapsedMs'] < first['elapsedMs'] and not m['titleObserved']]
    require(earlier, 'missing pre-title lower bound')
    return {'lastFalseElapsedMs': earlier[-1]['elapsedMs'], 'firstTrueElapsedMs': first['elapsedMs'],
            'lastFalseLine': earlier[-1]['line'], 'firstTrueLine': first['line'],
            'clockOrigin': 'Java bridge metric origin; not package launch or native session origin',
            'meaning': 'Observer bounds only; title can appear between polls.'}


def menu_samples(game, native):
    """Exclude stale game FPS during a blocking click callback.

    An observer's titleObserved is historical. Even actual_screen can remain the
    title while its event callback is busy. If zero-frame telemetry follows the
    title, conservatively end the menu window before the preceding partial
    interval. Never average those repeated stale FPS fields into a menu result.
    """
    bounds = title_bounds(game['metrics'])
    first = bounds['firstTrueElapsedMs']
    stable = next(e['line'] for e in game['events'] if e['event'] == 'actual_title_screen_stable_no_loading_overlay')
    next_screen = next((e['line'] for e in game['events'] if e['line'] > stable and e['event'].startswith('actual_screen_')), math.inf)
    stall_index = next((i for i, n in enumerate(native) if n['elapsedMs'] >= first and n['intervalFrames'] == 0), None)
    cutoff = native[stall_index - 2]['elapsedMs'] if stall_index is not None and stall_index >= 2 else math.inf
    selected = [m for m in game['metrics'] if stable < m['line'] < next_screen and m['titleObserved'] and m['elapsedMs'] <= cutoff]
    require(selected, 'no uncontaminated title samples')
    return {'selection': 'after actual stable-title marker, before next screen transition; trim transition and zero-frame callback intervals',
            'lastFullyRetainedNativeBoundaryMs': None if math.isinf(cutoff) else cutoff,
            'samples': selected, 'count': len(selected),
            'meanReportedFps': statistics.mean(m['minecraftFps'] for m in selected),
            'meanReportedFrameTimeMs': statistics.mean(m['minecraftFrameTimeNs'] / 1e6 for m in selected),
            'qualification': 'Sparse game-reported values, not a controlled performance trial or native interval FPS.'}


def profile_delta(native, start, end):
    a = next(x for x in native if x['elapsedMs'] == start)
    b = next(x for x in native if x['elapsedMs'] == end)
    frames = b['frames'] - a['frames']
    require(frames > 0 and end > start, 'empty native profile window')
    result = {'startNativeElapsedMs': start, 'endNativeElapsedMs': end, 'durationMs': end-start,
              'startFrames': a['frames'], 'endFrames': b['frames'], 'completedFrames': frames,
              'completedFrameRate': frames * 1000 / (end-start), 'elapsedMsPerCompletedFrame': (end-start)/frames,
              'scope': 'Cumulative call wall-time deltas; categories overlap, may wait or run on different threads. Not GPU busy time or CPU attribution.', 'categories': {}}
    for key in PROFILE_KEYS:
        x, y = a['profileCpuWallCalls'][key], b['profileCpuWallCalls'][key]
        calls, us = y['calls'] - x['calls'], y['microseconds'] - x['microseconds']
        require(calls >= 0 and us >= 0, 'native profile counter regression')
        result['categories'][key] = {'calls': calls, 'microseconds': us, 'msPerCompletedFrame': us / 1000 / frames}
    return result


def load_run(receipt_path):
    receipt_path = pathlib.Path(receipt_path)
    receipt = read_json(receipt_path)
    verified = [checked_file(x) for x in receipt['files']]
    receiver, delivery_ref = checked_file(receipt['receiver']), checked_file(receipt['delivery'])
    delivery = read_json(delivery_ref['path'])
    require(receipt['buildId'] == delivery['buildId'], 'delivery build mismatch')
    require(receipt['packageSha256'] == delivery['package']['sha256'] == delivery['packageReadback']['sha256'], 'package receipt mismatch')
    package = checked_file(delivery['package'])
    readback = checked_file(delivery['packageReadback'])
    files = {pathlib.Path(x['path']).name: x for x in verified}

    def one(suffix):
        matches = [x for n, x in files.items() if n.endswith(suffix)]
        require(len(matches) == 1, 'ambiguous/absent ' + suffix)
        return matches[0]

    trace = json_lines(one('-trace.jsonl')['path'])
    pregame = read_json(one('-pregame.json')['path'])
    for source in [trace[0], pregame]:
        require(source['buildId'] == receipt['buildId'] and source['appVersion'] == delivery['appVersion'], 'run header build/version mismatch')
        require(str(source['runId']) == str(pregame['runId']), 'mixed run headers')
    run = str(pregame['runId'])
    require(all(('-' + run + '-') in n or ('-' + run + '.') in n for n in files), 'file not bound to selected run')
    native = json_lines(one('-telemetry.jsonl')['path'])
    validate_native(native)
    game_text = pathlib.Path(one('-minecraft.log')['path']).read_text(encoding='utf-8')
    game = parse_game_log(game_text)
    result = {'receipt': digest(receipt_path), 'receiver': receiver, 'delivery': delivery_ref,
              'package': package, 'readback': readback, 'buildId': receipt['buildId'],
              'runId': run, 'appVersion': delivery['appVersion'], 'rawFiles': verified,
              'firstTitleBounds': title_bounds(game['metrics']), 'menu': menu_samples(game, native),
              'gnmAllowedSuccessfulRecordedTraceRows': sum(x.get('operation') == 'after-sceGnmAreSubmitsAllowed' and x.get('code') == 1 for x in trace),
              'javaMetricCount': len(game['metrics']), 'nativeMetricCount': len(native),
              'screenEvents': game['events'], 'serverLogs': game['serverLogs'],
              'faultFileBytes': one('-fault.json')['bytes'],
              'savedExitRecordPresent': any(n.endswith('-minecraft-exit.json') for n in files),
              'hsErrInReceipt': any('hs_err' in n for n in files),
              'lastLogTimestamp': next((l[1:9] for l in reversed(game_text.splitlines()) if re.match(r'^\[\d\d:\d\d:\d\d\]', l)), None),
              'worldAndPlayerObservedByJava': any(m['worldAndPlayerPresent'] for m in game['metrics']),
              'worldAndPlayerObservedByNative': any(m['worldAndPlayerObserved'] for m in native)}
    return result, game, native, pregame


def analyze(baseline, candidate):
    old, old_game, old_native, old_pre = load_run(baseline)
    new, game, native, pre = load_run(candidate)
    require(old['appVersion'] == '1.62' and new['appVersion'] == '1.63', 'this comparison requires the preserved 1.62 and 1.63 runs')
    loading_event = next(e for e in game['events'] if e['event'] == 'actual_screen_eub')
    loading = [m for m in game['metrics'] if m['line'] > loading_event['line']]
    require(loading and all(m['lastObservedScreen'] == 'eub' for m in loading), 'loading phase not contiguous')
    a, b = loading[0], loading[-1]
    gc_delta = b['gcCollectionTimeMs'] - a['gcCollectionTimeMs']
    require(gc_delta >= 0, 'GC counter regression')
    peak = max(loading, key=lambda m: m['heapUsedBytes'])
    new['loading'] = {'screen': 'eub', 'event': loading_event, 'count': len(loading),
                      'firstElapsedMs': a['elapsedMs'], 'lastElapsedMs': b['elapsedMs'], 'durationMs': b['elapsedMs'] - a['elapsedMs'],
                      'firstGcCollectionCount': a['gcCollectionCount'], 'lastGcCollectionCount': b['gcCollectionCount'],
                      'firstGcCollectionTimeMs': a['gcCollectionTimeMs'], 'lastGcCollectionTimeMs': b['gcCollectionTimeMs'],
                      'gcCollectionTimeDeltaMs': gc_delta,
                      'gcCollectionTimeToElapsedRatio': gc_delta / (b['elapsedMs'] - a['elapsedMs']),
                      'peakSampledHeapUsedBytes': peak['heapUsedBytes'], 'peakHeapLine': peak['line'],
                      'maxSampledHeapCommittedBytes': max(m['heapCommittedBytes'] for m in loading),
                      'heapMaxBytes': b['heapMaxBytes'], 'samples': loading,
                      'limitations': ['GC aggregate counter is not per-thread CPU utilization or a pause distribution.',
                                      'Client loading-frame activity and heap changes do not prove integrated-server/chunk progress.',
                                      'Heap headroom does not measure native, GPU or total process memory.']}
    first_zero = next(i for i, n in enumerate(native) if n['elapsedMs'] >= new['firstTitleBounds']['firstTrueElapsedMs'] and n['intervalFrames'] == 0)
    last_zero = first_zero
    while last_zero + 1 < len(native) and native[last_zero + 1]['intervalFrames'] == 0:
        last_zero += 1
    before, after = native[first_zero - 1], native[last_zero + 1]
    new['worldEntryFrameGap'] = {'lastPartialInterval': before, 'firstZeroInterval': native[first_zero], 'lastZeroInterval': native[last_zero],
                                 'firstFrameAfterGap': after, 'zeroIntervalCount': last_zero-first_zero+1,
                                 'recordedMaxCompletedFrameIntervalMs': after['maxFrameMs'],
                                 'meaning': 'No completed swap during sampled intervals; frame completion resumes. Does not prove a deadlock or CPU idleness.'}
    new['steadyLoadingNativeProfile'] = profile_delta(native, 756116, 1108987)
    new['finalNativeProfile'] = native[-1]['profileCpuWallCalls']
    new['executionPermissionProbe'] = pre['executionPermissionProbe']
    new['exitEvidence'] = {'classification': 'unknown_manual_close_failure_without_saved_shutdown_or_fault_record',
                           'userReported': 'World loading stayed at 0%; PS system app-close reportedly produced a crash.',
                           'facts': ['No minecraft-exit record in retrieved receipt.', 'Fault record is empty.', 'No hs_err record in retrieved receipt.',
                                     'No server chunk/world-ready log or Java/native world-and-player observation.'],
                           'limitations': ['Absence of a saved fault is not proof of a clean shutdown or absence of a native crash.',
                                           'A final server keypair log bounds the last reported server stage; no server-thread stack or thread CPU sample was captured.',
                                           'The exact app-close crash reason and server progress remain unmeasured.']}
    report = {'schema': 1, 'status': 'preserved_console_evidence_phase_correct_analysis_not_gameplay_certification',
              'createdUtc': datetime.now(timezone.utc).isoformat(), 'analyzer': digest(__file__),
              'baseline': old, 'candidate': new,
              'comparisonLimits': ['Different runtime/image/settings changes and sparse observers prevent causal attribution to the interpreter compiler flags or logging alone.',
                                   'titleObserved is sticky; first-title elapsed bounds use metric polls, not exact screen event time.',
                                   'The Java bridge and native elapsed clocks have different origins; no timestamps are silently merged.',
                                   'Cumulative meanFrameMs/p95 include earlier phases; only interval counter differences are used for current phase timing.',
                                   'No CPU utilization, server thread state, GPU busy time, disk bandwidth, or shader/chunk progress percentage can be inferred from these counters.',
                                   'Recorded GNM trace rows are logging output, not the number of actual GPU submits or fsync calls.'],
              'nativeGameplayVerified': False, 'jitVerified': False, 'performanceImprovementClaimed': False}
    return report


def markdown(report):
    a, b = report['baseline'], report['candidate']
    p, load, gap = b['steadyLoadingNativeProfile'], b['loading'], b['worldEntryFrameGap']
    out = ['# GPU 1.63: phase-correct evidence', '',
           'This is a read-only analysis of preserved console records. It does not certify world gameplay, a clean app close, JIT execution, or a performance improvement.', '',
           f"1.62 build `{a['buildId']}`, run `{a['runId']}`, package SHA256 `{a['package']['sha256']}`.",
           f"1.63 build `{b['buildId']}`, run `{b['runId']}`, package SHA256 `{b['package']['sha256']}`.", '',
           '## Startup and menu', '',
           '| Run | Bridge-to-title poll bounds | Valid early menu samples | Mean reported FPS | Mean reported frame time |',
           '| --- | --- | --- | --- | --- |']
    for r in (a, b):
        x, m = r['firstTitleBounds'], r['menu']
        out.append(f"| {r['appVersion']} | {x['lastFalseElapsedMs']/1000:.3f}–{x['firstTrueElapsedMs']/1000:.3f} s | {m['count']} | {m['meanReportedFps']:.3f} | {m['meanReportedFrameTimeMs']:.6f} ms |")
    out.extend(['', '1.63 retains only the two uncontaminated menu records at 544483 and 554493 ms. Later title flags are historical; during the click callback the reported FPS/frame value repeats while native completed frames stop. Treating those stale values as menu performance would be incorrect.',
                'Startup bounds are elapsed from the Java bridge, not application launch. Observer intervals, image/settings and code differ. These data do not show a measured menu speedup or isolate an O3/logging effect.', '',
                '## World entry and server evidence', '',
                f"The last server-thread log is `{b['serverLogs'][-1]['text']}` (Minecraft log line {b['serverLogs'][-1]['line']}). No chunk or server-ready log follows. The client later samples loading screen `eub` {load['count']} times, from {load['firstElapsedMs']} to {load['lastElapsedMs']} ms ({load['durationMs']/1000:.3f} s); the last log is at {b['lastLogTimestamp']}.",
                f"Native telemetry records {gap['zeroIntervalCount']} complete zero-frame intervals, then rendering resumes with a maximum completed-frame interval of {gap['recordedMaxCompletedFrameIntervalMs']/1000:.6f} s. This is a long synchronous world-entry gap, not proof of a deadlock. Later loading frames complete at approximately {p['completedFrameRate']:.4f} FPS.",
                f"During the sampled eub interval, GC collection count rises from {load['firstGcCollectionCount']} to {load['lastGcCollectionCount']}; aggregate collection time rises from {load['firstGcCollectionTimeMs']} to {load['lastGcCollectionTimeMs']} ms ({load['gcCollectionTimeDeltaMs']} ms, {100*load['gcCollectionTimeToElapsedRatio']:.3f}% of that elapsed interval). Peak sampled Java heap is {load['peakSampledHeapUsedBytes']} bytes, maximum committed heap {load['maxSampledHeapCommittedBytes']} bytes, and heap maximum {load['heapMaxBytes']} bytes. No captured OOM is established by these measurements. Native/GPU allocations and all pause durations are not measured by Java heap counters.",
                'The observed render stack samples frequently contain DirectByteBuffer/Unsafe vertex writes and JOML/renderer methods. Sampling only the render thread cannot establish CPU shares or the integrated server’s progress. The last `Generating keypair` line warrants a targeted keypair/server-thread measurement, not a claim that RSA is already the confirmed bottleneck.', '',
                '## Native call-wall profile in the loading phase', '',
                f"Native interval {p['startNativeElapsedMs']}→{p['endNativeElapsedMs']} ms: {p['completedFrames']} frames over {p['durationMs']/1000:.3f} s, {p['elapsedMsPerCompletedFrame']:.6f} ms elapsed per completed frame. These are differences of cumulative counters at the same clock origin.", '',
                '| Category | Calls | Call wall time / completed frame |', '| --- | --- | --- |'])
    for name, c in p['categories'].items():
        out.append(f"| {name} | {c['calls']} | {c['msPerCompletedFrame']:.6f} ms |")
    out.extend(['', 'These API call-wall measurements can include waits and overlapping/nested work; they are not GPU busy time, CPU utilization, or additive percentages. In particular, a short draw-call wall time does not measure asynchronous GPU execution. The uninstrumented interval cannot be labelled entirely “Java time.”', '',
                '## Logging, permission and shutdown evidence', '',
                f"Recorded successful `after-sceGnmAreSubmitsAllowed` rows fall from {a['gnmAllowedSuccessfulRecordedTraceRows']} to {b['gnmAllowedSuccessfulRecordedTraceRows']}. This demonstrates the reduced retained output; it is not a submit-count or speedup measurement. The 1.63 fsync wrapper records {b['finalNativeProfile']['fsyncAllIncludingGameFiles']['calls']} calls and {b['finalNativeProfile']['fsyncAllIncludingGameFiles']['microseconds']/1000:.3f} ms aggregate call-wall time across the captured run. It is not valid to equate the earlier 15,235 trace rows with this new fsync counter or compute a saved time without the old timer.",
                'The pregame probe reports successful RW→RX transition, queried protection 5, valid containment/canaries, restoration to RW and unmap. No generated code executed; this establishes a permission-query prerequisite, not a functional Java JIT. Affinity readback is 0x3f (six bits), CPU mode raw 2; affinity was not modified.',
                'The user reported a crash when closing the app. The retrieved run contains no saved minecraft-exit record, an empty fault file and no hs_err file. Logs ending without a shutdown record cannot determine a clean exit, native crash, watchdog action, or the exact manual-close cause. Server thread states, thread CPU and chunk counters require the next observer.', '',
                '## Preservation and reproduction', '',
                'The JSON companion binds every raw receipt file, original receiver and delivery report by SHA256 and verifies both original package and FTP readback bytes. The analyzer rejects identity/counter inconsistencies and refuses to overwrite output. The untouched 1.63 pregame record describes a pregame snapshot; its pending flags are not interpreted as final game outcomes.', '',
                'Run `python native/performance-evidence-v164/analyze.py --output <new.json> --markdown <new.md>`; defaults select the exact preserved runs above. No network or console interaction occurs. Run `python -m unittest discover -s native/performance-evidence-v164 -p test_analyze.py` for reader edge cases.', ''])
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=pathlib.Path, default=DEFAULT_BASELINE)
    parser.add_argument('--candidate', type=pathlib.Path, default=DEFAULT_CANDIDATE)
    parser.add_argument('--output', type=pathlib.Path, required=True)
    parser.add_argument('--markdown', type=pathlib.Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists() and not args.markdown.exists(), 'output already exists; preserve completed results')
    report = analyze(args.baseline, args.candidate)
    for path, content in [(args.output, json.dumps(report, indent=2) + '\n'), (args.markdown, markdown(report))]:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(content)
    print(json.dumps({'status': report['status'], 'output': str(args.output.resolve()), 'markdown': str(args.markdown.resolve())}))


if __name__ == '__main__':
    main()
