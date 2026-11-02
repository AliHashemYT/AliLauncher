"""Freeze the actual 0.04 boot-layer shutdown and its original receipts."""
from common import *
import shutil
out=output('java25-portcheck-004-evidence');snapshots=[]
for name in ['java25-bootstrap-support-v2.json','java25-bootstrap-link-v3.json','java25-console-smoke-build-v3.json',
    'java25-console-smoke-package-v3.json','java25-console-smoke-delivery-v3.json','minecraft263-console-collection-latest.json','java25-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
collection=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[x for x in collection['files'] if 'j25-2546679933-' in x['remote']]
assert len(logs)==4 and all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
tracePath=next(Path(x['local']['path']) for x in logs if x['remote'].endswith('trace.jsonl'))
trace=[json.loads(x) for x in tracePath.read_text(encoding='utf8').splitlines()]
assert trace[0]['buildId']=='alilauncher-java25-52b2eddf4f4f4033'
assert trace[-1]['stage']=='vm-startup-phase' and trace[-1]['value']==60
faultPath=next(Path(x['local']['path']) for x in logs if x['remote'].endswith('fault.jsonl'))
faults=[json.loads(x) for x in faultPath.read_text(encoding='utf8').splitlines()]
critical=[x for x in faults if x['kind'] in [2,3,4,5]]
assert len(critical)==1 and critical[0]['kind']==5 and critical[0]['detailBits']==1 and critical[0]['lastStage']==60
vmPath=next(Path(x['local']['path']) for x in logs if x['remote'].endswith('vm.log'))
text=vmPath.read_text(encoding='utf8');assert 'sun/nio/fs/UnixNativeDispatcher' in text and 'java/lang/UnsatisfiedLinkError' in text
report('java25-console-failure-0.04.json',dict(schema=1,status='physical_PS4_boot_layer_initialization_exit_1_before_JNI_return',
    runId='2546679933',executionMode='interpreter',archive=str(out),snapshots=snapshots,consoleLogs=logs,
    lastElapsedUs=trace[-1]['elapsedUs'],lastOperation='Threads::call_initPhase2 / System.initPhase2 / ModuleBootstrap.boot',
    criticalRecords=critical,exitCallerSymbol='permit_forbidden_function::_exit(int)',exitCode=1,
    observedJavaFailureClass='java/lang/UnsatisfiedLinkError',exactJavaExceptionMessageCaptured=False,
    bestSupportedBlocker='UnixNativeDispatcher loads nio; the linked static library registry contains no JNI_OnLoad_nio or UnixNativeDispatcher JNI methods',
    missingNioRegistrationConfirmed=True,c1ProcessStarted=False,standaloneJavaProbeExecuted=False,
    handledCpuFeatureProbeSignalIsFatal=False,watchdogEvidence=False,oomEvidence=False,stableLauncherTouched=False))
