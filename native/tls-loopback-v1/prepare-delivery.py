"""Prepare153 delivery tools with a dynamic package count and strict TLS subrecord."""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/gpu/window-delivery-v152';NEW=ROOT/'native/gpu/window-delivery-v153'
FIELDS=('tlsReference','tlsSessionReference','tlsSessionSource','tlsSessionObject','tlsPayloads','tlsExpectedMask','tlsExpectedChecks','tlsExpectedCheckpoints','tlsPreviousSession','tlsPreviousAccepted','tlsPatch')
def put(p,t):
    assert not p.exists(),p;p.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix=='.py':ast.parse(t)
    p.write_text(t)
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def current(t):return t.replace('1.52','1.53').replace('v152','v153')
for folder in ('native/gpu/audio-v152','native/gpu/elf-fast-v152'):
    for p in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v152','v153')/p.name,current(p.read_text()))
put(ROOT/'native/gpu/stb-runtime-v153/test-session-link.py',current((ROOT/'native/gpu/stb-runtime-v152/test-session-link.py').read_text()))
for name in ('package.py','stage-v3.py','record.py','schema-reference.py'):
    t=current((OLD/name).read_text())
    if name=='package.py':
        t=once(t,'require, binding = base.require, base.binding','MINECRAFT_FIELDS += '+repr(FIELDS)+'\nrequire, binding = base.require, base.binding')
        t=once(t,"for folder in ('native/ec-runtime-v1'","for folder in ('native/tls-loopback-v1','native/ec-runtime-v1'")
        anchor="        files.update(self.session['ecPayloads'])";t=once(t,anchor,anchor+"\n        require(set(self.session['tlsPayloads'])=={'runtime/ps4-tls-loopback-probe.jar'} and not set(files)&set(self.session['tlsPayloads']),'TLS payload overlap')\n        files.update(self.session['tlsPayloads'])")
        t=once(t,"'runtimeFileCount':59","'runtimeFileCount':len(inventory)")
    elif name=='stage-v3.py':
        t=t.replace('freeze_151.py','freeze_152.py').replace('ancestor151','ancestor152').replace('ec_gates-v2.py','tls_gates.py')
        t=once(t,"ROOT/'artifacts/gpu-freeze-reference-1.51-ancestor152.json'","ROOT/'artifacts/gpu-freeze-reference-1.53-ancestor152.json'")
        anchor="    runtime_targets.update(report['ecPayloads'])";t=once(t,anchor,anchor+"\n    require(set(report['tlsPayloads'])=={'runtime/ps4-tls-loopback-probe.jar'} and not runtime_targets&set(report['tlsPayloads']),'TLS payload set/overlap')\n    runtime_targets.update(report['tlsPayloads'])")
        t=once(t,'len(runtime_targets)==60','len(runtime_targets)==61').replace('Exact sixty Java runtime payloads required','Exact sixty-one Java runtime payloads required')
        t=once(t,"    payload_rows={item['target']", "    require(report['runtimeLayout']['runtimeFileCount']==len(runtime_targets)==len(report['runtimePayloads']),'Dynamic runtime inventory count differs')\n    payload_rows={item['target']")
    elif name=='record.py':
        t=once(t,'    validate_ec_success(row,operations)','    validate_ec_success(row,operations)\n    validate_tls_success(row,operations)')
        t=once(t,"    old.pop('javaEc',None)","    old.pop('javaEc',None)\n    old.pop('javaTls',None)")
        t=once(t,"'javaEc' not in value,'Unjoined network/EC prerequisite claim'","'javaEc' not in value and 'javaTls' not in value,'Unjoined network/EC/TLS prerequisite claim'")
        t=once(t,"    ec = management_summary(value.pop('javaEc',None))","    tls = tls_summary(value.pop('javaTls',None))\n    ec = management_summary(value.pop('javaEc',None))")
        t=once(t,"    result['javaEc'] = ec","    result['javaEc'] = ec\n    result['javaTls'] = tls")
        start=t.index("    for key in ('runtimeImageBuild'");end=t.index(':\n',start);t=t[:end]+' + '+repr(FIELDS)+t[end:]
        extra='''
def tls_summary(value):
    fields={'code','result','checks','invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered','checkpoints','checkpointError','exceptionType'}
    require(type(value) is dict and set(value)==fields,'TLS result fields')
    for key in ('code','result','checks','checkpoints'):require(native.number(value[key]),'TLS result integer '+key)
    for key in fields-{'code','result','checks','checkpoints','exceptionType'}:require(type(value[key]) is bool,'TLS result boolean '+key)
    text=value['exceptionType'];require(type(text) is str and len(text)<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in text),'TLS exception type')
    return value

def validate_tls_success(row,operations):
    v=tls_summary(row['javaTls'])
    require(v['code']==0 and v['result']==127 and v['checks']==53 and v['checkpoints']==15 and not v['checkpointError'] and v['exceptionType']=='','TLS scenarios did not complete')
    require(all(v[key] for key in ('invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered')),'TLS frame/registration cleanup failed')
    names=['Java EC local frame end','Java TLS local frame begin','Java TLS checkpoint registered','Java TLS invoke']+['Java TLS checkpoint '+str(n) for n in range(1,16)]+['Java TLS returned','Java TLS checkpoint unregistered','Java TLS local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated TLS stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'TLS stage order')
    actual=[event['javaStage'] for event in operations if event.get('javaStage','').startswith('Java TLS checkpoint ') and event['javaStage'] not in ('Java TLS checkpoint registered','Java TLS checkpoint unregistered')]
    require(actual==['Java TLS checkpoint '+str(n) for n in range(1,16)],'Unexpected TLS checkpoint')

'''
        t=once(t,"if __name__ == '__main__':\n    raise SystemExit(main())",extra+"if __name__ == '__main__':\n    raise SystemExit(main())")
    elif name=='schema-reference.py':
        anchor="    v['javaEc']=dict(code=0,result=26,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')"
        t=once(t,anchor,anchor+"\n    v['javaTls']=next(c['result']['javaTls'] for c in json.loads((ROOT/'artifacts/tls-jni-session-reference-v1.json').read_text())['cases'] if c['name']=='controlled-success')")
    put(NEW/('stage.py' if name=='stage-v3.py' else name),t)
t=(OLD/'freeze_151.py').read_text().replace('1.51','1.52').replace('v151','v152').replace('new1.52 input','new1.53 input');put(NEW/'freeze_152.py',t)
t=(OLD/'test-freeze-151.py').read_text().replace('freeze_151.py','freeze_152.py').replace('ancestor151','ancestor152').replace('1.51','1.52').replace('gpu-freeze-reference-1.52-ancestor152','gpu-freeze-reference-1.53-ancestor152');put(NEW/'test-freeze-152.py',t)
for name in ('capture-v2.py','capture-vm-error.py','record-partial-v2.py'):
    t=current((ROOT/'native/ec-evidence-v152'/name).read_text())
    if name=='capture-v2.py':t=once(t,"'javaEc','workerJoined'","'javaEc','javaTls','workerJoined'")
    else:
        t=t.replace("ROOT/'artifacts/gpu-window-console-1.51-success.json'","ROOT/'artifacts/gpu-window-console-1.52-success.json'")
        if name=='record-partial-v2.py':t=t.replace('ec_candidate_run_incomplete_or_rejected','tls_candidate_run_incomplete_or_rejected');t=once(t,"observedEcComponent=s.get('javaEc') if s else None,","observedEcComponent=s.get('javaEc') if s else None,observedTlsComponent=s.get('javaTls') if s else None,")
    put(ROOT/'native/tls-evidence-v153'/name,t)
print('Prepared153 package, exact61-file staging, strict TLS receiver and inherited binary tests.')
