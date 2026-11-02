"""Reject malformed/incomplete Java GPU receipts; no hardware-positive fixture."""
import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('java_gpu_record_reference', HERE/'record.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
checks = 0


def reject(call):
    global checks
    try:
        call()
    except (ValueError, KeyError, TypeError, IndexError):
        checks += 1
        return
    raise AssertionError('Malformed/failing evidence accepted')


def encoded(row):
    return json.dumps(row, separators=(',', ':')).encode('ascii')


def main():
    expected = {'schema': 1, 'appVersion': '1.17', 'probe': r.PROBE, 'buildId': '00000000-0000-4000-8000-000000000000',
                'runId': '123', 'driverArchiveSha256': 'a'*64, 'eglArchiveSetSha256': 'b'*64, 'faultRecordAppVersion': '1.17'}
    for data in (b'', b'null', b'[]', b'true', b'{', b'{"a":1,"a":2}', b'{"x":NaN}', b'{"x":Infinity}', b'\xff', b'{}\n{}'):
        reject(lambda data=data: r.strict_json(data))
    for key in expected:
        for value in (None, False, 'wrong'):
            changed = dict(expected)
            changed[key] = value
            reject(lambda changed=changed: r.identity(changed, expected))
    for run in ('', '../1', '-1', '1\n', '1/2', 'x', '1'*21, 123, True):
        reject(lambda run=run: r.expected_identity({'buildId': expected['buildId'], 'driverArchive': {'sha256': 'a'*64},
                                                  'eglArchiveSetSha256': 'b'*64}, run))
    initial = {'operation': 'system-service-init', 'stage': 0, 'code': 0}
    def malformed_trace(row):
        return r.trace(encoded(expected) + b'\n' + encoded(initial) + b'\n' + encoded(row), expected)
    for row in ({'javaStage': None}, {'javaStage': ''}, {'javaStage': 3}, {'javaStage': 'x'*257},
                {'javaStage': 'a\n'}, {'javaStage': '\0'}, {'javaStage': 'é'}, {'javaStage': 'x', 'extra': 0},
                {**initial, 'operation': 'unknown'}, {**initial, 'stage': True}, {**initial, 'stage': 7},
                {**initial, 'code': False}, {**initial, 'code': 2**31}):
        reject(lambda row=row: malformed_trace(row))
    reject(lambda: r.trace(encoded(expected), expected))
    reject(lambda: r.trace(encoded(expected) + b'\n' + encoded({'javaStage': 'starts too early'}), expected))
    reject(lambda: r.trace(b'x'*(r.MAX_BYTES+1), expected))
    minimal = {**expected, 'status': 'native_egl_worker_returned', 'code': 1, 'workerCreated': True, 'workerJoined': False,
               'requestedStackBytes': 8388608, 'videoOutPresented': False, 'javaIntegrated': False, 'nativePlay': False}
    for key, value in [('code', False), ('workerCreated', 1), ('workerJoined', 0), ('requestedStackBytes', 0),
                       ('videoOutPresented', True), ('javaIntegrated', True), ('nativePlay', True), ('status', 'passed')]:
        reject(lambda key=key, value=value: r.summary(encoded({**minimal, key: value}), expected))
    reject(lambda: r.summary(encoded({**minimal, 'javaGpu': {}}), expected))
    java = {**{k: True for k in r.JAVA_BOOLS}, **{k: 0 for k in r.JAVA_INTS}, 'glStage': 6, 'glResult': 511}
    joined = {**minimal, 'workerJoined': True, 'code': 0, 'stackQueryCode': 0, 'stackBytes': 8388608, 'stage': 6,
              'eglError': 0x3000, 'glError': 0, 'glMajor': 4, 'glMinor': 6, 'profileMask': 1,
              'nativeVkVendorId': 0x1002, 'nativeVkDeviceId': 0x9920,
              **{key: True for key in r.native.BOOLS}, 'nativeVkSoftwareRejected': False,
              'vendor': 'Mesa', 'renderer': 'zink Vulkan 1.3(PlayStation 4 Liverpool (MESA_RADV))',
              'version': '4.6 core', 'glsl': '4.60', 'diagnostic': '', 'pixels': copy.deepcopy(r.native.PATTERNS),
              'javaGpu': java, 'javaIntegrated': True}
    win={**{key:True for key in r.WINDOW_BOOLS},**{key:0 for key in r.WINDOW_INTS},
         'stage':6,'width':1280,'height':720,'eglError':0x3000,'framesDrawn':4,'framesPresented':4,
         'videoOpened':1,'videoClosed':1,'videoRegistered':1,'videoHandle':-1,'videoWidth':1280,'videoHeight':720,
         'videoPitch':1280,'videoBuffers':3,'videoFormat':-2147474944,'videoTiling':1,
         'submitted':5,'acknowledged':5,'lastSubmitted':5,'lastAcknowledged':5,'pixels':copy.deepcopy(r.WINDOW_PATTERNS)}
    joined.update(window=win,videoOutPresented=True)
    for value in (None, [], {}, {**java, 'extra': 0}):
        reject(lambda value=value: r.summary(encoded({**joined, 'javaGpu': value}), expected))
    for key in r.JAVA_BOOLS:
        reject(lambda key=key: r.summary(encoded({**joined, 'javaGpu': {**java, key: 1}}), expected))
    for key in r.JAVA_INTS:
        for value in (False, 2**31, -2**31-1, '0'):
            reject(lambda key=key, value=value: r.summary(encoded({**joined, 'javaGpu': {**java, key: value}}), expected))
    reject(lambda: r.summary(encoded({**joined, 'javaIntegrated': False}), expected))
    # Native scene failures must still fail after the additional Java fields.
    operations = [initial, {'operation': 'native-fault-capture-installed-before-jvm', 'stage': 0, 'code': 0},
                  {'operation': 'gnm-provider-init', 'stage': 0, 'code': 0}]
    def op(name):
        return {'operation': name, 'stage': 0, 'code': 0}
    operations[1:1]=[op('videoout-module-before-init'),op('videoout-module-init')]
    operations += [op(name) for name in ('after-vkQueueSubmit', 'after-vkWaitForFences', 'after-vkMapMemory-readback',
                   'native-radv-precheck', 'egl-environment-check', 'before-eglGetPlatformDisplay', 'before-eglInitialize',
                   'before-eglCreateContext', 'egl-current-context-and-size')]
    for scene in (1, 2):
        operations += [op(name) for name in (f'before-egl-scene-{scene}-fence', 'before-sceGnmFlushGarlic',
                       'after-sceGnmFlushGarlic', 'before-sceGnmSubmitCommandBuffers', 'after-sceGnmSubmitCommandBuffers',
                       f'after-egl-scene-{scene}-readback')]
    stages = ['Native GPU Java bootstrap begin', 'Zero JNI_CreateJavaVM begin', 'Zero JNI_CreateJavaVM returned',
              'GL actual Java render calls begin', 'Zero DestroyJavaVM begin', 'Zero DestroyJavaVM returned',
              'Native GPU Java bootstrap returned']
    operations += [op('window-egl-display'),op('window-egl-create-surface')]
    operations += [op('dispatch-before-driBindContext')]
    for name in r.DISPATCH_NAMES[1:]:
        operations += [op('dispatch-before-'+name)]
        if name=='CreateSwapchainKHR':operations += [op('wsi-guard-complete')]
        operations += [op('dispatch-after-'+name)]
    operations += [op('dispatch-after-driBindContext'),op('window-video-before-open'),
                   {**op('window-video-open-returned'),'code':7},{**op('window-video-open'),'code':7},op('window-video-register')]
    operations += [op('window-video-submit'),op('window-video-acknowledged'),op('glfw-initial-window-flip-acknowledged')]
    for frame in range(4):
        operations += [{**op('window-before-frame-fence'),'code':frame},op('after-sceGnmFlushGarlic'),op('after-sceGnmSubmitCommandBuffers'),
                       {**op('window-after-frame-readback'),'code':frame},{**op('window-before-swap'),'code':frame},
                       op('window-video-submit'),op('window-video-acknowledged'),{**op('window-after-swap-acknowledged'),'code':frame}]
    operations += [op('window-video-close'),op('window-probe-returned')]
    operations.append(op('fault-capture-restored-before-jvm'))
    for name in stages:
        operations.append({'javaStage': name})
        if name == stages[3]:
            operations += [op(n) for n in ('before-sceGnmFlushGarlic', 'after-sceGnmFlushGarlic',
                                          'before-sceGnmSubmitCommandBuffers', 'after-sceGnmSubmitCommandBuffers')]
    operations += [op('worker-joined'), op('shell-exit-request')]
    for key, value in [('code', 1), ('workerCreated', False), ('stackQueryCode', 22), ('stackBytes', 8192),
                       ('eglError', 0x3001), ('glError', 0x500), ('nativeVkSoftwareRejected', True),
                       ('renderer', 'llvmpipe'), ('version', 'OpenGL ES 3.2'), ('profileMask', 2)]:
        reject(lambda key=key, value=value: r.validate_success({**joined, key: value}, operations))
    for key in r.native.BOOLS - {'nativeVkSoftwareRejected'}:
        reject(lambda key=key: r.validate_success({**joined, key: False}, operations))
    for key in r.JAVA_BOOLS:
        reject(lambda key=key: r.validate_success({**joined, 'javaGpu': {**java, key: False}, 'javaIntegrated': False}, operations))
    for key in r.JAVA_INTS:
        changed = {**java, key: java[key] + 1}
        reject(lambda changed=changed: r.validate_success({**joined, 'javaGpu': changed, 'javaIntegrated': False}, operations))
        reject(lambda changed=changed: r.summary(encoded({**joined, 'javaGpu': changed}), expected))
    for name in stages:
        changed = [row for row in operations if row.get('javaStage') != name]
        reject(lambda changed=changed: r.validate_success(joined, changed))
        changed = operations + [{'javaStage': name}]
        reject(lambda changed=changed: r.validate_success(joined, changed))
    for name in ('native-fault-capture-installed-before-jvm', 'after-egl-scene-2-readback', 'worker-joined', 'shell-exit-request'):
        changed = [row for row in operations if row.get('operation') != name]
        reject(lambda changed=changed: r.validate_success(joined, changed))
    begin = operations.index({'javaStage': stages[3]})
    end = operations.index({'javaStage': stages[4]})
    for name in ('after-sceGnmFlushGarlic', 'after-sceGnmSubmitCommandBuffers'):
        # Old native calls remain; only real forwarding during the Java region is removed.
        changed = operations[:begin] + [row for row in operations[begin:end] if row.get('operation') != name] + operations[end:]
        reject(lambda changed=changed: r.validate_success(joined, changed))
    changed = copy.deepcopy(operations)
    first = changed.index({'javaStage': stages[1]})
    last = changed.index({'javaStage': stages[2]})
    changed[first], changed[last] = changed[last], changed[first]
    reject(lambda: r.validate_success(joined, changed))
    for value in (None,[],{}, {**win,'extra':0}):
        reject(lambda value=value:r.summary(encoded({**joined,'window':value}),expected))
    for key in r.WINDOW_BOOLS:
        reject(lambda key=key:r.summary(encoded({**joined,'window':{**win,key:1}}),expected))
        reject(lambda key=key:r.validate_success({**joined,'window':{**win,key:False},'videoOutPresented':False},operations))
    for key in r.WINDOW_INTS:
        reject(lambda key=key:r.summary(encoded({**joined,'window':{**win,key:False}}),expected))
    for key,value in [('code',1),('stage',5),('width',640),('height',360),('eglError',0x3001),('glError',0x500),
                      ('framesDrawn',3),('framesPresented',3),('videoOpened',2),('videoClosed',0),('videoRegistered',0),
                      ('videoRegistrationFailures',2),('videoErrors',1),('videoHandle',7),('videoWidth',640),('videoHeight',360),
                      ('videoPitch',1),('videoBuffers',1),('videoFormat',0),('videoTiling',0),('submitted',3),('acknowledged',3),
                      ('lastSubmitted',0),('lastAcknowledged',3),('lastPending',1)]:
        changed={**win,key:value}
        reject(lambda changed=changed:r.validate_success({**joined,'window':changed,'videoOutPresented':False},operations))
        reject(lambda changed=changed:r.summary(encoded({**joined,'window':changed}),expected))
    for pixels in ([],[[]],[[[False,0,0,0]]*4]*4,[[[256,0,0,0]]*4]*4):
        reject(lambda pixels=pixels:r.window({**win,'pixels':pixels}))
    stale=copy.deepcopy(win);stale['pixels'][3]=stale['pixels'][0]
    reject(lambda:r.validate_success({**joined,'window':stale},operations))
    win_start=next(i for i,x in enumerate(operations) if x.get('operation')=='window-egl-display')
    for changed in ([x for x in operations if x.get('operation')!='wsi-guard-complete'],
                    [{**x,'code':22} if x.get('operation')=='wsi-guard-complete' else x for x in operations]):
        try:r.validate_success(joined,changed)
        except ValueError as error:
            assert str(error)=='Missing successful WSI preflight',str(error)
            global checks
            checks+=1
        else:raise AssertionError('Missing/failed actual WSI preflight accepted')
    for name in r.DISPATCH_NAMES:
        for marker in ('dispatch-before-'+name,'dispatch-after-'+name):
            changed=[x for x in operations if x.get('operation')!=marker]
            try:r.validate_success(joined,changed)
            except ValueError as error:
                assert str(error)=='Missing actual window dispatch: '+name,str(error)
                checks+=1
            else:raise AssertionError('Missing real dispatch marker accepted')
    # Each ownership defect must reach this specific rejection, rather than
    # accidentally passing through an unrelated malformed-fixture gate.
    restore_name='fault-capture-restored-before-jvm'
    restore_row=op(restore_name)
    variants=[
        [x for x in operations if x.get('operation')!=restore_name],
        operations[:-1]+[restore_row]+operations[-1:],
        [{**x,'code':22} if x.get('operation')==restore_name else x for x in operations],
    ]
    removed=[x for x in operations if x.get('operation')!=restore_name]
    variants.append(removed[:win_start]+[restore_row]+removed[win_start:])
    variants.append(removed[:-2]+[restore_row]+removed[-2:])
    for changed in variants:
        try:
            r.validate_success(joined,changed)
        except ValueError as error:
            assert str(error)=='Native fault ownership not restored before JVM',str(error)
            checks+=1
        else:
            raise AssertionError('Invalid native/JVM signal ownership accepted')
    for name in ('window-video-submit','window-video-acknowledged','after-sceGnmFlushGarlic','after-sceGnmSubmitCommandBuffers',
                 'window-before-swap','window-after-frame-readback','window-video-open','window-video-close','window-probe-returned'):
        changed=operations[:win_start]+[x for x in operations[win_start:] if x.get('operation')!=name]
        reject(lambda changed=changed:r.validate_success(joined,changed))
    for name in ('videoout-module-before-init','videoout-module-init'):
        variants=[
            [x for x in operations if x.get('operation')!=name],
            operations[:-1]+[op(name)]+operations[-1:],
            [{**x,'code':22} if x.get('operation')==name else x for x in operations],
        ]
        removed=[x for x in operations if x.get('operation')!=name]
        variants.append(removed[:win_start]+[op(name)]+removed[win_start:])
        for changed in variants:
            try:r.validate_success(joined,changed)
            except ValueError as error:
                assert str(error)=='Missing/failed/reordered VideoOut service initialization',str(error)
                checks+=1
            else:raise AssertionError('Invalid VideoOut initialization accepted')
    for changed in (
            [x for x in operations if x.get('operation')!='window-video-open-returned'],
            [{**x,'code':8} if x.get('operation')=='window-video-open-returned' else x for x in operations],
            [{**x,'code':-1} if x.get('operation')=='window-video-open-returned' else x for x in operations]):
        try:r.validate_success(joined,changed)
        except ValueError as error:
            assert str(error)=='VideoOut raw return/observer sequence mismatch',str(error)
            checks+=1
        else:raise AssertionError('Missing or mismatched raw VideoOut return accepted')
    marker='glfw-initial-window-flip-acknowledged'
    variants=[[x for x in operations if x.get('operation')!=marker],
              operations[:-1]+[op(marker)]+operations[-1:],
              [{**x,'code':22} if x.get('operation')==marker else x for x in operations]]
    removed=[x for x in operations if x.get('operation')!=marker]
    after_draw=next(i for i,x in enumerate(removed) if x.get('operation')=='window-after-frame-readback')
    variants.append(removed[:after_draw]+[op(marker)]+removed[after_draw:])
    for changed in variants:
        try:r.validate_success(joined,changed)
        except ValueError as error:
            assert str(error)=='Missing/failed/reordered GLFW initialization flip acknowledgment',str(error)
            checks+=1
        else:raise AssertionError('Invalid GLFW initialization frame accepted')
    for name in ('window-video-submit','window-video-acknowledged'):
        changed=copy.deepcopy(operations);index=next(i for i,x in enumerate(changed) if x.get('operation')==name);changed.pop(index)
        try:r.validate_success(joined,changed)
        except ValueError as error:
            assert str(error)=='GLFW initial or four-frame video observation missing',str(error)
            checks+=1
        else:raise AssertionError('Missing actual GLFW initial flip accepted')
    changed=operations[:-1]+[{'operation':'window-glfw-error','stage':0,'code':0x10008}]+operations[-1:]
    try:r.validate_success(joined,changed)
    except ValueError as error:
        assert str(error)=='GLFW emitted an error during the native window session',str(error)
        checks+=1
    else:raise AssertionError('GLFW error callback accepted as full success')
    inputs = [r.binding(__file__), r.binding(HERE/'record.py'), r.binding(ROOT/'native/gpu/egl-delivery-v109/record.py'),
              r.binding(ROOT/'native/gpu/v107/record.py'), r.binding(ROOT/'native/gpu/record-console.py')]
    prior = ROOT/'artifacts/gpu-java-schema-reference-1.10.json'
    prior_data = json.loads(prior.read_text())
    assert prior_data['status'] == 'passed_negative_only_java_gpu_receipt_schema'
    for row in [prior_data['validator'], *prior_data['inputs']]:
        assert r.binding(row['path']) == row
    inputs.append(r.binding(prior))
    report = {'schema': 1, 'status': 'passed_negative_only_java_gpu_window_receipt_schema', 'checks': checks,
              'validator': r.binding(HERE/'record.py'), 'inputs': inputs, 'priorNativeSchemaChecks': prior_data['checks'],
              'consoleTested': False, 'hardwarePositiveAccepted': False, 'realFtpUsed': False,
              'scope': 'Malformed and failing Java/VM/JNI/GL/cleanup/type/lifecycle evidence rejected. Java-region native forwarding is required. No simulated hardware-positive result accepted.'}
    target = ROOT/'artifacts/gpu-window-schema-reference-1.17.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'checks': checks, 'report': str(target)}))


if __name__ == '__main__':
    main()
