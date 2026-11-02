"""Negative-only shape/identity checks; no invented hardware draw is accepted."""
import copy,importlib.util,json
from pathlib import Path
HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('gpu_v107_record',HERE/'record.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
run='1';head={'schema':2,'appVersion':'1.07','buildId':m.BUILD_ID,'runId':run,'driverArchiveSha256':m.DRIVER_SHA}
def encoded(value):return json.dumps(value,separators=(',',':')).encode()
data=encoded(head)+b'\n'+encoded({'operation':'main-entered','stage':0,'code':0})+b'\n'
checks=0
rows,ops=m.trace(data,run);assert ops[-1]['operation']=='main-entered';checks+=1
def rejected(function,*args):
    global checks
    try:function(*args)
    except (ValueError,KeyError,TypeError):checks+=1;return
    raise AssertionError('Malformed GPU record was accepted')
for key in head:
    for value in [None,False,{},2.0]:
        altered=copy.deepcopy(head);altered[key]=value
        rejected(m.trace,encoded(altered)+b'\n'+data.splitlines()[1]+b'\n',run)
for row in [{'operation':'unknown','stage':0,'code':0},{'operation':'main-entered','stage':True,'code':0},{'operation':'main-entered','stage':0,'code':False},{'requestedStackBytes':8388608.0,'measuredStackBytes':8388608}]:
    rejected(m.trace,encoded(head)+b'\n'+encoded(row)+b'\n',run)
rejected(m.trace,b'{"schema":2,"schema":2}\n{}\n',run)
rejected(m.trace,b'{}\n'+b'x'*m.MAX_BYTES,run)
rejected(m.trace,data+data.splitlines()[1]+b'\n',run)
failed={**head,'status':'gpu_worker_returned','code':38,'stage':0,'mainStackQueryCode':0,'mainStackBytes':65536,
    'requestedStackBytes':8388608,'stackQueryCode':0,'measuredStackBytes':8388608,'workerCreated':True,'workerJoined':True,
    'nativeBuild':False,'deviceSelected':False,'softwareRejected':False,'deviceName':'','vendorId':0,'deviceId':0,'apiVersion':0,
    'zinkExtensionMask':0,'drawSubmitted':False,'drawCompleted':False,'readbackVerified':False,'cleanupComplete':False,
    'sampledRgba':[0,0,0,0],'videoOutPresented':False,'openGL32Verified':False,'nativePlay':False}
row,passed,reason=m.summary(encoded(failed),run);assert passed is False;checks+=1
for key,value in failed.items():
    if type(value) is bool:bad=1
    elif type(value) is int:bad=float(value)
    else:continue
    altered=copy.deepcopy(failed);altered[key]=bad;rejected(m.summary,encoded(altered),run)
for key in ['nativePlay','videoOutPresented','openGL32Verified']:
    altered=copy.deepcopy(failed);altered[key]=True;rejected(m.summary,encoded(altered),run)
for key in ['buildId','driverArchiveSha256','appVersion','runId']:
    altered=copy.deepcopy(failed);altered[key]='wrong';rejected(m.summary,encoded(altered),run)
altered=copy.deepcopy(failed);altered['sampledRgba']=[0,0,0,True];rejected(m.summary,encoded(altered),run)
captured={'schema':1,'appVersion':'1.07','buildId':m.BUILD_ID,'runId':run,'signal':11,'contextCode':0,'mainAddress':'0x0000000000010000','pc':'0x0000000000010234','sp':'0x0000000000040000','fp':'0x0000000000040100','faultAddress':'0x00000000dead0000','recoveryAttempted':False}
m.fault(encoded(captured),run);checks+=1
for key,bad in [('signal',True),('signal',99),('contextCode',0.0),('recoveryAttempted',True),('buildId','wrong'),('pc','not-a-pointer'),('sp','0x0000000000000000'),('mainAddress','0x0000000000000000')]:
    altered=copy.deepcopy(captured);altered[key]=bad;rejected(m.fault,encoded(altered),run)
report={'schema':1,'status':'passed_negative_only_gpu_v107_schema','checks':checks,'hardwarePositiveAccepted':False,
    'consoleTested':False,'realFtpUsed':False,'validator':m.base.binding(HERE/'record.py'),'inputs':[m.base.binding(__file__),m.base.binding(HERE/'record.py'),m.base.binding(m.ROOT/'native/gpu/record-console.py')],
    'scope':'Synthetic startup/failure shapes and rejected mutations only; no GPU hardware result.'}
p=m.ROOT/'artifacts/gpu-trace-receipt-reference-1.07.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':checks,'report':str(p)}))
