"""Read only new, exact GPU1.09 project records and validate OpenGL evidence."""
import argparse
from datetime import datetime,timezone
from ftplib import FTP
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('gpu_v107_readonly_record',ROOT/'native/gpu/v107/record.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
base=prior.base
require,binding,strict_json=prior.require,base.binding,base.strict_json
MAX_BYTES=2*1024*1024
REMOTE='/data/ps4java/gpu-probe'
PROBE='native-egl-core32-v109'
IDENTITY_KEYS={'schema','appVersion','probe','buildId','runId','driverArchiveSha256','eglArchiveSetSha256','faultRecordAppVersion'}
MIN_KEYS=IDENTITY_KEYS|{'status','code','workerCreated','workerJoined','requestedStackBytes','videoOutPresented','javaIntegrated','nativePlay'}
BOOLS={'nativeVkReadbackVerified','nativeVkNativeBuild','nativeVkDeviceSelected','nativeVkSoftwareRejected','nativeVkCleanupComplete',
       'contextCreated','nativeRenderer','shadersLinked','framebufferComplete','textureReadback','depthReadback','readbackGuards','cleanupComplete'}
INTS={'stackQueryCode','stackBytes','stage','eglError','glError','glMajor','glMinor','profileMask','nativeVkVendorId','nativeVkDeviceId'}
TEXTS={'vendor':256,'renderer':512,'version':256,'glsl':256,'diagnostic':512}
JOIN_KEYS=BOOLS|INTS|set(TEXTS)|{'pixels'}
OPS=prior.OPS|{'gnm-provider-init','native-radv-precheck','egl-environment-check','before-eglGetPlatformDisplay',
    'before-eglInitialize','before-eglCreateContext','egl-current-context-and-size','before-egl-scene-1-fence',
    'after-egl-scene-1-readback','before-egl-scene-2-fence','after-egl-scene-2-readback'}
PATTERNS=[[[255,0,0,255],[0,255,0,255],[0,0,255,255],[255,255,0,255]],
          [[0,255,255,255],[255,0,255,255],[255,128,0,255],[64,128,192,255]]]


def number(value,low=-2**31,high=2**31-1):
    return type(value) is int and low<=value<=high


def expected_identity(delivery,run):
    require(type(run) is str and re.fullmatch(r'[0-9]{1,20}',run), 'Exact numeric run ID required')
    return {'schema':1,'appVersion':'1.09','probe':PROBE,'buildId':delivery['buildId'],'runId':run,
            'driverArchiveSha256':delivery['driverArchive']['sha256'],
            'eglArchiveSetSha256':delivery['eglArchiveSetSha256'],'faultRecordAppVersion':'1.07'}


def identity(row,expected):
    for key,value in expected.items():
        require(type(row.get(key)) is type(value) and row[key]==value, 'EGL identity mismatch: '+key)


def trace(data,expected):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES, 'Trace size')
    lines=data.splitlines();require(2<=len(lines)<=16384, 'Trace line count')
    header=strict_json(lines[0]);require(set(header)==IDENTITY_KEYS, 'Trace header fields');identity(header,expected)
    operations=[]
    for line in lines[1:]:
        row=strict_json(line)
        require(set(row)=={'operation','stage','code'} and type(row['operation']) is str and row['operation'] in OPS,
                'Unknown trace operation/fields')
        require(number(row['stage'],0,6) and number(row['code']), 'Trace stage/code type or bounds')
        operations.append(row)
    require(operations[0]['operation']=='system-service-init', 'Missing first service-init marker')
    return operations


def summary(data,expected):
    row=strict_json(data);identity(row,expected)
    require(type(row.get('workerJoined')) is bool and set(row)==MIN_KEYS|(JOIN_KEYS if row['workerJoined'] else set()),
            'Summary fields/worker type')
    require(row['status']=='native_egl_worker_returned' and number(row['code']) and type(row['workerCreated']) is bool,
            'Summary status/code/created type')
    require(type(row['requestedStackBytes']) is int and row['requestedStackBytes']==8388608, 'Configured stack changed')
    for key in ('videoOutPresented','javaIntegrated','nativePlay'):
        require(type(row[key]) is bool and row[key] is False, 'Unverified scope claim: '+key)
    if row['workerJoined']:
        for key in BOOLS:require(type(row[key]) is bool, 'Result boolean type: '+key)
        for key in INTS:
            require(number(row[key],0,2**40) if key=='stackBytes' else number(row[key]), 'Result integer type: '+key)
        for key,limit in TEXTS.items():
            require(type(row[key]) is str and len(row[key].encode('utf-8'))<limit and '\0' not in row[key], 'Result text bounds: '+key)
        p=row['pixels']
        require(type(p) is list and len(p)==2 and all(type(scene) is list and len(scene)==4 and
                all(type(pixel) is list and len(pixel)==4 and all(number(c,0,255) for c in pixel) for pixel in scene) for scene in p),
                'Pixel array geometry/component type')
    return row


def validate_success(row,operations):
    require(row['code']==0 and row['workerCreated'] is True and row['workerJoined'] is True and
            row['stackQueryCode']==0 and row['stackBytes']>=8388608 and row['stage']==6, 'Worker/probe did not complete')
    require(row['nativeVkVendorId']==0x1002 and row['nativeVkDeviceId']==0x9920 and
            row['nativeVkSoftwareRejected'] is False, 'Native device/rejection mismatch')
    for key in BOOLS-{'nativeVkSoftwareRejected'}:require(row[key] is True, 'Missing capability: '+key)
    require(row['eglError']==0x3000 and row['glError']==0 and row['glMajor']>=3 and
            (row['glMajor']>3 or row['glMinor']>=2) and row['glMinor']>=0 and
            row['profileMask']&1 and not row['profileMask']&2, 'Real OpenGL core3.2/error gate failed')
    renderer=row['renderer'];lower=renderer.lower()
    require(renderer.startswith('zink Vulkan ') and 'liverpool' in lower and 'mesa_radv' in lower and
            not any(name in lower for name in ('llvmpipe','softpipe','lavapipe','swrast','software','nvidia','intel')),
            'Unaccepted GL renderer')
    require(row['vendor'] and row['version'] and row['glsl'] and 'opengl es' not in row['version'].lower(), 'Missing/ES GL strings')
    require(row['pixels']==PATTERNS, 'Changing texture/depth pattern mismatch')
    markers=['native-radv-precheck','egl-environment-check','before-eglGetPlatformDisplay','before-eglInitialize',
             'before-eglCreateContext','egl-current-context-and-size','before-egl-scene-1-fence','after-egl-scene-1-readback',
             'before-egl-scene-2-fence','after-egl-scene-2-readback','worker-joined','shell-exit-request']
    positions=[]
    for name in markers:
        matches=[i for i,r in enumerate(operations) if r['operation']==name]
        require(len(matches)==1 and operations[matches[0]]['code']==0, 'Missing/failed/repeated marker: '+name)
        positions.append(matches[0])
    require(positions==sorted(positions) and len(set(positions))==len(positions) and
            operations[-1]['operation']=='shell-exit-request' and operations[-1]['code']==0, 'Trace ordering/exit mismatch')
    require(operations[0]['code']==0 and any(r['operation']=='gnm-provider-init' and r['code']==0 for r in operations),
            'Service/provider did not initialize')
    precheck=positions[0]
    for name in ('after-vkQueueSubmit','after-vkWaitForFences','after-vkMapMemory-readback'):
        require(any(r['operation']==name and r['code']==0 for r in operations[:precheck]), 'Missing native precheck call: '+name)
    for lo,hi in ((positions[6],positions[7]),(positions[8],positions[9])):
        region=operations[lo:hi+1]
        for before,after,code in [('before-sceGnmFlushGarlic','after-sceGnmFlushGarlic',0),
                                  ('before-sceGnmSubmitCommandBuffers','after-sceGnmSubmitCommandBuffers',0)]:
            b=[i for i,r in enumerate(region) if r['operation']==before]
            a=[i for i,r in enumerate(region) if r['operation']==after and r['code']==code]
            require(b and a and any(x<y for x in b for y in a), 'Missing actual GL GNM forwarding: '+after)


def fault(data,expected):
    row=strict_json(data)
    require(set(row)=={'schema','appVersion','buildId','runId','signal','contextCode','mainAddress','pc','sp','fp','faultAddress','recoveryAttempted'},
            'Fault fields')
    for key,value in {'schema':1,'appVersion':'1.07','buildId':expected['buildId'],'runId':expected['runId'],'recoveryAttempted':False}.items():
        require(type(row[key]) is type(value) and row[key]==value, 'Known reused fault identity mismatch')
    require(type(row['signal']) is int and row['signal'] in (4,6,8,10,11,12) and
            type(row['contextCode']) is int and row['contextCode'] in (0,22,92), 'Fault signal/context code')
    for key in ('mainAddress','pc','sp','fp','faultAddress'):
        require(type(row[key]) is str and re.fullmatch('0x[0-9a-f]{16}',row[key]), 'Fault address format')
    require(int(row['mainAddress'],16)>=16384, 'Missing executable anchor')
    if row['contextCode']==0:require(int(row['pc'],16)>=16384 and int(row['sp'],16)>=16384, 'Invalid decoded context')
    return row


def delivery(path):
    d=base.read(path)
    require(d.get('appVersion')=='1.09' and d.get('probe')==PROBE and d.get('transferVerified') is True and
            d.get('remotePackage')=='/data/pkg/PS4-Java-GPU-Probe-1.09.pkg' and d.get('faultRecordAppVersion')=='1.07',
            'Unverified/wrong EGL delivery')
    for key in ('package','packageReport','preservationIndex','preservedPackage','packageReadback','schemaReference'):
        base.verify_binding(d[key])
    p=d['package']
    for key in ('preservedPackage','packageReadback'):
        require(d[key]['bytes']==p['bytes'] and d[key]['sha256']==p['sha256'], 'Delivery/readback length/hash mismatch')
    index=base.read(d['preservationIndex']['path']);copies={}
    require(index['packageSha256']==p['sha256'] and index['packageReportSha256']==d['packageReport']['sha256'], 'Preservation identity')
    for row in index['files']:
        base.verify_binding({'path':row['preservedPath'],'bytes':row['bytes'],'sha256':row['sha256']})
        require(row['originalPath'] not in copies, 'Duplicate preserved original')
        copies[row['originalPath']]=row
    report=base.read(d['packageReport']['path'])
    require(report['status']=='native_egl_experimental_package_structurally_validated' and report['appVersion']=='1.09' and
            report['buildId']==d['buildId'] and report['driverArchive']==d['driverArchive'] and
            report['eglArchives']==d['eglArchives'] and report['eglArchiveSetSha256']==d['eglArchiveSetSha256'] and report['package']==p,
            'Package/delivery archive binding mismatch')
    require(re.fullmatch('[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',d['buildId']), 'Build UUID format')
    require(len(d['eglArchives'])==4 and hashlib.sha256(''.join(r['sha256'] for r in d['eglArchives']).encode('ascii')).hexdigest()==d['eglArchiveSetSha256'],
            'EGL archive aggregate mismatch')
    for row in report['inputs']:
        preserved=copies.get(row['path'])
        require(preserved is not None and preserved['bytes']==row['bytes'] and preserved['sha256']==row['sha256'], 'Missing frozen input')
    gate=base.read(d['schemaReference']['path'])
    require(gate['status']=='passed_negative_only_native_egl_receipt_schema' and gate['validator']==binding(__file__) and
            gate['hardwarePositiveAccepted'] is False and gate['realFtpUsed'] is False, 'Changed receiver/schema gate')
    return d


def collect(args):
    d=delivery(args.delivery);expected=expected_identity(d,args.run)
    names=[f'v109-{args.run}-{suffix}' for suffix in ('trace.jsonl','summary.json','fault.json','driver.log')]
    prior_names={r['name'] for key in ('beforeInventory','afterUploadInventory') for r in d[key]['files']}
    require(not set(names)&prior_names, 'Selected run predates upload')
    contents={}
    with FTP(timeout=15) as ftp:
        ftp.connect(args.host,args.port);ftp.login();ftp.cwd(REMOTE);ftp.voidcmd('TYPE I')
        seen={Path(n).name for n in ftp.nlst()};require(names[0] in seen, 'Exact trace absent')
        for name in names:
            if name not in seen:continue
            captures=[]
            for attempt in range(2):
                data=bytearray();deadline=time.monotonic()+30
                def append(part):
                    require(len(data)+len(part)<=MAX_BYTES and time.monotonic()<deadline, 'Retrieval exceeds bounds/deadline')
                    data.extend(part)
                ftp.retrbinary('RETR '+REMOTE+'/'+name,append,blocksize=4096);captures.append(bytes(data))
            require(captures[0]==captures[1], 'Record changed while reading');contents[name]=captures[0]
    operations=trace(contents[names[0]],expected)
    result=summary(contents[names[1]],expected) if names[1] in contents else None
    captured=fault(contents[names[2]],expected) if contents.get(names[2]) else None
    if names[3] in contents:
        first=contents[names[3]].splitlines()[0];row=strict_json(first)
        require(set(row)==IDENTITY_KEYS, 'Driver identity fields');identity(row,expected)
    passed=False;reason='Worker did not produce a complete result; last durable marker retained.'
    if result:
        try:
            require(names[3] in contents and captured is None, 'Missing driver log or fatal record present')
            validate_success(result,operations);passed=True;reason='Two source-bound native OpenGL texture/depth scenes passed.'
        except ValueError as error:reason=str(error)
    out=Path('D:/PS4-Java-Builds/gpu-egl-console-1.09')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    files=[]
    for name,data in contents.items():p=out/name;p.write_bytes(data);files.append(binding(p))
    receipt={'schema':1,'status':'passed_native_gpu_opengl_correctness' if passed else ('native_egl_worker_failed' if result else 'native_egl_call_incomplete'),
        'appVersion':'1.09','buildId':d['buildId'],'runId':args.run,'packageSha256':d['package']['sha256'],
        'delivery':binding(args.delivery),'files':files,'summary':result,'fault':captured,'lastTraceOperation':operations[-1],'reason':reason,
        'consoleObservationRetrieved':True,'hardwareOpenGLScenesVerified':passed,'openGLConformanceEstablished':False,
        'videoOutPresented':False,'javaIntegrated':False,'nativePlay':False,
        'cleanExitUserConfirmed':args.normal_exit_confirmed,'userReportedCrash':args.crash_confirmed,
        'scope':'Source/package-bound offscreen GL operations exercised by the two scenes; no full conformance, presentation, Java/gameplay/performance or firmware attestation.'}
    target=out/'console-receipt.json';target.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'report':str(target),'lastTraceOperation':operations[-1],'reason':reason}))
    return 0 if passed else 2


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--delivery',type=Path,default=ROOT/'artifacts/gpu-egl-delivery-1.09.json')
    p.add_argument('--host',required=True);p.add_argument('--port',type=int,default=2121);p.add_argument('--run',required=True)
    group=p.add_mutually_exclusive_group();group.add_argument('--normal-exit-confirmed',action='store_true');group.add_argument('--crash-confirmed',action='store_true')
    return collect(p.parse_args())


if __name__=='__main__':
    raise SystemExit(main())
