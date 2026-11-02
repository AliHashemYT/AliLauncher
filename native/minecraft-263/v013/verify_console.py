"""AliLauncher — created and maintained by AliHashemYT.

Strict Port Check 0.13 evidence gates. Synthetic fixtures validate this parser;
they never establish execution on a physical PS4 or Minecraft compatibility.
"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import ROOT, bind, json, report


JAVA_MARKERS = [
    'ALI25_JAVA_STDERR_READY NIO_SIZE=25419480',
    'LWJGL343_JNI_REFERENCE_OK java=25 native_JNI=1 ffi=30800 native_callback=1 call_plan=1 memory_roundtrips=1000',
]


def verify(j, jt, s, st, output, faults, b):
    """Reject missing/stale/ambiguous success evidence; return only on a pass."""
    assert j['appVersion'] == s['appVersion'] == '0.13'
    assert s['schema'] == 2
    assert j['buildId'] == s['buildId'] == b['buildId']
    assert s['parentRunId'] == j['runId']
    assert jt[0]['runId'] == j['runId']
    assert st[0]['runId'] == s['runId'] and st[0]['parentRunId'] == j['runId']
    assert jt[0]['buildId'] == st[0]['buildId'] == b['buildId']
    assert j['executionMode'] == 'c1' and j['timeout'] is False
    assert j['minecraftExecuted'] is False
    for key in ['code', 'vmCode', 'destroyCode']:
        assert j[key] == 0, key
    for key in ['javaInvoked', 'javaPassed', 'vmCreated', 'vmDestroyed',
                'lwjglInvoked', 'lwjglPassed', 'sdlInitializationPassed']:
        assert j[key] is True, key
    assert j['javaPhase'] == 105 and j['compiledStatus'] == 31
    assert j['checksum'] == 620003808096
    assert j['lwjglPhase'] == 307 and j['stackBytes'] >= 8388608
    assert 12000000 <= j['elapsedUs'] < 185000000
    assert j['imageSha256'] == b['image']['sha256']
    assert j['jarSha256'] == b['jar']['sha256']

    rows = [x for x in jt if 'stage' in x]
    stages = [('execution-mode', 1), ('hash-java25-image', 0), ('hash-major69-probe', 0)]
    stages += [(f'hash-LWJGL-library-{i}', 0) for i in range(len(b['jars']))]
    stages += [
        ('register-java25-JNI', 0), ('configure-java25', 0),
        ('canonicalize-runtime-image', 0), ('canonicalize-probe-jar', 0),
        ('JNI-CreateJavaVM-begin', 0), ('JNI-CreateJavaVM-return', 0),
        ('java25-probe-begin', 0), ('java-phase', 101), ('java-phase', 102),
        ('compiled-method-flags', 31), ('java-phase', 103), ('java-phase', 104),
        ('java-phase', 105), ('java25-probe-return', 0),
        ('register-LWJGL-probe-natives', 0), ('java25-LWJGL-begin', 0),
        ('java25-LWJGL-return', 0), ('DestroyJavaVM-begin', 0),
        ('DestroyJavaVM-return', 0), ('worker-join', 0), ('shell-exit-request', 0),
    ]
    cursor = 0
    for stage, value in stages:
        cursor = next(i for i in range(cursor, len(rows))
                      if rows[i]['stage'] == stage and rows[i]['value'] == value) + 1
    assert not any('timeout' in x['stage'] or x['stage'] == 'shell-exit-returned'
                   for x in rows)
    times = [x['elapsedUs'] for x in rows]
    assert times == sorted(times), 'nonmonotonic Java trace timestamps'
    assert times[-1] >= 12000000, 'shutdown predates presentation interval'
    assert len(output.encode('utf8')) <= 1048576
    for marker in JAVA_MARKERS:
        assert marker in output, marker
    assert 'ALI25_LWJGL_UNSAFE_GPU_CLEANUP_DEFERRED' not in output
    assert not [x for x in faults if x['kind'] in [2, 3, 4, 5]], 'fatal signal/abort/exit'

    assert s['code'] == 0 and s['stage'] == 5 and s['javaGraphicsCleanup'] == 1
    assert s['width'] == 1280 and s['height'] == 720 and s['vendor'] == 0x1002
    assert s['presented'] >= 4 and s['drawCalls'] == s['presented']
    assert 12000000 <= s['elapsedUs'] < 180000000
    assert s['java25Executed'] is True and s['minecraftExecuted'] is False
    assert s['drawOwner'] == 'Java-LWJGL-Vulkan'
    assert s['javaVulkanDrawLoop'] is True and s['shaderPipeline'] is True
    v = s['video']
    assert v['width'] == 1280 and v['height'] == 720 and v['pitch'] >= 1280
    assert 2 <= v['buffers'] <= 8
    assert v['submitted'] == v['acknowledged'] == s['presented']
    assert v['lastSubmitted'] == v['lastAcknowledged'] and v['lastSubmitted'] > 0
    assert v['registered'] >= 1 and v['opened'] == v['closed'] and v['opened'] >= 1
    for key in ['pending', 'errors', 'lastCode', 'registrationFailures']:
        assert v[key] == 0, key
    phase_cursor = 0
    for phase in range(302, 308):
        phase_cursor = next(i for i in range(phase_cursor, len(st))
                            if st[i].get('stage') == 'java25-lwjgl-phase'
                            and st[i]['value'] == phase and st[i]['code'] == 0) + 1
    for name in ['embedded-GNM-entrypoints', 'LWJGL-owned-SDL-window',
                 'Java-presentation-begin', 'Java-presentation-end']:
        assert any(x.get('stage') == name and x['code'] == 0 for x in st), name
    begin = next(i for i, x in enumerate(st) if x.get('stage') == 'Java-presentation-begin')
    end = next(i for i, x in enumerate(st) if x.get('stage') == 'Java-presentation-end')
    assert begin < end, 'presentation completion precedes its start'
    for n in range(5):
        assert any(x.get('stage') == 'embedded-environment' and x['value'] == n
                   and x['code'] == 0 for x in st), n
    assert not any(x.get('stage') in ['SDL-Vulkan-probe-failed', 'before-native-present-loop']
                   for x in st), 'native helper or failed rendering path'


def fixture():
    """Synthetic parser input only; deliberately impossible physical run IDs."""
    b = dict(buildId='synthetic-parser-only', jars=[{}, {}, {}],
             image=dict(sha256='a' * 64), jar=dict(sha256='b' * 64))
    j = dict(appVersion='0.13', buildId=b['buildId'], runId='SYNTHETIC-JAVA',
             executionMode='c1', code=0, vmCode=0, destroyCode=0, timeout=False,
             minecraftExecuted=False, javaInvoked=True, javaPassed=True, vmCreated=True,
             vmDestroyed=True, lwjglInvoked=True, lwjglPassed=True, sdlInitializationPassed=True,
             javaPhase=105, compiledStatus=31, checksum=620003808096, lwjglPhase=307,
             stackBytes=8388608, elapsedUs=15000000, imageSha256='a' * 64, jarSha256='b' * 64)
    stages = [('execution-mode', 1), ('hash-java25-image', 0), ('hash-major69-probe', 0)]
    stages += [(f'hash-LWJGL-library-{i}', 0) for i in range(3)]
    stages += [
        ('register-java25-JNI', 0), ('configure-java25', 0),
        ('canonicalize-runtime-image', 0), ('canonicalize-probe-jar', 0),
        ('JNI-CreateJavaVM-begin', 0), ('JNI-CreateJavaVM-return', 0),
        ('java25-probe-begin', 0), ('java-phase', 101), ('java-phase', 102),
        ('compiled-method-flags', 31), ('java-phase', 103), ('java-phase', 104),
        ('java-phase', 105), ('java25-probe-return', 0),
        ('register-LWJGL-probe-natives', 0), ('java25-LWJGL-begin', 0),
        ('java25-LWJGL-return', 0), ('DestroyJavaVM-begin', 0),
        ('DestroyJavaVM-return', 0), ('worker-join', 0), ('shell-exit-request', 0),
    ]
    jt = [dict(buildId=b['buildId'], runId=j['runId'])]
    jt += [dict(stage=n, value=v, elapsedUs=i * 500000) for i, (n, v) in enumerate(stages)]
    s = dict(schema=2, appVersion='0.13', buildId=b['buildId'], runId='SYNTHETIC-SDL',
             parentRunId=j['runId'], code=0, stage=5, javaGraphicsCleanup=1,
             width=1280, height=720, vendor=0x1002, presented=8, drawCalls=8,
             elapsedUs=13000000, java25Executed=True, minecraftExecuted=False,
             drawOwner='Java-LWJGL-Vulkan', javaVulkanDrawLoop=True, shaderPipeline=True,
             video=dict(width=1280, height=720, pitch=1280, buffers=3,
                        submitted=8, acknowledged=8, lastSubmitted=8, lastAcknowledged=8,
                        registered=1, opened=1, closed=1, pending=0, errors=0,
                        lastCode=0, registrationFailures=0))
    st = [dict(buildId=b['buildId'], runId=s['runId'], parentRunId=j['runId'])]
    st += [dict(stage='java25-lwjgl-phase', value=i, code=0) for i in range(302, 308)]
    st += [dict(stage=n, code=0) for n in ['embedded-GNM-entrypoints',
            'LWJGL-owned-SDL-window', 'Java-presentation-begin', 'Java-presentation-end']]
    st += [dict(stage='embedded-environment', value=i, code=0) for i in range(5)]
    return [j, jt, s, st, '\n'.join(JAVA_MARKERS), [], b]


def selftest():
    args = fixture()
    verify(*args)
    rejected = []

    def reject(name, mutate):
        a = copy.deepcopy(args)
        mutate(a)
        try:
            verify(*a)
        except (AssertionError, KeyError, ValueError, StopIteration, TypeError):
            rejected.append(name)
        else:
            raise AssertionError('Malformed evidence accepted: ' + name)

    for key, value in [('buildId', 'stale'), ('lwjglPassed', False), ('compiledStatus', 1),
                       ('lwjglPhase', 305), ('vmDestroyed', False), ('timeout', True),
                       ('imageSha256', 'c' * 64), ('jarSha256', 'd' * 64), ('code', 1)]:
        reject(key, lambda a, k=key, v=value: a[0].__setitem__(k, v))
    for key, value in [('schema', 1), ('parentRunId', 'wrong-run'), ('javaGraphicsCleanup', 0),
                       ('presented', 0), ('drawCalls', 7), ('minecraftExecuted', True),
                       ('drawOwner', 'native-helper-on-LWJGL-created-window'),
                       ('javaVulkanDrawLoop', False), ('shaderPipeline', False), ('stage', 4)]:
        reject('graphics.' + key, lambda a, k=key, v=value: a[2].__setitem__(k, v))
    for key, value in [('acknowledged', 7), ('errors', 1), ('pending', 1),
                       ('registrationFailures', 1), ('width', 1920), ('closed', 0),
                       ('lastAcknowledged', 7), ('lastCode', -1)]:
        reject('video.' + key, lambda a, k=key, v=value: a[2]['video'].__setitem__(k, v))
    reject('missing-shader-evidence', lambda a: a[2].pop('shaderPipeline'))
    reject('missing-draw-count', lambda a: a[2].pop('drawCalls'))
    reject('missing-Java-FFI-execution', lambda a: a.__setitem__(4, JAVA_MARKERS[0]))
    reject('unsafe-cleanup-warning', lambda a: a.__setitem__(4, a[4] + '\nALI25_LWJGL_UNSAFE_GPU_CLEANUP_DEFERRED'))
    reject('fatal-signal', lambda a: a[5].append(dict(kind=2)))
    reject('explicit-process-exit', lambda a: a[5].append(dict(kind=5)))
    reject('missing-shutdown', lambda a: a[1].pop())
    reject('missing-Java-Vulkan-phase', lambda a: a.__setitem__(3, [x for x in a[3] if x.get('value') != 304]))
    reject('missing-presentation-start', lambda a: a.__setitem__(3, [x for x in a[3] if x.get('stage') != 'Java-presentation-begin']))
    reject('missing-presentation-completion', lambda a: a.__setitem__(3, [x for x in a[3] if x.get('stage') != 'Java-presentation-end']))
    reject('native-render-helper', lambda a: a[3].append(dict(stage='before-native-present-loop', code=0)))
    reject('trace-time-reversed', lambda a: a[1][-1].__setitem__('elapsedUs', 1))
    report('java25-lwjgl343-validator-reference-v013.json', dict(
        schema=1, status='PC_synthetic_parser_checks_only', rejectedCases=rejected,
        acceptedSyntheticCases=1, physicalConsoleTested=False, source=bind(__file__)))
    print(f'Port Check 0.13 validator: 1 synthetic positive + {len(rejected)} negative cases passed; no physical pass claimed.')


def collect():
    cp = ROOT / 'artifacts/minecraft263-console-collection-latest.json'
    c = json.loads(cp.read_text(encoding='utf8'))
    bp = ROOT / 'artifacts/java25-lwjgl343-build-v013.json'
    b = json.loads(bp.read_text(encoding='utf8'))
    runs = []
    files = {Path(r['local']['path']).name: r for r in c['files']}
    assert len(files) == len(c['files']), 'ambiguous duplicate console filenames'

    def read(name, kind='json'):
        r = files[name]
        p = Path(r['local']['path'])
        assert r['stable'] and bind(p) == r['local']
        t = p.read_text(encoding='utf8')
        if kind == 'json':
            return json.loads(t)
        if kind == 'lines':
            return [json.loads(x) for x in t.splitlines() if x]
        return t

    for name in files:
        if not name.startswith('j25-') or not name.endswith('-trace.jsonl'):
            continue
        jt = read(name, 'lines')
        if not jt or jt[0].get('buildId') != b['buildId']:
            continue
        stem = name.removesuffix('-trace.jsonl')
        rid = jt[0]['runId']
        result = dict(runId=rid, verified=False, trace=files[name]['local'])
        try:
            j = read(stem + '-summary.json')
            result['summary'] = files[stem + '-summary.json']['local']
            result['recordedJavaResult'] = j
            assert stem + '-timeout.json' not in files
            assert not (stem + '-hs-error.log' in files and files[stem + '-hs-error.log']['local']['bytes'])
            matches = []
            for n in files:
                if n.startswith('sdl-') and n.endswith('-trace.jsonl'):
                    t = read(n, 'lines')
                    if t and t[0].get('buildId') == b['buildId'] and t[0].get('parentRunId') == rid:
                        matches.append((n, t))
            assert len(matches) == 1, 'missing or ambiguous SDL child run'
            sn, st = matches[0]
            ss = sn.replace('-trace.jsonl', '-summary.json')
            s = read(ss)
            verify(j, jt, s, st, read(stem + '-java.log', 'text'),
                   read(stem + '-fault.jsonl', 'lines'), b)
            result.update(verified=True, sdlRunId=s['runId'], sdlSummary=files[ss]['local'],
                          recordedSdlResult=s, actualJavaOutput=files[stem + '-java.log']['local'])
        except (AssertionError, KeyError, ValueError, StopIteration, TypeError) as e:
            result['failure'] = 'Evidence gate failed: ' + (str(e) or 'missing completion or required check')
        result['lastJavaTraceRecord'] = jt[-1]
        runs.append(result)
    passed = any(x['verified'] for x in runs)
    report('java25-lwjgl343-console-results-v013.json', dict(
        schema=1, build=bind(bp), collection=bind(cp), runs=runs,
        physicalCombinedJava25LwjglSdlVulkanPassed=passed,
        javaVulkanDrawLoopVerified=passed, shaderPipelineVerified=passed,
        minecraftExecuted=False))


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else collect()
