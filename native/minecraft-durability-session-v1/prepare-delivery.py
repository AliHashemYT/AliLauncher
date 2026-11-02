"""Generate161 validators; require six recorded native additions and65 payloads."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 old=ROOT/'native/gpu/window-delivery-v160';new=ROOT/'native/gpu/window-delivery-v161';new.mkdir()
 fast=ROOT/'native/gpu/elf-fast-v161';fast.mkdir();(fast/'elf_fast.py').write_text((ROOT/'native/gpu/elf-fast-v160/elf_fast.py').read_text().replace('1.60','1.61'))
 def adapt(n):return (old/n).read_text().replace('1.60','1.61').replace('v160','v161')
 t=adapt('package.py').replace('4425','4431')
 t=edit(t,"actual['baselineBindingsPreserved']==4424","actual['baselineBindingsPreserved']==4425")
 t=edit(t,'require, binding = base.require, base.binding',"MINECRAFT_FIELDS += ('durabilityNativeBuild','durabilityNativeReference','durabilityJavaReference','durabilitySessionReference','durabilitySessionSource','durabilitySessionObject','durabilityNativeObjects','durabilityPayloads','durabilityExpectedChecks','durabilityPreviousSession','durabilityPreviousBlocked','durabilitySourcePatches','durabilityTableSource','durabilityTableObject')\nrequire, binding = base.require, base.binding")
 t=edit(t,"        files.update(self.session['socketPayloads'])","        files.update(self.session['socketPayloads'])\n        require(not set(files)&set(self.session['durabilityPayloads']),'Durability probe payload overlap')\n        files.update(self.session['durabilityPayloads'])")
 t=edit(t,"for folder in ('native/minecraft-memory-reuse-v1'","for folder in ('native/minecraft-file-force-v1','native/minecraft-durability-probe-v1','native/minecraft-durability-session-v1','native/minecraft-gl-provider-v1','native/minecraft-callback-v1','native/minecraft-socket-v1','native/minecraft-memory-reuse-v1'")
 (new/'package.py').write_text(t)
 t=adapt('record.py');t=edit(t,'def callback_verified(value):', '''def durability_verified(value):
    return type(value) is dict and set(value)=={'code','result','invoked','returned','localFramePushed','localFramePopped','exceptionType'} and type(value['code']) is int and value['code']==0 and type(value['result']) is int and value['result']==39 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']==''

def callback_verified(value):''')
 t=edit(t,"native_title=callback_verified(value.get('nativeCallbackScope'))","native_title=durability_verified(value.get('javaDurability')) and callback_verified(value.get('nativeCallbackScope'))")
 t=edit(t,"memoryEvents=memory,associatedFatalError=", "durabilityVerified=durability_verified(value.get('javaDurability')),javaDurability=value.get('javaDurability'),memoryEvents=memory,associatedFatalError=")
 (new/'record.py').write_text(t)
 t=adapt('test-reader.py');marker='    result=dict(schema=1,status='
 extra='''    durabilitypath=ROOT/'artifacts/minecraft-durability-session-reference-v1.json';durability=json.loads(durabilitypath.read_text())
    for case in durability['cases']:
        assert m.durability_verified(case['result']['javaDurability'])==(case['name']=='success');checks+=1
    good=durability['cases'][0]['result']['javaDurability']
    for key in good:
        row=dict(good);row.pop(key);assert not m.durability_verified(row);checks+=1
        row=dict(good);row[key]=False;assert not m.durability_verified(row);checks+=1
    for row in (None,{},dict(good,extra=1),dict(good,code=True),dict(good,result=38)):
        assert not m.durability_verified(row);checks+=1
'''
 t=edit(t,marker,extra+marker);(new/'test-reader.py').write_text(t);(new/'test-filenames.py').write_text(adapt('test-filenames.py'))
 freezer=(old/'freeze_159.py').read_text().replace('Reuse hash-verified immutable1.59 copies; freeze every new1.60 input.','Reuse hash-verified immutable1.60 copies; freeze every new1.61 input.').replace('gpu-window-delivery-1.59.json','gpu-window-delivery-1.60.json').replace("prior['appVersion']=='1.59'","prior['appVersion']=='1.60'")
 (new/'freeze_160.py').write_text(freezer)
 t=adapt('stage.py').replace('4425','4431').replace('Validating160','Validating161').replace('Freezing160','Freezing161').replace('game160_immutable_copies','game161_immutable_copies')
 t=edit(t,"    runtime_targets.update(report['socketPayloads'])","    runtime_targets.update(report['socketPayloads'])\n    require(set(report['durabilityPayloads'])=={'runtime/ps4-durability-probe.jar'} and not runtime_targets&set(report['durabilityPayloads']),'Durability payload set/overlap')\n    runtime_targets.update(report['durabilityPayloads'])")
 t=t.replace('len(runtime_targets)==64','len(runtime_targets)==65').replace('Exact sixty-four Java runtime payloads','Exact sixty-five Java runtime payloads')
 t=edit(t,"previous=evidence('gpu-java-window-build-1.59.json')","previous=evidence('gpu-java-window-build-1.60.json')")
 t=edit(t,"oldpackage=evidence('gpu-java-package-1.59.json')","oldpackage=evidence('gpu-java-package-1.60.json')")
 t=edit(t,"require(set(newruntime)==set(oldruntime),'Unexpected runtime payload addition/removal')","require(set(newruntime)-set(oldruntime)=={'runtime/ps4-durability-probe.jar'} and set(oldruntime)<=set(newruntime),'Unexpected runtime payload addition/removal')")
 a="        if name=='runtime/ps4-real-minecraft-launch.jar':\n            require(newruntime[name]['originalCompiledBinding']==host['bridgeJar'],'Game bridge is not the tested explicit-provider revision')\n        else:\n            require(newruntime[name]['originalCompiledBinding']==old['originalCompiledBinding'],'Existing Java workload payload changed: '+name)"
 t=edit(t,a,"        require(newruntime[name]['originalCompiledBinding']==old['originalCompiledBinding'],'Existing Java workload payload changed: '+name)")
 t=edit(t,"require(oldactual['tableObject']==newactual['tableObject'],'Registry must stay unchanged from158')","replaced[oldactual['tableObject']['path']]=newactual['tableObject']['path']")
 a="    replaced[previous['minecraftLaunchObject']['path']]=session['minecraftLaunchObject']['path']\n    expected=[replaced.get(part,part) for part in oldlink]\n    require(previous['callbackScopeObject']==session['callbackScopeObject'],'Callback repair object changed')"
 b="    require(previous['minecraftLaunchObject']==session['minecraftLaunchObject'],'Unchanged game preflight object changed')\n    expected=[replaced.get(part,part) for part in oldlink]\n    added=[r['path'] for r in session['durabilityNativeObjects']]+[session['durabilitySessionObject']['path']]\n    expected[expected.index(session['activeJvmArchive']['path']):expected.index(session['activeJvmArchive']['path'])]=added\n    require(previous['callbackScopeObject']==session['callbackScopeObject'],'Callback repair object changed')"
 t=edit(t,a,b)
 t=edit(t,"require(previous['staticBindings']==session['staticBindings']==4431,'Unexpected registry delta')","require(previous['staticBindings']==4425 and session['staticBindings']==4431,'Unexpected registry delta')")
 t=t.replace("linked['registryUnchangedFrom158']","linked['prior4425RegistryRowsPreserved']")
 marker="    blocked159=evidence('minecraft-console-1.59-blocked.json')"
 extra='''    nativeforce=evidence('minecraft-file-force-native-v1.json');forcecheck=evidence('minecraft-file-force-native-reference-v1.json')
    durjava=evidence('minecraft-durability-java-reference-v1.json');durjni=evidence('minecraft-durability-session-reference-v1.json');blocked160=evidence('minecraft-console-1.60-blocked.json')
    require(session['durabilityNativeBuild']==binding(ROOT/'artifacts/minecraft-file-force-native-v1.json') and forcecheck['checks']>0 and len(nativeforce['nativeBindings'])==6,'Native durability build/reference mismatch')
    require(durjava['expectedChecks']==39 and durjava['expectedMask']==31 and report['durabilityPayloads']=={'runtime/ps4-durability-probe.jar':durjava['probeJar']} and session['durabilitySessionSource']==durjni['source'] and durjni['caseCount']==8,'Durability Java/JNI fixture mismatch')
    require(blocked160['explicitGlProviderInstalled'] and blocked160['vanillaResourceReloadStarted'] and not blocked160['nativeTitleVerified'],'Actual160 blocker missing')
    require(linked['durabilityBeforeActualMain'] and linked['durabilityTargetCallRoutesVerified'],'Final durability routes unchecked')
    for data in (nativeforce,forcecheck,durjava,durjni,blocked160):
        for row in data.get('inputs',[]):bind(row)
        for key in ('source','builder','test','fixture','receipt','gameLog','nativeHeader'):
            if isinstance(data.get(key),dict) and 'path' in data[key]:bind(data[key])
'''
 t=edit(t,marker,extra+marker)
 start=t.index("    oldfreezer=ROOT/'native/gpu/window-delivery-v159/freeze_158.py'");end=t.index("    reuse=evidence('gpu-freeze-reference-1.54-ancestor153.json')",start)
 replacement='''    oldfreezer=ROOT/'native/gpu/window-delivery-v160/freeze_159.py';newfreezer=HERE/'freeze_160.py'
    expected=oldfreezer.read_text().replace('Reuse hash-verified immutable1.59 copies; freeze every new1.60 input.','Reuse hash-verified immutable1.60 copies; freeze every new1.61 input.').replace('gpu-window-delivery-1.59.json','gpu-window-delivery-1.60.json').replace("prior['appVersion']=='1.59'","prior['appVersion']=='1.60'")
    require(newfreezer.read_text()==expected,'Preservation implementation changed beyond selected ancestor')
'''
 t=t[:start]+replacement+t[end:];t=t.replace("HERE/'freeze_159.py'","HERE/'freeze_160.py'").replace('previousRuntimePayloadsPreserved=63,changedGameBridgePayloads=1','previousRuntimePayloadsPreserved=64,changedGameBridgePayloads=0,addedDurabilityPayloads=1').replace('native-minecraft-gl-provider-1.61-build.md','native-minecraft-durability-1.61-build.md')
 (new/'stage.py').write_text(t)
 t=(ROOT/'native/minecraft-gl-provider-v1/test-linked.py').read_text().replace('1.60','1.61').replace('v160','v161')
 t=edit(t,"previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.59.json').read_text())","previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.60.json').read_text())")
 t=edit(t,"assert oldrows==newrows and len(newrows)==4425","native=json.loads(Path(session['durabilityNativeBuild']['path']).read_text())\n    assert len(oldrows)==4425 and len(newrows)==4431 and set(newrows)-set(oldrows)==set(native['nativeBindings'])")
 t=t.replace("session['socketSessionObject'],session['socketTableObject']","session['socketSessionObject'],session['durabilityTableObject']").replace('registryUnchangedFrom158=True','prior4425RegistryRowsPreserved=True').replace('gameBridgeChanged=True','gameBridgeChanged=False')
 marker='    result=dict(schema=1,status='
 extra='''    assert text.index('ps4java_gpu_java_socket(env,stage)')<text.index('ps4java_gpu_java_durability(env,stage)')<text.index('ps4java_gpu_pre_game_snapshot()')<text.index('ps4java_mc_java(env,stage,')
    assert main.count('ps4java_gpu_java_durability_json(out);')==3
    extra=subprocess.run([str(tool),'--disassemble-symbols='+','.join(native['nativeBindings']),session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert extra.returncode==0
    for symbol in native['nativeBindings']:assert extra.stdout.count('<'+symbol+'>:')==1
    for row in session['durabilityNativeObjects']:assert link.count(row['path'])==1 and binding(row['path'])==row
    assert session['staticBindings']==4431 and session['minecraftLaunchPayloads']==previous157['minecraftLaunchPayloads'] and session['minecraftLaunchObject']==previous157['minecraftLaunchObject']
    durabilitylog=out/'actual-durability-code.txt';durabilitylog.write_text(extra.stdout+extra.stderr)
'''
 t=edit(t,marker,extra+marker).replace('gameBridgeChanged=False,','gameBridgeChanged=False,durabilityBeforeActualMain=True,durabilityTargetCallRoutesVerified=True,durabilityTargetDisassembly=binding(durabilitylog),')
 (HERE/'test-linked.py').write_text(t)
 print(str(new))
if __name__=='__main__':main()
