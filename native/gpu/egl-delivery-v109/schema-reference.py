"""Negative-only receipt tests; no native execution, FTP or hardware pass."""
import copy
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('native_egl_receipt',HERE/'record.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
checks=0


def reject(call):
    global checks
    try:call()
    except (ValueError,KeyError,TypeError):checks+=1;return
    raise AssertionError('Malformed/failing evidence was accepted')


def encoded(row):return json.dumps(row,separators=(',',':')).encode('ascii')


def main():
    expected={'schema':1,'appVersion':'1.09','probe':r.PROBE,'buildId':'00000000-0000-4000-8000-000000000000',
              'runId':'123','driverArchiveSha256':'a'*64,'eglArchiveSetSha256':'b'*64,'faultRecordAppVersion':'1.07'}
    for data in (b'',b'null',b'[]',b'1',b'true',b'{',b'{"a":1,"a":2}',b'{"x":NaN}',b'{"x":Infinity}',b'\xff',b'{}\n{}'):
        reject(lambda data=data:r.strict_json(data))
    for key in expected:
        for value in (None,False,'wrong'):
            changed=dict(expected);changed[key]=value
            reject(lambda changed=changed:r.identity(changed,expected))
    for run in ('','../1','-1','1\n','1/2','x','1'*21,123,True):
        reject(lambda run=run:r.expected_identity({'buildId':expected['buildId'],'driverArchive':{'sha256':'a'*64},'eglArchiveSetSha256':'b'*64},run))
    op={'operation':'system-service-init','stage':0,'code':0}
    for row in ({**op,'operation':'unknown'},{**op,'stage':True},{**op,'stage':7},{**op,'code':False},
                {**op,'code':2**31},{**op,'extra':0}):
        reject(lambda row=row:r.trace(encoded(expected)+b'\n'+encoded(row),expected))
    reject(lambda:r.trace(encoded(expected),expected))
    reject(lambda:r.trace(encoded(expected)+b'\n'+encoded({**op,'operation':'worker-joined'}),expected))
    reject(lambda:r.trace(b'x'*(r.MAX_BYTES+1),expected))
    minimal={**expected,'status':'native_egl_worker_returned','code':1,'workerCreated':True,'workerJoined':False,
             'requestedStackBytes':8388608,'videoOutPresented':False,'javaIntegrated':False,'nativePlay':False}
    for key,value in [('code',False),('workerCreated',1),('workerJoined',0),('requestedStackBytes',0),
                      ('videoOutPresented',True),('javaIntegrated',True),('nativePlay',True),('status','passed')]:
        changed=dict(minimal);changed[key]=value;reject(lambda changed=changed:r.summary(encoded(changed),expected))
    reject(lambda:r.summary(encoded({**minimal,'extra':0}),expected))
    joined={**minimal,'workerJoined':True,'code':0,'stackQueryCode':0,'stackBytes':8388608,'stage':6,
            'eglError':0x3000,'glError':0,'glMajor':3,'glMinor':2,'profileMask':1,'nativeVkVendorId':0x1002,'nativeVkDeviceId':0x9920,
            **{key:True for key in r.BOOLS},'nativeVkSoftwareRejected':False,
            'vendor':'Mesa','renderer':'zink Vulkan 1.3(PlayStation 4 Liverpool (MESA_RADV))','version':'3.2 core',
            'glsl':'1.50','diagnostic':'','pixels':copy.deepcopy(r.PATTERNS)}
    for key in r.BOOLS:
        changed=dict(joined);changed[key]=1;reject(lambda changed=changed:r.summary(encoded(changed),expected))
    for key in r.INTS:
        changed=dict(joined);changed[key]=True;reject(lambda changed=changed:r.summary(encoded(changed),expected))
    for key,limit in r.TEXTS.items():
        changed=dict(joined);changed[key]='x'*limit;reject(lambda changed=changed:r.summary(encoded(changed),expected))
    for pixels in ([],[[]],[[[0,0,0,0]]*4]*3,[[[True,0,0,0]]*4]*2,[[[256,0,0,0]]*4]*2):
        reject(lambda pixels=pixels:r.summary(encoded({**joined,'pixels':pixels}),expected))
    # No baseline below is submitted for positive acceptance. Each call has an
    # explicit invalid/failure invariant, including guards, cleanup and renderer.
    operations=[{'operation':'system-service-init','stage':0,'code':0},
                {'operation':'gnm-provider-init','stage':0,'code':0}]
    for name in ('after-vkQueueSubmit','after-vkWaitForFences','after-vkMapMemory-readback',
                 'native-radv-precheck','egl-environment-check','before-eglGetPlatformDisplay',
                 'before-eglInitialize','before-eglCreateContext','egl-current-context-and-size'):
        operations.append({'operation':name,'stage':0,'code':0})
    for scene in (1,2):
        for name in (f'before-egl-scene-{scene}-fence','before-sceGnmFlushGarlic','after-sceGnmFlushGarlic',
                     'before-sceGnmSubmitCommandBuffers','after-sceGnmSubmitCommandBuffers',f'after-egl-scene-{scene}-readback'):
            operations.append({'operation':name,'stage':5,'code':0})
    operations += [{'operation':'worker-joined','stage':6,'code':0},{'operation':'shell-exit-request','stage':6,'code':0}]
    bad_fields=[('code',1),('workerCreated',False),('workerJoined',False),('stackQueryCode',22),('stackBytes',8192),
                ('stage',5),('nativeVkVendorId',0),('nativeVkDeviceId',0),('nativeVkSoftwareRejected',True),
                ('eglError',0x3001),('glError',0x500),('glMajor',2),('glMinor',1),('profileMask',2),
                ('renderer','llvmpipe'),('renderer','zink Vulkan Liverpool MESA_RADV software'),
                ('renderer','zink Vulkan Liverpool MESA_RADV Intel'),('version','OpenGL ES 3.2'),('vendor',''),('glsl','')]
    bad_fields += [(key,False) for key in r.BOOLS-{'nativeVkSoftwareRejected'}]
    for key,value in bad_fields:
        changed=dict(joined);changed[key]=value;reject(lambda changed=changed:r.validate_success(changed,operations))
    stale=copy.deepcopy(joined);stale['pixels'][1]=stale['pixels'][0]
    reject(lambda:r.validate_success(stale,operations))
    for name in ('native-radv-precheck','egl-environment-check','egl-current-context-and-size',
                 'after-egl-scene-1-readback','after-egl-scene-2-readback','after-vkWaitForFences',
                 'after-sceGnmFlushGarlic','after-sceGnmSubmitCommandBuffers','worker-joined','shell-exit-request'):
        changed=[op for op in operations if op['operation']!=name]
        reject(lambda changed=changed:r.validate_success(joined,changed))
    changed=copy.deepcopy(operations);changed[-1]['code']=5
    reject(lambda:r.validate_success(joined,changed))
    changed=copy.deepcopy(operations);changed[5],changed[6]=changed[6],changed[5]
    reject(lambda:r.validate_success(joined,changed))
    failure={**expected,'schema':1,'appVersion':'1.07','signal':11,'contextCode':0,'mainAddress':'0x0000000000010000',
             'pc':'0x0000000000010000','sp':'0x0000000000020000','fp':'0x0000000000000000','faultAddress':'0x0000000000000000','recoveryAttempted':False}
    for key in ('probe','driverArchiveSha256','eglArchiveSetSha256','faultRecordAppVersion'):failure.pop(key)
    for key,value in [('appVersion','1.09'),('buildId','old'),('runId','124'),('signal',True),('signal',1),
                      ('contextCode',False),('contextCode',71),('recoveryAttempted',True),('pc','0x1'),('sp','0x0000000000000000')]:
        changed=dict(failure);changed[key]=value;reject(lambda changed=changed:r.fault(encoded(changed),expected))
    # Bind the already executed provider/fault canary tests, without rerunning
    # them or relabeling them as a new GL hardware result.
    refs=[]
    for name,status in [('gpu-submission-reference-1.07.json','passed_transparent_submission_forwarding_reference'),
                        ('gpu-fault-reference-1.07.json','passed_fault_decoder_and_injected_native_action_reference')]:
        path=ROOT/'artifacts'/name;data=json.loads(path.read_text());assert data['status']==status and data['consoleTested'] is False
        for row in [*data['inputs'],data['executable']]:assert r.binding(row['path'])==row
        refs.append(r.binding(path))
    report={'schema':1,'status':'passed_negative_only_native_egl_receipt_schema','checks':checks,
            'validator':r.binding(HERE/'record.py'),
            'inputs':[r.binding(__file__),r.binding(ROOT/'native/gpu/v107/record.py'),r.binding(ROOT/'native/gpu/record-console.py'),
                      r.binding(ROOT/'.deps/openorbis-0.5.4/include/bits/errno.h'),*refs],
            'priorNativeCanaryReferences':refs,'consoleTested':False,'hardwarePositiveAccepted':False,'realFtpUsed':False,
            'scope':'Rejected malformed identities/types/records and failed guards/cleanup/core/renderer/pattern/submission invariants. No fake hardware-positive baseline accepted.'}
    target=ROOT/'artifacts/gpu-egl-schema-reference-1.09.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'checks':checks,'report':str(target)}))


if __name__=='__main__':main()
