"""AliLauncher — created and maintained by AliHashemYT.

Strict Port Check 0.14 evidence gates. Synthetic fixtures validate this parser;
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


EARLY_STAGES=['native-main-enter','native-system-service-begin','native-system-service-return','native-logs-open',
    'worker-entered','JNI-CreateJavaVM-begin','JNI-CreateJavaVM-return','worker-join','shell-exit-request']
VULKAN_STAGES=['Vulkan-bootstrap-begin','Vulkan-instance-begin','Vulkan-instance-created','Vulkan-surface-begin',
    'Vulkan-surface-created','Vulkan-physical-device-selected','Vulkan-device-begin','Vulkan-device-created',
    'Vulkan-surface-capabilities-begin','WSI-current-width','WSI-current-height','WSI-min-width','WSI-min-height',
    'WSI-max-width','WSI-max-height','WSI-chosen-width','WSI-chosen-height','Vulkan-swapchain-begin',
    'Vulkan-swapchain-created','Vulkan-swapchain-image-count','Vulkan-pipeline-begin','Vulkan-pipeline-created',
    'Vulkan-vertex-upload-complete','Vulkan-first-acquire-begin','Vulkan-first-submit-begin',
    'Vulkan-first-draw-completed','Vulkan-first-present-begin','VideoOut-first-present-acknowledged',
    'Java-graphics-cleanup-begin','Java-graphics-cleanup-complete']


def verify(j, jt, s, st, output, faults, b, native=None):
    """Reject missing/stale/ambiguous success evidence; return only on a pass."""
    assert native and native[0].get('nativeBeforeJvm') is True, 'missing early native evidence'
    assert native[0]['buildId']==b['buildId'] and native[0]['runId']==j['runId']
    assert native[0]['appVersion']=='0.14'
    native_rows=[x for x in native if 'stage' in x]
    nc=0
    for name in EARLY_STAGES:
        nc=next(i for i in range(nc,len(native_rows)) if native_rows[i]['stage']==name and native_rows[i]['value']==0)+1
    native_times=[x['elapsedUs'] for x in native_rows]
    assert native_times==sorted(native_times) and native_times[-1]>=12000000, 'native startup/shutdown chronology'
    assert j['appVersion'] == s['appVersion'] == '0.14'
    assert s['schema'] == 2
    assert j['buildId'] == s['buildId'] == b['buildId']
    assert s['parentRunId'] == j['runId']
    assert jt[0]['runId'] == j['runId']
    assert st[0]['runId'] == s['runId'] and st[0]['parentRunId'] == j['runId']
    assert jt[0]['buildId'] == st[0]['buildId'] == b['buildId']
    child_times=[x['elapsedUs'] for x in st[1:]]
    assert child_times==sorted(child_times), 'nonmonotonic Vulkan trace timestamps'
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
    cursor=0
    for name in VULKAN_STAGES:
        cursor=next(i for i in range(cursor,len(st)) if st[i].get('stage')==name and st[i]['code']==0)+1
    def value(name):return next(x['value'] for x in st if x.get('stage')==name and x['code']==0)
    assert value('WSI-chosen-width')==1280 and value('WSI-chosen-height')==720
    current=(value('WSI-current-width')&0xffffffff,value('WSI-current-height')&0xffffffff)
    assert current in [(0xffffffff,0xffffffff),(1280,720)], 'invalid actual/fixed WSI extent'
    assert 0<(value('WSI-min-width')&0xffffffff)<=1280<=(value('WSI-max-width')&0xffffffff)
    assert 0<(value('WSI-min-height')&0xffffffff)<=720<=(value('WSI-max-height')&0xffffffff)
    assert value('Vulkan-physical-device-selected')==4098
    assert value('Vulkan-swapchain-image-count')==v['buffers']
    assert value('VideoOut-first-present-acknowledged')==1
    assert 'ALI25_WSI_CAPS current=' in output and 'ALI25_WSI_SELECTED 1280x720 variable=' in output
    assert 'ALI25_SWAPCHAIN images='+str(v['buffers'])+' extent=1280x720' in output
    assert 'ALI25_JAVA_VULKAN_DRAW_OK frames='+str(s['presented'])+' draws='+str(s['drawCalls'])+' cleanup=1' in output



def fixture():
    """Synthetic parser input only; deliberately impossible physical run IDs."""
    b = dict(buildId='synthetic-parser-only', jars=[{}, {}, {}],
             image=dict(sha256='a' * 64), jar=dict(sha256='b' * 64))
    j = dict(appVersion='0.14', buildId=b['buildId'], runId='SYNTHETIC-JAVA',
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
    s = dict(schema=2, appVersion='0.14', buildId=b['buildId'], runId='SYNTHETIC-SDL',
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
    vals={'WSI-current-width':-1,'WSI-current-height':-1,'WSI-min-width':1,'WSI-min-height':1,
        'WSI-max-width':16384,'WSI-max-height':16384,'WSI-chosen-width':1280,'WSI-chosen-height':720,
        'Vulkan-physical-device-selected':4098,'Vulkan-swapchain-image-count':3,'VideoOut-first-present-acknowledged':1}
    st += [dict(stage=name,value=vals.get(name,0),code=0) for name in VULKAN_STAGES]
    for i,row in enumerate(st[1:]):row['elapsedUs']=i*1000
    native=[dict(buildId=b['buildId'],runId=j['runId'],appVersion='0.14',nativeBeforeJvm=True)]
    native += [dict(stage=name,value=0,elapsedUs=i*1500000) for i,name in enumerate(EARLY_STAGES)]
    text='\n'.join(JAVA_MARKERS)+'\nALI25_WSI_CAPS current=4294967295x4294967295 min=1x1 max=16384x16384 requested=1280x720'
    text+='\nALI25_WSI_SELECTED 1280x720 variable=true\nALI25_SWAPCHAIN images=3 extent=1280x720'
    text+='\nALI25_JAVA_VULKAN_DRAW_OK frames=8 draws=8 cleanup=1'
    return [j,jt,s,st,text,[],b,native]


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
    reject('missing-early-native-log',lambda a:a.__setitem__(7,None))
    reject('wrong-early-native-build',lambda a:a[7][0].__setitem__('buildId','stale'))
    reject('wrong-early-native-run',lambda a:a[7][0].__setitem__('runId','stale'))
    reject('missing-before-JVM-proof',lambda a:a[7][0].__setitem__('nativeBeforeJvm',False))
    for stage in EARLY_STAGES:
        reject('missing-native-'+stage,lambda a,n=stage:a.__setitem__(7,[x for x in a[7] if x.get('stage')!=n]))
    for stage in ['Vulkan-device-created','WSI-current-width','WSI-chosen-width','Vulkan-swapchain-created','Vulkan-pipeline-created','Vulkan-first-draw-completed','VideoOut-first-present-acknowledged']:
        reject('missing-stage-'+stage,lambda a,n=stage:a.__setitem__(3,[x for x in a[3] if x.get('stage')!=n]))
    reject('mixed-undefined-extent',lambda a:next(x for x in a[3] if x.get('stage')=='WSI-current-height').__setitem__('value',720))
    reject('chosen-wrong-extent',lambda a:next(x for x in a[3] if x.get('stage')=='WSI-chosen-width').__setitem__('value',1920))
    reject('missing-Java-extent-selection',lambda a:a.__setitem__(4,a[4].replace('ALI25_WSI_SELECTED','MISSING')))
    reject('wrong-Java-draw-count',lambda a:a.__setitem__(4,a[4].replace('frames=8','frames=7')))
    reject('Vulkan-trace-time-reversed',lambda a:a[3][-1].__setitem__('elapsedUs',1))
    report('java25-lwjgl343-validator-reference-v014.json', dict(
        schema=1, status='PC_synthetic_parser_checks_only', rejectedCases=rejected,
        acceptedSyntheticCases=1, physicalConsoleTested=False, source=bind(__file__)))
    print(f'Port Check 0.14 validator: 1 synthetic positive + {len(rejected)} negative cases passed; no physical pass claimed.')


def collect():
    cp = ROOT / 'artifacts/minecraft263-console-collection-v014.json'
    c = json.loads(cp.read_text(encoding='utf8'))
    bp = ROOT / 'artifacts/java25-lwjgl343-build-v014.json'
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

    assert c['expectedBuildId']==b['buildId'], 'collection belongs to a different build'
    candidates=set()
    for name in files:
        if name.startswith('j25-') and (name.endswith('-trace.jsonl') or name.endswith('-native-startup.jsonl')):
            rows=read(name,'lines')
            if rows and rows[0].get('buildId')==b['buildId']:
                candidates.add(name.removesuffix('-trace.jsonl').removesuffix('-native-startup.jsonl'))
    for stem in sorted(candidates):
        rid=stem.removeprefix('j25-');jt=[];native=[];j=None;faults=[]
        result=dict(runId=rid,verified=False)
        try:
            if stem+'-native-startup.jsonl' in files:
                native=read(stem+'-native-startup.jsonl','lines');result['nativeStartup']=files[stem+'-native-startup.jsonl']['local']
                result['lastNativeTraceRecord']=native[-1]
            jt=read(stem+'-trace.jsonl','lines');result['trace']=files[stem+'-trace.jsonl']['local']
            result['lastJavaTraceRecord']=jt[-1]
            j=read(stem+'-summary.json');result['recordedJavaResult']=j;result['summary']=files[stem+'-summary.json']['local']
            if stem+'-fault.jsonl' in files:faults=read(stem+'-fault.jsonl','lines')
            result['fatalFaultCount']=sum(x.get('kind') in [2,3,4,5] for x in faults)
            result['exitClassification']=('watchdog_timeout' if j.get('timeout') or stem+'-timeout.json' in files else
                'native_fault_or_abort_or_explicit_exit' if result['fatalFaultCount'] else
                'controlled_exit_after_failed_probe' if j.get('code')!=0 and j.get('destroyCode')==0 and any(x.get('stage')=='shell-exit-request' and x['value']==0 for x in jt) else
                'completion_requires_validation')
            output=read(stem+'-java.log','text')
            result['firstJavaFailure']=next((x[:300] for x in output.splitlines() if x.startswith(('java.lang.','org.lwjgl.'))),None)
            assert stem+'-timeout.json' not in files
            assert not (stem+'-hs-error.log' in files and files[stem+'-hs-error.log']['local']['bytes'])
            matches=[]
            for name in files:
                if name.startswith('sdl-') and name.endswith('-trace.jsonl'):
                    st=read(name,'lines')
                    if st and st[0].get('buildId')==b['buildId'] and st[0].get('parentRunId')==rid:matches.append((name,st))
            assert len(matches)==1,'missing or ambiguous SDL child run'
            sn,st=matches[0];ss=sn.replace('-trace.jsonl','-summary.json');s=read(ss)
            result['recordedSdlResult']=s;result['sdlSummary']=files[ss]['local']
            verify(j,jt,s,st,output,faults,b,native)
            result.update(verified=True,sdlRunId=s['runId'],actualJavaOutput=files[stem+'-java.log']['local'],exitClassification='selected_probe_pass_and_clean_shutdown')
        except (AssertionError,KeyError,ValueError,StopIteration,TypeError) as error:
            result['failure']='Evidence gate failed: '+(str(error) or 'missing completion or required check')
            if 'exitClassification' not in result:
                result['exitClassification']='early_native_start_without_complete_Java_evidence' if native else 'missing_native_startup_evidence'
        runs.append(result)
    passed = any(x['verified'] for x in runs) and c.get('collectionComplete',True) and not c.get('errors')
    report('java25-lwjgl343-console-results-v014.json', dict(
        schema=1, build=bind(bp), collection=bind(cp), runs=runs,
        expectedBuildRunFound=bool(runs),
        missingEvidence=[] if runs else ['No matching expected-build startup trace was collected; launch failure versus missing logging is unproven'],
        physicalCombinedJava25LwjglSdlVulkanPassed=passed,
        javaVulkanDrawLoopVerified=passed, shaderPipelineVerified=passed,
        minecraftExecuted=False))


if __name__ == '__main__':
    selftest() if '--selftest' in sys.argv else collect()
