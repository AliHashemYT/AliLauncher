"""Read only exact project GPU1.07 trace/summary files and classify honest evidence."""
import argparse,hashlib,importlib.util,json,re,time
from datetime import datetime,timezone
from ftplib import FTP
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('gpu_record_v100',ROOT/'native/gpu/record-console.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
PACKAGE_SHA = '855a53883f36f748ddf7e08960e01b2a901e1cd159172615dc667720c7f4de73'
PACKAGE_BYTES = 152698880
REPORT_SHA = 'c3a0309adae0d9d575dc412abc4c7ec0ee7c2e61e2aa74b49b952d037d558b31'
BUILD_ID = '77f79281-02c9-4e42-bc49-ceae850e8119'
DRIVER_SHA='a1efd4bb90209e460e6f678a425b99ee0b1539accf8915d4e6f8b093f36c4f55'
REMOTE='/data/ps4java/gpu-probe'
MAX_BYTES=2*1024*1024
SUMMARY_EXTRA={'schema','status','appVersion','buildId','runId','driverArchiveSha256','mainStackQueryCode','mainStackBytes','requestedStackBytes','stackQueryCode','measuredStackBytes','workerCreated','workerJoined'}
GPU_KEYS=base.RETURN_KEYS-{'schema','status','targetFirmware'}
OPS={'main-entered','worker-attributes-init','worker-stack-request','worker-created','worker-attributes-destroy','worker-entered','worker-stack-query','before-probe','after-probe','worker-joined','worker-not-joined','shell-exit-request','probe-entered','before-cleanup','fault-capture-install','defer-register-debug','driver-log-configured','before-sceGnmFlushGarlic','after-sceGnmFlushGarlic','before-sceGnmSubmitCommandBuffers','after-sceGnmSubmitCommandBuffers','before-gnm-module-load','after-gnm-module-load','gnm-module-start','resolve-sceGnmFlushGarlic','resolve-sceGnmSubmitCommandBuffers','validate-sceGnmFlushGarlic-address','validate-sceGnmSubmitCommandBuffers-address','system-service-init','shell-exit-unavailable','shell-exit-returned','before-gnm-module-list','after-gnm-module-list','gnm-module-list-count','gnm-module-list-canaries','gnm-module-candidate','gnm-module-pair-found','gnm-module-info','gnm-module-info-validation','gnm-module-entry-containment','gnm-module-pair-ambiguous','gnm-sandbox-word-validation','before-gnm-sandbox-load','after-gnm-sandbox-load','gnm-sandbox-module-start','resolve-sceGnmAreSubmitsAllowed','validate-sceGnmAreSubmitsAllowed-address','before-sceGnmAreSubmitsAllowed','after-sceGnmAreSubmitsAllowed'}
for call in ['vkCreateInstance','vkEnumeratePhysicalDevices-count','vkEnumeratePhysicalDevices-list','vkGetPhysicalDeviceProperties','vkEnumerateDeviceExtensions-count','vkEnumerateDeviceExtensions-list','vkCreateDevice','vkCreateImage','vkCreateGraphicsPipelines','vkQueueSubmit','vkWaitForFences','vkMapMemory-readback']:
    OPS.update({'before-'+call,'after-'+call})
def require(ok,msg):
    if not ok:raise ValueError(msg)
def number(value,low,high):return type(value) is int and low<=value<=high
def identity(record,run):
    for key,expected in {'schema':2,'appVersion':'1.07','buildId':BUILD_ID,'runId':run,'driverArchiveSha256':DRIVER_SHA}.items():base.equal(record.get(key),expected,'GPU1.07 identity '+key)
def trace(data,run):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,'Trace size')
    lines=data.splitlines();require(2<=len(lines)<=4096,'Trace line count')
    rows=[base.strict_json(row) for row in lines]
    identity(rows[0],run);require(set(rows[0])=={'schema','appVersion','buildId','runId','driverArchiveSha256'},'Trace identity fields')
    operations=[]
    for row in rows[1:]:
        if set(row)=={'operation','stage','code'}:
            require(type(row['operation']) is str and row['operation'] in OPS,'Unknown trace operation')
            require(number(row['stage'],0,6) and number(row['code'],-2**31,2**31-1),'Trace native code/stage types')
            operations.append(row)
        elif set(row)=={'requestedStackBytes','measuredStackBytes'}:
            base.equal(row['requestedStackBytes'],8388608,'Requested worker stack')
            require(number(row['measuredStackBytes'],0,2**40),'Measured worker stack type')
        elif set(row)=={'intrusiveDebugFlagsMask'}:
            require(number(row['intrusiveDebugFlagsMask'],0,63),'Debug flags mask')
        elif set(row)=={'mainStackQueryCode','mainStackBytes'}:
            require(number(row['mainStackQueryCode'],-2**31,2**31-1) and number(row['mainStackBytes'],0,2**40),'Main stack fields')
        else:raise ValueError('Unknown trace row')
    require(operations and operations[0]['operation']=='main-entered','Missing main entry trace')
    require(sum(x['operation']=='main-entered' for x in operations)==1,'Repeated main entry')
    return rows,operations
def summary(data,run):
    row=base.strict_json(data);identity(row,run)
    require(set(row)==SUMMARY_EXTRA|GPU_KEYS,'Summary fields')
    base.equal(row['status'],'gpu_worker_returned','Summary status')
    for name in ['workerCreated','workerJoined']:require(type(row[name]) is bool,'Worker boolean '+name)
    for name in ['mainStackQueryCode','stackQueryCode']:require(number(row[name],-2**31,2**31-1),'Stack code '+name)
    for name in ['mainStackBytes','requestedStackBytes','measuredStackBytes']:require(number(row[name],0,2**40),'Stack bytes '+name)
    base.equal(row['requestedStackBytes'],8388608,'Configured worker stack changed')
    gpu={name:row[name] for name in GPU_KEYS}
    gpu.update(schema=1,status='native_gpu_probe_returned',targetFirmware=base.FIRMWARE_LABEL)
    base.validate_record_shape(gpu)
    success=False;reason=''
    try:
        base.equal(row['workerCreated'],True,'Native worker was not created')
        base.equal(row['workerJoined'],True,'Native worker was not joined')
        base.equal(row['stackQueryCode'],0,'Worker stack query failed')
        require(row['measuredStackBytes']>=8388608,'Worker stack smaller than requested')
        base.validate_success(gpu);success=True
    except ValueError as error:reason=str(error)
    return row,success,reason
def fault(data,run):
    row=base.strict_json(data)
    require(set(row)=={'schema','appVersion','buildId','runId','signal','contextCode','mainAddress','pc','sp','fp','faultAddress','recoveryAttempted'},'Fault fields')
    for key,expected in {'schema':1,'appVersion':'1.07','buildId':BUILD_ID,'runId':run,'recoveryAttempted':False}.items():base.equal(row[key],expected,'Fault identity '+key)
    require(type(row['signal']) is int and row['signal'] in [4,6,8,10,11,12],'Native fatal signal')
    require(type(row['contextCode']) is int and row['contextCode'] in [0,22,71],'Native context decoder code')
    for key in ['mainAddress','pc','sp','fp','faultAddress']:
        require(type(row[key]) is str and re.fullmatch(r'0x[0-9a-f]{16}',row[key]),'Fault address '+key)
    require(int(row['mainAddress'],16)>=16384,'Missing executable anchor')
    if row['contextCode']==0:require(int(row['pc'],16)>=16384 and int(row['sp'],16)>=16384,'Invalid decoded context address')
    return row
def delivery(path):
    d=base.read(path)
    require(d.get('transferVerified') is True and d.get('appVersion')=='1.07','GPU1.07 delivery not verified')
    require(d.get('remotePackage')=='/data/pkg/PS4-Java-GPU-Probe-1.07.pkg','Wrong uploaded package')
    for key in ['package','packageReport','preservationIndex','packageReadback']:base.verify_binding(d[key])
    base.equal(d['package']['sha256'],PACKAGE_SHA,'GPU1.07 package SHA');base.equal(d['package']['bytes'],PACKAGE_BYTES,'GPU1.07 package bytes')
    base.equal(d['packageReadback']['sha256'],PACKAGE_SHA,'GPU1.07 readback SHA');base.equal(d['packageReadback']['bytes'],PACKAGE_BYTES,'GPU1.07 readback bytes')
    base.equal(d['packageReport']['sha256'],REPORT_SHA,'GPU1.07 package report')
    index=base.read(d['preservationIndex']['path']);frozen={}
    for row in index['files']:
        base.verify_binding({'path':row['preservedPath'],'bytes':row['bytes'],'sha256':row['sha256']})
        require(row['originalPath'] not in frozen,'Duplicate preserved original');frozen[row['originalPath']]=row
    report=base.read(d['packageReport']['path'])
    require(report['buildId']==BUILD_ID and report['driverArchive']['sha256']==DRIVER_SHA,'Wrong build/driver')
    for row in report['inputs']:
        copy=frozen.get(row['path']);require(copy is not None and copy['sha256']==row['sha256'] and copy['bytes']==row['bytes'],'Missing frozen GPU input')
    return d
def collect(args):
    require(re.fullmatch(r'[0-9]{1,20}',args.run),'Exact numeric run ID required')
    d=delivery(args.delivery);names=['v107-'+args.run+'-trace.jsonl','v107-'+args.run+'-summary.json','v107-'+args.run+'-fault.json','v107-'+args.run+'-driver.log']
    prior={r['name'] for k in ['beforeInventory','afterUploadInventory'] for r in d[k]['files']}
    require(not set(names)&prior,'Selected run was present at upload')
    contents={}
    with FTP(timeout=15) as f:
        f.connect(args.host,args.port);f.login();f.cwd(REMOTE)
        seen={Path(x).name for x in f.nlst()};require(names[0] in seen,'Exact trace does not exist')
        for name in names:
            if name not in seen:continue
            captures=[]
            for attempt in range(2):
                data=bytearray();deadline=time.monotonic()+30
                def append(part):
                    require(len(data)+len(part)<=MAX_BYTES and time.monotonic()<deadline,'Read exceeds bounds');data.extend(part)
                f.retrbinary('RETR '+REMOTE+'/'+name,append,blocksize=4096);captures.append(bytes(data))
            require(captures[0]==captures[1],'GPU file changed during collection');contents[name]=captures[0]
    rows,operations=trace(contents[names[0]],args.run);completed=None;passed=False;reason='No completed worker summary; last durable marker recorded.'
    if names[1] in contents:
        completed,passed,reason=summary(contents[names[1]],args.run)
        if passed:
            require(operations[-1]['operation']=='shell-exit-request' and operations[-1]['code']==0,'Missing clean exit request')
            require(any(x['operation']=='after-probe' and x['code']==0 for x in operations),'Missing completed probe trace')
    captured_fault=None
    if names[2] in contents and contents[names[2]]:
        captured_fault=fault(contents[names[2]],args.run)
    out=Path('D:/PS4-Java-Builds/gpu-console-1.07')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    files=[]
    for name,data in contents.items():p=out/name;p.write_bytes(data);files.append(base.binding(p))
    receipt={'schema':1,'appVersion':'1.07','buildId':BUILD_ID,'runId':args.run,'status':'passed_native_gpu_draw_readback' if passed else ('gpu_worker_failed' if completed else 'gpu_startup_or_call_incomplete'),
      'packageSha256':PACKAGE_SHA,'delivery':base.binding(args.delivery),'files':files,'lastTraceOperation':operations[-1],'summary':completed,'fault':captured_fault,'reason':reason,
      'consoleObservationRetrieved':True,'hardwareDrawVerified':passed,'videoOutPresented':False,'openGL32Verified':False,'nativePlay':False,
      'cleanExitUserConfirmed':args.normal_exit_confirmed,'userReportedCrash':args.crash_confirmed,
      'scope':'Exact build/run/source-bound FTP observations. User target firmware remains unattested; offscreen GPU result does not prove OpenGL, presentation, Java or gameplay.'}
    target=out/'console-receipt.json';target.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'lastTraceOperation':operations[-1],'report':str(target),'reason':reason,'fault':captured_fault}))
    return 0 if passed else 2
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--delivery',type=Path,default=ROOT/'artifacts/gpu-trace-delivery-1.07.json');p.add_argument('--host',required=True);p.add_argument('--port',type=int,default=2121);p.add_argument('--run',required=True)
    g=p.add_mutually_exclusive_group();g.add_argument('--normal-exit-confirmed',action='store_true');g.add_argument('--crash-confirmed',action='store_true')
    return collect(p.parse_args())
if __name__=='__main__':raise SystemExit(main())
