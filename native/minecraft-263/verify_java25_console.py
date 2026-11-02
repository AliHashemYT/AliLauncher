"""Bind physical Java25 results to the exact build; synthetic tests stay labeled."""
from common import *
import copy,sys

def verify_java_output(text):
    assert len(text.encode('utf8'))<=1024*1024,'Java console log exceeds bound'
    assert 'ALI25_JAVA_STDERR_READY NIO_SIZE=25419480' in text,'Actual Java NIO/output marker missing'
def verify(summary,trace,build):
    assert summary['buildId']==build['buildId']
    mode=summary['executionMode'];assert mode in ['interpreter','c1']
    for key in ['code','vmCode','destroyCode']:assert summary[key]==0,key
    for key in ['javaInvoked','javaPassed','vmCreated','vmDestroyed']:assert summary[key] is True,key
    assert summary['timeout'] is False
    expected=31 if mode=='c1' else 1
    assert summary['javaPhase']==105 and summary['compiledStatus']==expected
    assert summary['checksum']==620003808096 and summary['stackBytes']>=8*1024*1024
    assert summary['imageSha256']==build['image']['sha256'] and summary['jarSha256']==build['jar']['sha256']
    assert summary['minecraftExecuted'] is False and summary['sdlExecuted'] is False
    canonical=summary['canonicalizer']
    assert canonical['nativeErrnoAvailable'] is False
    assert trace[0]['buildId']==build['buildId'] and trace[0]['runId']==summary['runId']
    rows=[x for x in trace if 'stage' in x]
    def index(stage,value,start=0):
        return next(i for i in range(start,len(rows)) if rows[i]['stage']==stage and rows[i]['value']==value)
    cursor=0
    for stage,value in [('execution-mode',1 if mode=='c1' else 0),('hash-java25-image',0),('hash-major69-probe',0),('register-java25-JNI',0),
        ('configure-java25',0),('canonicalize-runtime-image',0),('canonicalize-probe-jar',0),('JNI-CreateJavaVM-begin',0),('JNI-CreateJavaVM-return',0),
        ('java25-probe-begin',0),('java-phase',101),('java-phase',102),('compiled-method-flags',expected),
        ('java-phase',103),('java-phase',104),('java-phase',105),('java25-probe-return',0),
        ('DestroyJavaVM-begin',0),('DestroyJavaVM-return',0),('worker-join',0),
        ('shell-exit-request' if mode=='c1' else 'next-C1-process-request',0)]:cursor=index(stage,value,cursor)+1
    assert not any(x['stage']=='shell-exit-returned' and x['value']!=0 for x in rows)
    elapsed=[x['elapsedUs'] for x in rows];assert elapsed==sorted(elapsed)
if '--selftest' in sys.argv:
    # Supplied data exercises the parser only. Never published as console output.
    build=dict(buildId='synthetic-validator-only',image=dict(sha256='a'*64),jar=dict(sha256='b'*64))
    summary=dict(buildId=build['buildId'],runId='test',executionMode='c1',code=0,vmCode=0,destroyCode=0,timeout=False,
        javaInvoked=True,javaPassed=True,vmCreated=True,vmDestroyed=True,javaPhase=105,compiledStatus=31,
        checksum=620003808096,stackBytes=8388608,imageSha256='a'*64,jarSha256='b'*64,minecraftExecuted=False,sdlExecuted=False,
        canonicalizer=dict(resolveCode=0,adapterCode=0,nativeSucceeded=1,nativeErrnoAvailable=False))
    stages=[('execution-mode',1),('hash-java25-image',0),('hash-major69-probe',0),('register-java25-JNI',0),('configure-java25',0),
        ('canonicalize-runtime-image',0),('canonicalize-probe-jar',0),('JNI-CreateJavaVM-begin',0),('JNI-CreateJavaVM-return',0),('java25-probe-begin',0),('java-phase',101),('java-phase',102),
        ('compiled-method-flags',31),('java-phase',103),('java-phase',104),('java-phase',105),('java25-probe-return',0),('DestroyJavaVM-begin',0),('DestroyJavaVM-return',0),('worker-join',0),('shell-exit-request',0)]
    trace=[dict(buildId=build['buildId'],runId='test')]+[dict(stage=s,value=v,elapsedUs=i) for i,(s,v) in enumerate(stages)]
    verify(summary,trace,build);rejected=[]
    for key,value in [('buildId','stale'),('compiledStatus',1),('javaPassed',False),('vmCode',-1),('checksum',0),('imageSha256','c'*64),('timeout',True),('vmDestroyed',False)]:
        bad=copy.deepcopy(summary);bad[key]=value
        try:verify(bad,trace,build)
        except (AssertionError,StopIteration):rejected.append(key)
        else:raise AssertionError('Malformed evidence accepted: '+key)
    try:verify(summary,trace[:-1],build)
    except (AssertionError,StopIteration):rejected.append('missing-real-shutdown')
    else:raise AssertionError('Incomplete trace accepted')
    try:verify(summary,[row for row in trace if row.get('stage')!='canonicalize-runtime-image'],build)
    except (AssertionError,StopIteration):rejected.append('missing-canonicalization')
    else:raise AssertionError('Canonicalization gate absent but accepted')
    interp=copy.deepcopy(summary);interp['executionMode']='interpreter';interp['compiledStatus']=1
    ti=copy.deepcopy(trace)
    for x in ti:
        if x.get('stage')=='execution-mode':x['value']=0
        if x.get('stage')=='compiled-method-flags':x['value']=1
        if x.get('stage')=='shell-exit-request':x['stage']='next-C1-process-request'
    verify(interp,ti,build)
    verify_java_output('ALI25_JAVA_STDERR_READY NIO_SIZE=25419480\n')
    for value in ['', 'ALI25_JAVA_STDERR_READY NIO_SIZE=0\n']:
        try:verify_java_output(value)
        except AssertionError:rejected.append('missing-or-invalid-Java-NIO-output')
        else:raise AssertionError('Missing actual Java output accepted')
    try:verify(interp,trace,build)
    except (AssertionError,StopIteration):rejected.append('interpreter-mislabeled-as-C1')
    else:raise AssertionError('Mode mismatch accepted')
    report('java25-console-validator-reference-v5.json',dict(schema=1,status='PC_synthetic_parser_checks_only',
        rejectedCases=rejected,physicalConsoleDataUsed=False,java25Executed=False,source=bind(__file__)))
else:
    collectionPath=ROOT/'artifacts/minecraft263-console-collection-latest.json';collection=json.loads(collectionPath.read_text(encoding='utf8'))
    build=json.loads((ROOT/'artifacts/java25-console-smoke-build-v5.json').read_text(encoding='utf8'));runs=[]
    for row in collection['files']:
        p=Path(row['local']['path'])
        if not p.name.startswith('j25-') or not p.name.endswith('-summary.json'):continue
        assert row['stable'] and bind(p)==row['local']
        summary=json.loads(p.read_text(encoding='utf8'))
        if summary['buildId']!=build['buildId']:continue
        tracePath=p.with_name(p.name.replace('-summary.json','-trace.jsonl'))
        trace=[json.loads(x) for x in tracePath.read_text(encoding='utf8').splitlines() if x]
        result=dict(summary=bind(p),trace=bind(tracePath),runId=summary['runId'],executionMode=summary.get('executionMode'),verified=False)
        try:
            verify(summary,trace,build)
            outputPath=p.with_name(p.name.replace('-summary.json','-java.log'))
            outputRow=next(x for x in collection['files'] if Path(x['local']['path'])==outputPath)
            assert outputRow['stable'] and bind(outputPath)==outputRow['local']
            verify_java_output(outputPath.read_text(encoding='utf8'))
            result.update(verified=True,actualJavaOutput=bind(outputPath),nioImageAttributesVerified=True)
        except (AssertionError,StopIteration,KeyError) as e:result['failure']='Evidence gate not passed: '+str(e)
        runs.append(result)
    # A fatal VM can stop before the summary. Preserve and classify that run,
    # rather than reporting the absence of a summary as absence of a test.
    for row in collection['files']:
        p=Path(row['local']['path'])
        if not p.name.startswith('j25-') or not p.name.endswith('-trace.jsonl'):continue
        assert row['stable'] and bind(p)==row['local']
        trace=[json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x]
        if not trace or trace[0].get('buildId')!=build['buildId']:continue
        runId=trace[0]['runId'];existing=next((x for x in runs if x['runId']==runId),None)
        fatal=p.with_name(p.name.replace('-trace.jsonl','-hs-error.log'))
        timeout=p.with_name(p.name.replace('-trace.jsonl','-timeout.json'))
        if existing is None:
            existing=dict(runId=runId,trace=bind(p),verified=False,failure='No completion summary; execution incomplete or failed')
            runs.append(existing)
        if fatal.is_file() and fatal.stat().st_size:
            text=fatal.read_text(encoding='utf8',errors='replace');lines=[x for x in text.splitlines() if x.startswith('#  ')][:5]
            existing.update(verified=False,failure='HotSpot fatal error',fatal=bind(fatal),fatalHeader=lines)
        if timeout.is_file():existing.update(verified=False,failure='Bounded test timed out',timeout=bind(timeout))
        fault=p.with_name(p.name.replace('-trace.jsonl','-fault.jsonl'))
        if fault.is_file() and fault.stat().st_size:
            records=[json.loads(x) for x in fault.read_text(encoding='utf8').splitlines() if x]
            existing['faultObservation']=bind(fault);existing['criticalFaultRecords']=[x for x in records if x['kind'] in [2,3,4,5]]
            if existing['criticalFaultRecords']:existing.update(verified=False,failure='Unrecognized fatal signal or explicit abort/exit recorded')
        if not existing.get('executionMode'):
            mode=next((x['value'] for x in trace if x.get('stage')=='execution-mode'),None)
            existing['executionMode']='c1' if mode==1 else 'interpreter' if mode==0 else 'unknown'
    report('java25-console-results-latest.json',dict(schema=1,status='physical_results_reviewed' if runs else 'no_matching_physical_summary',
        build=bind(ROOT/'artifacts/java25-console-smoke-build-v5.json'),collection=bind(collectionPath),runs=runs,
        physicalJava25InterpreterPassed=any(r['verified'] and r['executionMode']=='interpreter' for r in runs),
        physicalC1Passed=any(r['verified'] and r['executionMode']=='c1' for r in runs),
        physicalJava25Passed=all(any(r['verified'] and r['executionMode']==mode for r in runs) for mode in ['interpreter','c1']),
        processReturnedHomeMustBeConfirmedByUser=True,completeNativeCanonicalizationProven=False,minecraftExecuted=False))
