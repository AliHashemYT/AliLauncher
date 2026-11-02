"""Preserve real0.05 JNI startup/teardown success and first probe exception."""
from common import *
import shutil
out=output('java25-portcheck-005-evidence');snapshots=[]
for name in ['java25-bootstrap-support-v3.json','java25-bootstrap-link-v4.json','java25-console-smoke-build-v4.json',
    'java25-console-smoke-package-v4.json','java25-console-smoke-delivery-v4.json','minecraft263-console-collection-latest.json','java25-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
c=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[x for x in c['files'] if 'j25-2067527315-' in x['remote']]
assert all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
def path(suffix):return next(Path(x['local']['path']) for x in logs if x['remote'].endswith(suffix))
s=json.loads(path('summary.json').read_text(encoding='utf8'))
assert s['buildId']=='alilauncher-java25-db93906ba9bb4766' and s['executionMode']=='interpreter'
assert s['vmCode']==s['destroyCode']==0 and s['vmCreated'] and s['vmDestroyed'] and s['javaInvoked']
assert s['code']==92 and s['javaPhase']==101 and not s['javaPassed'] and not s['timeout']
trace=[json.loads(x) for x in path('trace.jsonl').read_text(encoding='utf8').splitlines()]
assert trace[-1]['stage']=='shell-exit-request' and trace[-1]['value']==0
message="java.lang.UnsatisfiedLinkError: 'int sun.nio.fs.UnixNativeDispatcher.access0(long, int)'"
assert message in path('vm.log').read_text(encoding='utf8')
faults=[json.loads(x) for x in path('fault.jsonl').read_text(encoding='utf8').splitlines()]
assert not any(x['kind'] in [2,3,4,5] for x in faults)
report('java25-console-result-0.05.json',dict(schema=1,status='physical_PS4_Java25_JNI_start_destroy_passed_probe_failed_missing_NIO_access',
    runId=s['runId'],archive=str(out),snapshots=snapshots,consoleLogs=logs,
    nativeVmCreateCode=0,nativeVmDestroyCode=0,major69ProbeInvoked=True,javaVersion25GatePassed=True,
    nioModuleInitializationPassed=True,firstException=message,probeCode=92,probePhase=101,
    jniCreateReturnElapsedUs=next(x['elapsedUs'] for x in trace if x.get('stage')=='JNI-CreateJavaVM-return'),
    summaryElapsedUs=s['elapsedUs'],cleanReturnHomeUserConfirmed=True,c1ProcessStarted=False,
    fullInterpreterSmokePassed=False,c1Verified=False,allJava25Verified=False,minecraftExecuted=False,
    nativeCrashRecorded=False,timeout=False,stableLauncherTouched=False))
