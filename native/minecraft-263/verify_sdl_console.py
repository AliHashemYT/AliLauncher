"""Strict SDL/direct-Vulkan physical evidence gates; parser fixtures are synthetic."""
from common import *
import sys,copy
def verify(s,t,b):
    assert s['buildId']==b['buildId'] and s['appVersion']==b.get('appVersion','0.07')
    assert s['code']==0 and s['stage']==5 and s['sdlVersion']==3004014
    for key in ['threadCheck','eventCheck','windowCreated','cleanup']:assert s[key]==1,key
    assert s['width']==1280 and s['height']==720 and s['vendor']==0x1002
    assert s['presented']>=4 and s['stackBytes']>=8388608 and 12000000<=s['elapsedUs']<=65000000
    assert not s['java25Executed'] and not s['minecraftExecuted'] and not s['zinkLinked']
    v=s['video'];assert v['width']==1280 and v['height']==720 and v['pitch']>=1280 and 2<=v['buffers']<=8
    assert v['submitted']==v['acknowledged']==s['presented']
    assert v['lastSubmitted']==v['lastAcknowledged'] and v['lastSubmitted']>0
    assert v['registered']>=1 and v['opened']==v['closed'] and v['opened']>=1
    assert v['pending']==v['errors']==v['lastCode']==0
    assert t[0]['buildId']==s['buildId'] and t[0]['runId']==s['runId']
    for name in ['after-SDL-Init','SDL-native-thread-and-recursive-mutex','SDL-real-window-created','before-native-present-loop','worker-join','shell-exit-request']:
        assert any(x.get('stage')==name and x['code']==0 for x in t),name
    if b.get('appVersion') in ['0.09','0.10','0.11']:
        for name in ['SDL-calloc-zero-check','after-SDL-environment-read','SDL-generic-reader-writer-lock']:
            assert any(x.get('stage')==name and x['code']==0 for x in t),name
    if b.get('appVersion') in ['0.10','0.11']:
        for n in range(5):
            assert any(x.get('stage')=='SDL-environment-sync-entry' and x['value']==n and x['code']==0 for x in t),('sync-entry',n)
        assert any(x.get('stage')=='SDL-environment-before-sync-mask' and x['value']&1 for x in t),'native environment value'
    if b.get('appVersion')=='0.11':
        assert any(x.get('stage')=='after-SDL-native-mutexattr-ABI' and x['code']==0 for x in t),'native mutex ABI preflight'
    assert not any(x.get('stage')=='bounded-SDL-test-timeout' for x in t)
if '--selftest' in sys.argv:
    s=dict(buildId='synthetic-only',appVersion='0.07',runId='fixture',code=0,stage=5,sdlVersion=3004014,threadCheck=1,eventCheck=1,windowCreated=1,cleanup=1,
        width=1280,height=720,vendor=0x1002,presented=8,stackBytes=8388608,elapsedUs=13000000,java25Executed=False,minecraftExecuted=False,zinkLinked=False,
        video=dict(width=1280,height=720,pitch=1280,buffers=3,submitted=8,acknowledged=8,lastSubmitted=8,lastAcknowledged=8,registered=1,opened=1,closed=1,pending=0,errors=0,lastCode=0))
    b=dict(buildId=s['buildId'],appVersion='0.07');t=[dict(buildId=s['buildId'],runId=s['runId'])]+[dict(stage=n,code=0) for n in ['after-SDL-Init','SDL-native-thread-and-recursive-mutex','SDL-real-window-created','before-native-present-loop','worker-join','shell-exit-request']]
    verify(s,t,b);rejected=[]
    for key,value in [('code',-1),('buildId','stale'),('cleanup',0),('presented',0),('threadCheck',0),('vendor',0),('width',1920),('minecraftExecuted',True)]:
        bad=copy.deepcopy(s);bad[key]=value
        try:verify(bad,t,b)
        except AssertionError:rejected.append(key)
        else:raise AssertionError('Accepted malformed result '+key)
    for key,value in [('acknowledged',7),('pending',1),('errors',1),('lastAcknowledged',7),('registered',0)]:
        bad=copy.deepcopy(s);bad['video'][key]=value
        try:verify(bad,t,b)
        except AssertionError:rejected.append('video.'+key)
        else:raise AssertionError('Accepted false presentation '+key)
    s9=copy.deepcopy(s);s9['appVersion']='0.09';b9=dict(buildId=b['buildId'],appVersion='0.09')
    t9=t+[dict(stage=n,code=0) for n in ['SDL-calloc-zero-check','after-SDL-environment-read','SDL-generic-reader-writer-lock']]
    verify(s9,t9,b9)
    try:verify(s9,t,b9)
    except AssertionError:rejected.append('missing-real-lock-or-environment-check')
    else:raise AssertionError('Accepted absent new lock check')
    s10=copy.deepcopy(s9);s10['appVersion']='0.10';b10=dict(buildId=b['buildId'],appVersion='0.10')
    t10=t9+[dict(stage='SDL-environment-sync-entry',value=n,code=0) for n in range(5)]+[dict(stage='SDL-environment-before-sync-mask',value=3,code=0)]
    verify(s10,t10,b10)
    for n in range(5):
        bad=[x for x in t10 if not (x.get('stage')=='SDL-environment-sync-entry' and x['value']==n)]
        try:verify(s10,bad,b10)
        except AssertionError:rejected.append('missing-environment-sync-'+str(n))
        else:raise AssertionError('Accepted absent environment sync')
    s11=copy.deepcopy(s10);s11['appVersion']='0.11';b11=dict(buildId=b['buildId'],appVersion='0.11')
    t11=t10+[dict(stage='after-SDL-native-mutexattr-ABI',code=0)];verify(s11,t11,b11)
    try:verify(s11,t10,b11)
    except AssertionError:rejected.append('missing-native-mutex-ABI-preflight')
    else:raise AssertionError('Accepted absent native mutex preflight')
    report('sdl3-console-validator-reference-v5.json',dict(schema=1,status='PC_synthetic_evidence_parser_checks_only',rejectedCases=rejected,physicalConsoleTested=False,source=bind(__file__)))
else:
    cp=ROOT/'artifacts/minecraft263-console-collection-latest.json';c=json.loads(cp.read_text(encoding='utf8'))
    bp=ROOT/'artifacts/sdl3-orbis-present-build-v5.json';b=json.loads(bp.read_text(encoding='utf8'));runs=[]
    for r in c['files']:
        p=Path(r['local']['path'])
        if not p.name.startswith('sdl-') or not p.name.endswith('-trace.jsonl'):continue
        assert r['stable'] and bind(p)==r['local'];t=[json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x]
        if not t or t[0].get('buildId')!=b['buildId']:continue
        summary=p.with_name(p.name.replace('-trace.jsonl','-summary.json'));fault=p.with_name(p.name.replace('-trace.jsonl','-fault.json'))
        row=dict(runId=t[0]['runId'],trace=bind(p),verified=False)
        try:
            sr=next(x for x in c['files'] if Path(x['local']['path'])==summary);assert sr['stable'] and bind(summary)==sr['local']
            s=json.loads(summary.read_text(encoding='utf8'));row.update(summary=bind(summary),recordedResult=s);verify(s,t,b)
            fr=next(x for x in c['files'] if Path(x['local']['path'])==fault);assert fr['stable'] and bind(fault)==fr['local'] and fault.stat().st_size==0
            row.update(verified=True,summary=bind(summary),fault=bind(fault),rawInputCounts=s.get('input'),physicalInputOperationVerified=False)
        except (AssertionError,KeyError,ValueError,StopIteration,FileNotFoundError) as e:row['failure']='Evidence gate failed: '+(str(e) or 'completion summary or required assertion missing')
        if fault.is_file() and fault.stat().st_size:
            row.update(verified=False,failure='Native fatal signal recorded',nativeFault=json.loads(fault.read_text(encoding='utf8')),fault=bind(fault))
        row['lastTraceRecord']=t[-1]
        stack=p.with_name(p.name.replace('-trace.jsonl','-stack.jsonl'))
        if stack.is_file() and stack.stat().st_size:row['nativeFrames']=json.loads(stack.read_text(encoding='utf8'))
        runs.append(row)
    report('sdl3-console-results-latest.json',dict(schema=1,build=bind(bp),collection=bind(cp),runs=runs,
        physicalSdlVulkanPresentationPassed=any(x['verified'] for x in runs),physicalUserInputVerified=False,minecraftExecuted=False))
