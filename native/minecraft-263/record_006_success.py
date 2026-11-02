"""Freeze the first physical Java25 interpreter/C1 tested-subset milestone."""
from common import *
import shutil
out=output('java25-portcheck-006-evidence');snapshots=[]
for name in ['java25-bootstrap-support-v4.json','java25-bootstrap-link-v5.json','java25-console-smoke-build-v5.json',
    'java25-console-smoke-package-v5.json','java25-console-smoke-delivery-v5.json','minecraft263-console-collection-latest.json','java25-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
results=json.loads((out/'java25-console-results-latest.json').read_text(encoding='utf8'))
assert results['physicalJava25InterpreterPassed'] and results['physicalC1Passed'] and results['physicalJava25Passed']
build=json.loads((out/'java25-console-smoke-build-v5.json').read_text(encoding='utf8'))
assert build['buildId']=='alilauncher-java25-6a435f0d906e42c6'
rows=[]
for r in results['runs']:
    assert r['verified'] and not r.get('criticalFaultRecords')
    s=json.loads(Path(r['summary']['path']).read_text(encoding='utf8'))
    assert s['vmCode']==s['destroyCode']==s['code']==0 and s['javaPhase']==105
    assert s['compiledStatus']==(31 if s['executionMode']=='c1' else 1) and s['checksum']==620003808096
    rows.append(dict(runId=s['runId'],mode=s['executionMode'],elapsedUs=s['elapsedUs'],compiledMethodFlags=s['compiledStatus'],evidence=r))
collection=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
ids={x['runId'] for x in rows};logs=[x for x in collection['files'] if any('j25-'+i+'-' in x['remote'] for i in ids)]
assert all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
report('java25-console-success-0.06.json',dict(schema=1,status='physical_PS4_Java25_JNI_interpreter_C1_selected_tests_passed',
    buildId=build['buildId'],firmware='11.00',consoleModel='base PS4 (user reported)',archive=str(out),snapshots=snapshots,
    runs=rows,consoleLogs=logs,cleanReturnHomeUserConfirmed=True,
    verified=['major69 Java class execution','actual Java25 version','JNI startup and DestroyJavaVM',
        'ScopedValue','SequencedCollection','arithmetic checksum','installed active level1 C1 nmethod in C1 process',
        'platform worker thread','ArithmeticException','16MiB live-data GC','NIO image attributes/read access/directory iteration',
        'missing-file result','Java PrintStream capture','fresh-process native handoff'],
    diagnosticMaxHeapMiB=64,java17VmObjectsReused=0,allJava25CompatibilityProven=False,
    virtualThreadsVerified=False,java25TlsVerified=False,completeNativeCanonicalizationProven=False,
    minecraftExecuted=False,sdlExecuted=False,videoOutPresented=False,minecraftPerformanceMeasured=False,
    worldsTouched=False,accountStorageRead=False,stableLauncherReplaced=False))
