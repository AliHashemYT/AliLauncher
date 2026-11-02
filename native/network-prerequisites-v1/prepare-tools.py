"""Create1.48 tooling without altering accepted1.47 sources or digest pins."""
from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/gpu/window-delivery-v147';NEW=ROOT/'native/gpu/window-delivery-v148'
FIELDS=('networkPrerequisiteReference','networkPrerequisiteSource','networkPrerequisiteObject','networkPrerequisitePayloads','networkPrerequisitePreviousSession','networkPrerequisitePatch','networkDnsExpectedChecks','networkNativePrngExpectedChecks')
def identity(s):return s.replace('1.47','1.48').replace('v147','v148')
def put(p,s):assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def digests(s):return sorted({n.value for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(n.value) in (40,64) and all(c in '0123456789abcdef' for c in n.value)})
def main():
    for folder in ('native/gpu/audio-v147','native/gpu/elf-fast-v147'):
        for p in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v147','v148')/p.name,identity(p.read_text()))
    package=identity((OLD/'package.py').read_text());package=once(package,"+ ('entryProbeReference'","+ "+repr(FIELDS)+"+ ('entryProbeReference'");package=once(package,"for folder in ('native/minecraft-entry-probe-v2'","for folder in ('native/network-prerequisites-v1','native/minecraft-entry-probe-v2'")
    anchor="        files.update(self.session['entryPayloads'])";package=once(package,anchor,anchor+"\n        require(set(self.session['networkPrerequisitePayloads'])=={'runtime/ps4-network-prerequisites.jar'} and not set(files)&set(self.session['networkPrerequisitePayloads']),'Network prerequisite payload overlap')\n        files.update(self.session['networkPrerequisitePayloads'])")
    package=once(package,"'runtimeFileCount':58","'runtimeFileCount':59");assert digests(package)==digests((OLD/'package.py').read_text());put(NEW/'package.py',package)
    stage=identity((OLD/'stage-v2.py').read_text()).replace("HERE/'entry_hash_gates.py'","HERE/'network_gates.py'").replace("HERE/'freeze_146.py'","HERE/'freeze_147.py'").replace('gpu-freeze-reference-1.48-ancestor146.json','gpu-freeze-reference-1.48-ancestor147.json')
    anchor="    runtime_targets.update(report['entryPayloads'])";stage=once(stage,anchor,anchor+"\n    require(set(report['networkPrerequisitePayloads'])=={'runtime/ps4-network-prerequisites.jar'} and not runtime_targets&set(report['networkPrerequisitePayloads']),'Network prerequisite payload set/overlap')\n    runtime_targets.update(report['networkPrerequisitePayloads'])")
    stage=once(stage,'len(runtime_targets)==58','len(runtime_targets)==59').replace('Exact fifty-eight','Exact fifty-nine');put(NEW/'stage.py',stage)
    freezer=identity((OLD/'freeze_146.py').read_text()).replace('immutable1.46','immutable1.47').replace('delivery-1.46.json','delivery-1.47.json').replace("prior['appVersion']=='1.46'","prior['appVersion']=='1.47'");put(NEW/'freeze_147.py',freezer)
    freeze_test=identity((OLD/'test-freeze-146.py').read_text()).replace("HERE/'freeze_146.py'","HERE/'freeze_147.py'").replace('delivery-1.46.json','delivery-1.47.json').replace("appVersion='1.46'","appVersion='1.47'").replace('ancestor146','ancestor147');put(NEW/'test-freeze-147.py',freeze_test)
    record=identity((OLD/'record.py').read_text());record=once(record,"'entryHashPatch','managementImageBuild'","'entryHashPatch',"+','.join(repr(k) for k in FIELDS)+",'managementImageBuild'")
    record=once(record,"    validate_entry_success(row,operations)","    validate_entry_success(row,operations)\n    validate_network_success(row,operations)")
    record=once(record,"    old.pop('javaZipfs',None)","    old.pop('networkPrerequisites',None)\n    old.pop('javaZipfs',None)")
    anchor="    if type(value) is dict and value.get('workerJoined') is False:\n        return baseline_summary(data, expected)\n    libraries = minecraft_summary"
    record=once(record,anchor,"    if type(value) is dict and value.get('workerJoined') is False:\n        require('networkPrerequisites' not in value,'Unjoined network prerequisite claim')\n        return baseline_summary(data, expected)\n    network = network_summary(value.pop('networkPrerequisites',None))\n    libraries = minecraft_summary")
    record=once(record,"    result['javaMinecraftEntry'] = management_summary(entry)","    result['javaMinecraftEntry'] = management_summary(entry)\n    result['networkPrerequisites'] = network")
    record=once(record,"    require(positions==sorted(positions),'Minecraft entry stages reordered')","    require(positions==sorted(positions),'Minecraft entry stages reordered')")
    functions='''
def network_summary(value):
    require(type(value) is dict and set(value)=={'code','localFramePushed','localFramePopped','dns','nativePrng','randomDevice'},'Network prerequisite fields')
    require(native.number(value['code']) and all(type(value[k]) is bool for k in ('localFramePushed','localFramePopped')),'Network prerequisite types')
    for name in ('dns','nativePrng'):
        v=value[name];require(type(v) is dict and set(v)=={'code','result','invoked','returned','exceptionType'},'Network group fields')
        require(native.number(v['code']) and native.number(v['result']) and type(v['invoked']) is bool and type(v['returned']) is bool,'Network group types')
        t=v['exceptionType'];require(type(t) is str and len(t)<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in t),'Network exception type')
    v=value['randomDevice'];require(type(v) is dict and set(v)=={'code','bytes','reads','closeCode','opened','closed','guards','changed'},'Random device fields')
    require(native.number(v['code']) and native.number(v['closeCode']) and native.number(v['bytes'],0,64) and native.number(v['reads'],0,8),'Random device integer types')
    require(all(type(v[k]) is bool for k in ('opened','closed','guards','changed')),'Random device boolean types')
    return value

def validate_network_success(row,operations):
    v=network_summary(row['networkPrerequisites']);require(v['code']==0 and v['localFramePushed'] and v['localFramePopped'],'Network prerequisites did not complete')
    for name,count in [('dns',8),('nativePrng',12)]:
        x=v[name];require(x['code']==0 and x['result']==count and x['invoked'] and x['returned'] and x['exceptionType']=='','Network prerequisite group did not pass: '+name)
    x=v['randomDevice'];require(x['code']==x['closeCode']==0 and x['bytes']==64 and 1<=x['reads']<=8 and all(x[k] for k in ('opened','closed','guards','changed')),'OS random device did not complete')
    names=['Java MINECRAFT ENTRY local frame end','Java NETWORK prerequisites begin','Native OS random device begin','Native OS random device returned','Java DNS invoke','Java DNS returned','Java NATIVEPRNG invoke','Java NATIVEPRNG returned','Java NETWORK prerequisites end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,x in enumerate(operations) if x.get('javaStage')==name];require(len(found)==1,'Missing/repeated network prerequisite stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Network prerequisite stage order')

'''
    anchor="if __name__ == '__main__':\n    raise SystemExit(main())";record=once(record,anchor,functions+anchor);put(NEW/'record.py',record)
    put(NEW/'schema-reference.py',identity((OLD/'schema-reference.py').read_text()))
    linked=identity((ROOT/'native/gpu/stb-runtime-v147/test-session-link.py').read_text());linked=once(linked,"'ps4java_gpu_java_minecraft_entry']","'ps4java_gpu_java_minecraft_entry','ps4java_gpu_java_network_prerequisites']");put(ROOT/'native/gpu/stb-runtime-v148/test-session-link.py',linked)
    target=ROOT/'artifacts/network-prerequisite-recipe-preflight-v148.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='created_separate_network_prerequisite_tools',digestLiteralSetUnchanged=True,digestLiterals=digests(package),runtimePayloads=59,staticBindings=4424,selectedAncestorVersion='1.47'),indent=2)+'\n');print(json.dumps(dict(status='created_separate_network_prerequisite_tools')))
if __name__=='__main__':main()
