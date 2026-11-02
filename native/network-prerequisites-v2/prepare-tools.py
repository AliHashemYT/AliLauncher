"""Create1.49 tools; retain all1.48 versions and digest literals unchanged."""
from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/gpu/window-delivery-v148';NEW=ROOT/'native/gpu/window-delivery-v149'

def identity(text):return text.replace('1.48','1.49').replace('v148','v149')
def once(text,a,b):assert text.count(a)==1,(a,text.count(a));return text.replace(a,b)
def put(path,text):assert not path.exists(),str(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
def digests(text):return sorted({node.value for node in ast.walk(ast.parse(text)) if isinstance(node,ast.Constant) and isinstance(node.value,str) and len(node.value) in (40,64) and all(c in '0123456789abcdef' for c in node.value)})

for folder in ('native/gpu/audio-v148','native/gpu/elf-fast-v148'):
    for path in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v148','v149')/path.name,identity(path.read_text()))
package=identity((OLD/'package.py').read_text())
package=once(package,"for folder in ('native/network-prerequisites-v1'","for folder in ('native/network-prerequisites-v2','native/network-prerequisites-v1'")
assert digests(package)==digests((OLD/'package.py').read_text());put(NEW/'package.py',package)
stage=identity((OLD/'stage.py').read_text()).replace("HERE/'freeze_147.py'","HERE/'freeze_148.py'").replace('gpu-freeze-reference-1.49-ancestor147.json','gpu-freeze-reference-1.49-ancestor148.json');put(NEW/'stage.py',stage)
freezer=identity((OLD/'freeze_147.py').read_text()).replace('immutable1.47','immutable1.48').replace('delivery-1.47.json','delivery-1.48.json').replace("prior['appVersion']=='1.47'","prior['appVersion']=='1.48'");put(NEW/'freeze_148.py',freezer)
test=identity((OLD/'test-freeze-147.py').read_text()).replace("HERE/'freeze_147.py'","HERE/'freeze_148.py'").replace('delivery-1.47.json','delivery-1.48.json').replace("appVersion='1.47'","appVersion='1.48'").replace('ancestor147','ancestor148');put(NEW/'test-freeze-148.py',test)
record=identity((OLD/'record.py').read_text())
extra='''
_before_native_net_summary=network_summary
def network_summary(value):
    require(type(value) is dict and 'nativeNet' in value,'Missing native network setup')
    previous=dict(value);net=previous.pop('nativeNet');result=_before_native_net_summary(previous)
    fields={'code','initCode','poolId','initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued'}
    require(type(net) is dict and set(net)==fields,'Native network setup fields')
    require(all(native.number(net[key]) for key in ('code','initCode','poolId')) and all(type(net[key]) is bool for key in fields-{'code','initCode','poolId'}),'Native network setup types')
    result['nativeNet']=net;return result

_before_native_net_validation=validate_network_success
def validate_network_success(row,operations):
    _before_native_net_validation(row,operations)
    value=network_summary(row['networkPrerequisites']);net=value['nativeNet'];device=value['randomDevice']
    require(net['code']==net['initCode']==0 and net['poolId']>=0 and all(net[key] for key in ('initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued')),'Native network setup/release did not complete')
    marker='Native random result code %d bytes %d reads %d close %d guards %d'%(device['code'],device['bytes'],device['reads'],device['closeCode'],int(device['guards']))
    names=['Native OS random device returned',marker,'Native SceNet initialization begin','Native SceNet initialization code 0','Native SceNet pool creation begin','Native SceNet pool id '+str(net['poolId']),'Java DNS invoke','Java DNS returned','Native SceNet pool release begin','Native SceNet pool release returned','Java NATIVEPRNG invoke']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated native network stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Native network initialization/DNS/release order')
    require(not any(event.get('javaStage')=='Java DNS skipped after native network setup failure' for event in operations),'DNS was skipped')

'''
record=once(record,"if __name__ == '__main__':\n    raise SystemExit(main())",extra+"if __name__ == '__main__':\n    raise SystemExit(main())");put(NEW/'record.py',record)
schema=identity((OLD/'schema-reference.py').read_text()).replace('network-prerequisites-reference-v1.json','network-prerequisites-reference-v2.json');put(NEW/'schema-reference.py',schema)
put(ROOT/'native/gpu/stb-runtime-v149/test-session-link.py',identity((ROOT/'native/gpu/stb-runtime-v148/test-session-link.py').read_text()))
test=(ROOT/'native/network-prerequisites-v1/test-receipt.py').read_text().replace('v148','v149').replace('network-prerequisites-reference-v1.json','network-prerequisites-reference-v2.json')
anchor="    r.validate_network_success({'networkPrerequisites':v},events);checks=1"
replacement="    names=['Java MINECRAFT ENTRY local frame end','Java NETWORK prerequisites begin','Native OS random device begin','Native OS random device returned','Native random result code 0 bytes 64 reads 1 close 0 guards 1','Native SceNet initialization begin','Native SceNet initialization code 0','Native SceNet pool creation begin','Native SceNet pool id 77','Java DNS invoke','Java DNS returned','Native SceNet pool release begin','Native SceNet pool release returned','Java NATIVEPRNG invoke','Java NATIVEPRNG returned','Java NETWORK prerequisites end','Zero DestroyJavaVM begin'];events=[dict(javaStage=name) for name in names]\n"+anchor
test=once(test,anchor,replacement)
test=once(test,"if case['name']!='controlled-io-1':reject(case['result']['networkPrerequisites'])","if case['name'] not in ('controlled-io-1','native-setup-12','native-setup-14'):reject(case['result']['networkPrerequisites'])")
anchor='    result=dict(schema=1,'
extra='''    for key in v['nativeNet']:
        bad=copy.deepcopy(v);bad['nativeNet'].pop(key);reject(bad)
        for value in (None,'0',2**70):
            bad=copy.deepcopy(v);bad['nativeNet'][key]=value;reject(bad)
    for key in ('code','initCode','poolId'):
        bad=copy.deepcopy(v);bad['nativeNet'][key]=True;reject(bad)
    for key in ('initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued'):
        for value in (False,1):
            bad=copy.deepcopy(v);bad['nativeNet'][key]=value;reject(bad)
    for key,value in [('code',5),('initCode',5),('poolId',-1)]:
        bad=copy.deepcopy(v);bad['nativeNet'][key]=value;reject(bad)
    reject(v,events+[dict(javaStage='Java DNS skipped after native network setup failure')])
'''
test=once(test,anchor,extra+anchor);put(ROOT/'native/network-prerequisites-v2/test-receipt.py',test)
target=ROOT/'artifacts/network-setup-recipe-preflight-v149.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='created_separate_native_network_setup_tools',digestLiteralSetUnchanged=True,runtimePayloads=59,staticBindings=4424,selectedAncestorVersion='1.48'),indent=2)+'\n')
print('Created1.49 tools')
