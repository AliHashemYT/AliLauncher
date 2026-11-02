"""Prepare152 packaging/receiver helpers; retain151 validation as a historical gate."""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/gpu/window-delivery-v151';NEW=ROOT/'native/gpu/window-delivery-v152'
FIELDS=('ecImageBuild','ecVmBuild','ecImageGateReference','ecSessionReference','ecSessionSource','ecSessionObject','ecPayloads','ecExpectedChecks','ecPreviousSession','ecPreviousAccepted','ecPatch')
def put(p,t):
    assert not p.exists(),p;p.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix=='.py':ast.parse(t)
    p.write_text(t,encoding='utf-8')
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def current(t):return t.replace('1.51','1.52').replace('v151','v152')
for folder in ('native/gpu/audio-v151','native/gpu/elf-fast-v151'):
    for p in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v151','v152')/p.name,current(p.read_text()))
p=ROOT/'native/gpu/stb-runtime-v151/test-session-link.py';put(ROOT/'native/gpu/stb-runtime-v152/test-session-link.py',current(p.read_text()))
for name in ('package.py','stage-v2.py','record.py','schema-reference.py'):
    text=current((OLD/name).read_text())
    if name=='package.py':
        text=once(text,'require, binding = base.require, base.binding','MINECRAFT_FIELDS += '+repr(FIELDS)+'\nrequire, binding = base.require, base.binding')
        text=once(text,"for folder in ('native/network-prerequisites-v4'","for folder in ('native/ec-runtime-v1','native/ec-source-v1','native/ec-image-v1','native/network-prerequisites-v4'")
        anchor="        files.update(self.session['networkPrerequisitePayloads'])"
        text=once(text,anchor,anchor+"\n        require(set(self.session['ecPayloads'])=={'runtime/ps4-ec-runtime-probe.jar'} and not set(files)&set(self.session['ecPayloads']),'EC payload overlap')\n        files.update(self.session['ecPayloads'])")
    elif name=='stage-v2.py':
        text=text.replace('freeze_150.py','freeze_151.py').replace('ancestor150','ancestor151').replace('network_gates-v2.py','ec_gates.py')
        anchor="    runtime_targets.update(report['networkPrerequisitePayloads'])"
        text=once(text,anchor,anchor+"\n    require(set(report['ecPayloads'])=={'runtime/ps4-ec-runtime-probe.jar'} and not runtime_targets&set(report['ecPayloads']),'EC payload set/overlap')\n    runtime_targets.update(report['ecPayloads'])")
    elif name=='record.py':
        text=once(text,'    validate_network_success(row,operations)','    validate_network_success(row,operations)\n    validate_ec_success(row,operations)')
        text=once(text,"    old.pop('networkPrerequisites',None)","    old.pop('networkPrerequisites',None)\n    old.pop('javaEc',None)")
        text=once(text,"        require('networkPrerequisites' not in value,'Unjoined network prerequisite claim')","        require('networkPrerequisites' not in value and 'javaEc' not in value,'Unjoined network/EC prerequisite claim')")
        text=once(text,"    network = network_summary(value.pop('networkPrerequisites',None))","    ec = management_summary(value.pop('javaEc',None))\n    network = network_summary(value.pop('networkPrerequisites',None))")
        text=once(text,"    result['networkPrerequisites'] = network","    result['networkPrerequisites'] = network\n    result['javaEc'] = ec")
        start=text.index("    for key in ('runtimeImageBuild'");end=text.index(':\n',start)
        text=text[:end]+" + "+repr(FIELDS)+text[end:]
        extra='''
def validate_ec_success(row,operations):
    value=management_summary(row['javaEc'])
    require(value['code']==0 and value['result']==26 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','EC provider did not complete')
    names=['Java NETWORK prerequisites end','Java EC local frame begin','Java EC invoke','Java EC returned','Java EC local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/repeated EC stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'EC stage order')

'''
        text=once(text,"if __name__ == '__main__':\n    raise SystemExit(main())",extra+"if __name__ == '__main__':\n    raise SystemExit(main())")
    elif name=='schema-reference.py':
        anchor="    v['javaManagement']=dict(code=0,result=19,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')"
        text=once(text,anchor,anchor+"\n    v['javaEc']=dict(code=0,result=26,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')")
    put(NEW/('stage.py' if name=='stage-v2.py' else name),text)
text=(OLD/'freeze_150.py').read_text().replace('1.50','1.51').replace('v150','v151').replace('1.51 input','1.52 input')
put(NEW/'freeze_151.py',text)
text=(OLD/'test-freeze-150.py').read_text().replace('freeze_150.py','freeze_151.py').replace('ancestor150','ancestor151').replace('1.50','1.51').replace('1.51 input','1.52 input')
put(NEW/'test-freeze-151.py',text)
for name in ('capture.py','capture-vm-error.py','record-partial.py'):
    put(ROOT/'native/ec-evidence-v152'/name,current((ROOT/'native/network-evidence-v151'/name).read_text()))
print('Prepared152 package/receiver/stage and unchanged binary validators; EC gate follows.')
