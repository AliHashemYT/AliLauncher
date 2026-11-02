"""Strict combined evidence gates. Synthetic fixtures never count as PS4 runs."""
from common import *
import copy,sys

JAVA_MARKERS=['ALI25_JAVA_STDERR_READY NIO_SIZE=25419480',
    'LWJGL343_JNI_REFERENCE_OK java=25 native_JNI=1 ffi=30800 native_callback=1 call_plan=1 memory_roundtrips=1000']
def verify(j,jt,s,st,output,faults,b):
    assert j['appVersion']==s['appVersion']=='0.12'
    assert j['buildId']==s['buildId']==b['buildId']
    assert s['parentRunId']==j['runId']
    assert jt[0]['runId']==j['runId'] and st[0]['runId']==s['runId'] and st[0]['parentRunId']==j['runId']
    assert jt[0]['buildId']==st[0]['buildId']==b['buildId']
    assert j['executionMode']=='c1' and not j['timeout'] and not j['minecraftExecuted']
    for key in ['code','vmCode','destroyCode']:assert j[key]==0,key
    for key in ['javaInvoked','javaPassed','vmCreated','vmDestroyed','lwjglInvoked','lwjglPassed','sdlInitializationPassed']:assert j[key] is True,key
    assert j['javaPhase']==105 and j['compiledStatus']==31 and j['checksum']==620003808096
    assert j['lwjglPhase']==307 and j['stackBytes']>=8388608 and 12000000<=j['elapsedUs']<185000000
    assert j['imageSha256']==b['image']['sha256'] and j['jarSha256']==b['jar']['sha256']
    rows=[x for x in jt if 'stage' in x];cursor=0
    stages=[('execution-mode',1),('hash-java25-image',0),('hash-major69-probe',0)]
    stages += [(f'hash-LWJGL-library-{i}',0) for i in range(len(b['jars']))]
    stages += [('register-java25-JNI',0),('configure-java25',0),('canonicalize-runtime-image',0),('canonicalize-probe-jar',0),
        ('JNI-CreateJavaVM-begin',0),('JNI-CreateJavaVM-return',0),('java25-probe-begin',0),('java-phase',101),('java-phase',102),
        ('compiled-method-flags',31),('java-phase',103),('java-phase',104),('java-phase',105),('java25-probe-return',0),
        ('register-LWJGL-probe-natives',0),('java25-LWJGL-begin',0),('java25-LWJGL-return',0),('DestroyJavaVM-begin',0),('DestroyJavaVM-return',0),('worker-join',0),('shell-exit-request',0)]
    for stage,value in stages:
        cursor=next(i for i in range(cursor,len(rows)) if rows[i]['stage']==stage and rows[i]['value']==value)+1
    assert not any('timeout' in x['stage'] or x['stage']=='shell-exit-returned' for x in rows)
    times=[x['elapsedUs'] for x in rows];assert times==sorted(times)
    assert len(output.encode('utf8'))<=1048576
    for marker in JAVA_MARKERS:assert marker in output,marker
    assert 'ALI25_LWJGL_UNSAFE_GPU_CLEANUP_DEFERRED' not in output
    assert not [x for x in faults if x['kind'] in [2,3,4,5]],'fatal signal/abort/exit'
    assert s['code']==0 and s['stage']==5 and s['nativeGraphicsCleanup']==1
    assert s['width']==1280 and s['height']==720 and s['vendor']==0x1002
    assert s['presented']>=4 and 12000000<=s['elapsedUs']<180000000
    assert s['java25Executed'] is True and s['minecraftExecuted'] is False
    assert s['drawOwner']=='native-helper-on-LWJGL-created-window'
    v=s['video'];assert v['width']==1280 and v['height']==720 and v['pitch']>=1280 and 2<=v['buffers']<=8
    assert v['submitted']==v['acknowledged']==s['presented']
    assert v['lastSubmitted']==v['lastAcknowledged'] and v['lastSubmitted']>0
    assert v['registered']>=1 and v['opened']==v['closed'] and v['opened']>=1
    for key in ['pending','errors','lastCode','registrationFailures']:assert v[key]==0,key
    for phase in range(302,308):
        assert any(x.get('stage')=='java25-lwjgl-phase' and x['value']==phase and x['code']==0 for x in st),phase
    for name in ['embedded-GNM-entrypoints','LWJGL-owned-SDL-window','before-native-present-loop']:
        assert any(x.get('stage')==name and x['code']==0 for x in st),name
    for n in range(5):assert any(x.get('stage')=='embedded-environment' and x['value']==n and x['code']==0 for x in st),n
    assert not any(x.get('stage')=='SDL-Vulkan-probe-failed' for x in st)

def selftest():
    b=dict(buildId='synthetic-parser-only',jars=[{},{},{}],image=dict(sha256='a'*64),jar=dict(sha256='b'*64))
    j=dict(appVersion='0.12',buildId=b['buildId'],runId='J',executionMode='c1',code=0,vmCode=0,destroyCode=0,timeout=False,minecraftExecuted=False,
        javaInvoked=True,javaPassed=True,vmCreated=True,vmDestroyed=True,lwjglInvoked=True,lwjglPassed=True,sdlInitializationPassed=True,
        javaPhase=105,compiledStatus=31,checksum=620003808096,lwjglPhase=307,stackBytes=8388608,elapsedUs=15000000,imageSha256='a'*64,jarSha256='b'*64)
    stages=[('execution-mode',1),('hash-java25-image',0),('hash-major69-probe',0)]+[(f'hash-LWJGL-library-{i}',0) for i in range(3)]
    stages += [('register-java25-JNI',0),('configure-java25',0),('canonicalize-runtime-image',0),('canonicalize-probe-jar',0),('JNI-CreateJavaVM-begin',0),('JNI-CreateJavaVM-return',0),
        ('java25-probe-begin',0),('java-phase',101),('java-phase',102),('compiled-method-flags',31),('java-phase',103),('java-phase',104),('java-phase',105),('java25-probe-return',0),
        ('register-LWJGL-probe-natives',0),('java25-LWJGL-begin',0),('java25-LWJGL-return',0),('DestroyJavaVM-begin',0),('DestroyJavaVM-return',0),('worker-join',0),('shell-exit-request',0)]
    jt=[dict(buildId=b['buildId'],runId='J')]+[dict(stage=n,value=v,elapsedUs=i) for i,(n,v) in enumerate(stages)]
    s=dict(appVersion='0.12',buildId=b['buildId'],runId='S',parentRunId='J',code=0,stage=5,nativeGraphicsCleanup=1,width=1280,height=720,vendor=0x1002,
        presented=8,elapsedUs=13000000,java25Executed=True,minecraftExecuted=False,drawOwner='native-helper-on-LWJGL-created-window',
        video=dict(width=1280,height=720,pitch=1280,buffers=3,submitted=8,acknowledged=8,lastSubmitted=8,lastAcknowledged=8,registered=1,
            opened=1,closed=1,pending=0,errors=0,lastCode=0,registrationFailures=0))
    st=[dict(buildId=b['buildId'],runId='S',parentRunId='J')]+[dict(stage='java25-lwjgl-phase',value=i,code=0) for i in range(302,308)]
    st += [dict(stage=n,code=0) for n in ['embedded-GNM-entrypoints','LWJGL-owned-SDL-window','before-native-present-loop']]
    st += [dict(stage='embedded-environment',value=i,code=0) for i in range(5)]
    args=[j,jt,s,st,'\n'.join(JAVA_MARKERS),[],b];verify(*args);rejected=[]
    def reject(name,mutate):
        a=copy.deepcopy(args);mutate(a)
        try:verify(*a)
        except (AssertionError,KeyError,ValueError,StopIteration):rejected.append(name)
        else:raise AssertionError('Malformed evidence accepted: '+name)
    for key,val in [('buildId','stale'),('lwjglPassed',False),('compiledStatus',1),('lwjglPhase',305),('vmDestroyed',False),('timeout',True),('imageSha256','c'*64)]:
        reject(key,lambda a,k=key,v=val:a[0].__setitem__(k,v))
    for key,val in [('parentRunId','wrong-run'),('nativeGraphicsCleanup',0),('presented',0),('minecraftExecuted',True),('drawOwner','Java-draw-loop')]:
        reject(key,lambda a,k=key,v=val:a[2].__setitem__(k,v))
    for key,val in [('acknowledged',7),('errors',1),('pending',1),('registrationFailures',1),('width',1920)]:
        reject('video.'+key,lambda a,k=key,v=val:a[2]['video'].__setitem__(k,v))
    reject('missing-Java-FFI-execution',lambda a:a.__setitem__(4,JAVA_MARKERS[0]))
    reject('fatal-signal',lambda a:a[5].append(dict(kind=2)))
    reject('missing-shutdown',lambda a:a[1].pop())
    reject('missing-Java-Vulkan-phase',lambda a:a.__setitem__(3,[x for x in a[3] if x.get('value')!=304]))
    report('java25-lwjgl343-validator-reference-v1.json',dict(schema=1,status='PC_synthetic_parser_checks_only',rejectedCases=rejected,
        physicalConsoleTested=False,source=bind(__file__)))

def collect():
    cp=ROOT/'artifacts/minecraft263-console-collection-latest.json';c=json.loads(cp.read_text(encoding='utf8'))
    bp=ROOT/'artifacts/java25-lwjgl343-build-v1.json';b=json.loads(bp.read_text(encoding='utf8'));runs=[]
    files={Path(r['local']['path']).name:r for r in c['files']}
    def read(name,kind='json'):
        r=files[name];p=Path(r['local']['path']);assert r['stable'] and bind(p)==r['local']
        t=p.read_text(encoding='utf8');return json.loads(t) if kind=='json' else [json.loads(x) for x in t.splitlines() if x] if kind=='lines' else t
    for name in files:
        if not name.startswith('j25-') or not name.endswith('-trace.jsonl'):continue
        jt=read(name,'lines')
        if not jt or jt[0].get('buildId')!=b['buildId']:continue
        stem=name.removesuffix('-trace.jsonl');rid=jt[0]['runId'];result=dict(runId=rid,verified=False,trace=files[name]['local'])
        try:
            j=read(stem+'-summary.json');result['summary']=files[stem+'-summary.json']['local'];result['recordedJavaResult']=j
            assert stem+'-timeout.json' not in files
            assert not (stem+'-hs-error.log' in files and files[stem+'-hs-error.log']['local']['bytes'])
            matches=[]
            for n in files:
                if n.startswith('sdl-') and n.endswith('-trace.jsonl'):
                    t=read(n,'lines')
                    if t and t[0].get('buildId')==b['buildId'] and t[0].get('parentRunId')==rid:matches.append((n,t))
            assert len(matches)==1,'missing or ambiguous SDL child run'
            sn,st=matches[0];ss=sn.replace('-trace.jsonl','-summary.json');s=read(ss)
            verify(j,jt,s,st,read(stem+'-java.log','text'),read(stem+'-fault.jsonl','lines'),b)
            result.update(verified=True,sdlRunId=s['runId'],sdlSummary=files[ss]['local'],recordedSdlResult=s,actualJavaOutput=files[stem+'-java.log']['local'])
        except (AssertionError,KeyError,ValueError,StopIteration) as e:result['failure']='Evidence gate failed: '+(str(e) or 'missing completion or required check')
        result['lastJavaTraceRecord']=jt[-1];runs.append(result)
    report('java25-lwjgl343-console-results-latest.json',dict(schema=1,build=bind(bp),collection=bind(cp),runs=runs,
        physicalCombinedJava25LwjglSdlVulkanPassed=any(x['verified'] for x in runs),javaVulkanDrawLoopVerified=False,minecraftExecuted=False))
if __name__=='__main__':
    selftest() if '--selftest' in sys.argv else collect()
