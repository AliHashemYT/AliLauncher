"""Freeze0.03 hardware evidence without inventing an unrecorded fault address."""
from common import *
import shutil
out=output('java25-portcheck-003-evidence');snapshots=[]
for name in ['java25-bootstrap-support-v2.json','java25-bootstrap-link-v3.json','java25-console-smoke-build-v2.json',
    'java25-console-smoke-package-v2.json','java25-console-smoke-delivery-v2.json','minecraft263-console-collection-latest.json','java25-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
collection=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[x for x in collection['files'] if 'j25-1701321-' in x['remote']]
assert len(logs)==2 and all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
path=next(Path(x['local']['path']) for x in logs if x['remote'].endswith('trace.jsonl'))
trace=[json.loads(x) for x in path.read_text(encoding='utf8').splitlines()]
assert trace[0]['buildId']=='alilauncher-java25-e5f4593e2eef450d'
assert trace[-1]['stage']=='vm-startup-phase' and trace[-1]['value']==39
report('java25-console-failure-0.03.json',dict(schema=1,status='physical_PS4_crash_after_core_Java_class_initialization_no_fault_address',
    runId='1701321',archive=str(out),snapshots=snapshots,consoleLogs=logs,lastElapsedUs=trace[-1]['elapsedUs'],
    lastCompletedOperation='set_init_completed()',coreClassInitializationCompleted=True,heapAndInterpreterSetupCompleted=True,
    jdkCanonicalizerPreflightPassed=True,nativeLibcResolverReached=False,
    canonicalizerCaveat='626/627 only: module resolution did not reach the native export; genuine upstream JDK fallback produced the name',
    faultAddressKnown=False,hotspotFatalLogPresent=False,vmCreationReturned=False,
    standaloneJavaProbeExecuted=False,c1MethodVerified=False,exactCrashCauseKnown=False,
    crashReportedByUser=True,watchdogEvidence=False,oomEvidence=False,stableLauncherTouched=False))
