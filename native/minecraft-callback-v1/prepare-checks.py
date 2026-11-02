"""Derive159 final-code and delivery gates from immutable158 versions."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 p=HERE/'test-linked.py';assert not p.exists()
 t=(ROOT/'native/minecraft-socket-v1/test-linked.py').read_text().replace('1.58','1.59').replace('v158','v159');t=t.replace("previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.57.json').read_text())","previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.58.json').read_text())")
 t=edit(t,"assert len(oldrows)==4424 and len(newrows)==4425 and set(newrows)-set(oldrows)=={'Java_sun_nio_ch_Net_available'}","assert oldrows==newrows and len(newrows)==4425")
 t=t.replace("assert main.count('ps4java_gpu_java_socket_json(out);')==2","assert main.count('ps4java_gpu_java_socket_json(out);')==3").replace("assert main.count('ps4java_game_heap_json(out);')==3","assert main.count('ps4java_game_heap_json(out);')==4")
 marker='    result=dict(schema=1,status=';assert t.count(marker)==1
 extra='''    assert link.count('--wrap=ps4java_gpu_window_probe')==1 and link.count(session['callbackScopeObject']['path'])==1
    assert main.count('ps4java_gpu_callback_scope_json(out);')==3
    assert text.index('ps4java_gpu_java_socket(env,stage)')<text.index('ps4java_gpu_pre_game_snapshot()')<text.index('ps4java_mc_java(env,stage,')
    assert 'prior_workload_before_actual_game' in main and 'v159-%llu-pregame.json' in main
    scope=subprocess.run([str(tool),'--disassemble-symbols=__wrap_ps4java_gpu_window_probe,ps4java_gpu_pre_game_snapshot',session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert scope.returncode==0 and re.search(r'callq[^\\n]+<ps4java_gpu_window_probe>',scope.stdout) and re.search(r'callq[^\\n]+<glfwSetErrorCallback>',scope.stdout)
    scopelog=out/'actual-callback-scope-code.txt';scopelog.write_text(scope.stdout+scope.stderr)
'''
 t=t.replace(marker,extra+marker).replace("gameJarPackaged=False,consoleTested=False","callbackPriorOwnerRestorationLinked=True,pregameSnapshotBeforeMainLinked=True,callbackScopeDisassembly=binding(scopelog),registryUnchangedFrom158=True,gameJarPackaged=False,consoleTested=False")
 p.write_text(t)
 old=ROOT/'native/gpu/window-delivery-v158';new=ROOT/'native/gpu/window-delivery-v159';new.mkdir();fast=ROOT/'native/gpu/elf-fast-v159';fast.mkdir();(fast/'elf_fast.py').write_text((ROOT/'native/gpu/elf-fast-v158/elf_fast.py').read_text().replace('1.58','1.59'))
 def adapt(n):return (old/n).read_text().replace('1.58','1.59').replace('v158','v159')
 t=adapt('package.py');t=edit(t,"require, binding = base.require, base.binding","MINECRAFT_FIELDS += ('callbackScopeSource','callbackScopeObject','callbackScopeReference','callbackPreviousSession','callbackPreviousCrash','callbackObservationWrap','pregameSnapshotRequired','callbackSourcePatches')\nrequire, binding = base.require, base.binding");(new/'package.py').write_text(t)
 t=adapt('record.py');t=edit(t,'def socket_verified(value):', '''def callback_verified(value):
    return type(value) is dict and set(value)=={'calls','restored','mismatches'} and all(type(value[k]) is int for k in value) and value==dict(calls=1,restored=1,mismatches=0)

def socket_verified(value):''')
 t=t.replace('minecraft-exit\\.json|minecraft\\.log|memory\\.jsonl','minecraft-exit\\.json|minecraft\\.log|memory\\.jsonl|pregame\\.json')
 t=edit(t,"for name in ('summary.json','minecraft-exit.json'):","for name in ('pregame.json','summary.json','minecraft-exit.json'):")
 t=edit(t,"native_title=socket_verified(value.get('javaSocket'))", "native_title=callback_verified(value.get('nativeCallbackScope')) and socket_verified(value.get('javaSocket'))")
 t=edit(t,"gameLogTail=log.splitlines()[-80:],lastJavaStages=", "memoryEvents=memory,associatedFatalError=fatal_associated,fatalDetails=fatal_head,callbackScopeVerified=callback_verified(value.get('nativeCallbackScope')),socketVerified=socket_verified(value.get('javaSocket')),gameLogTail=log.splitlines()[-80:],lastJavaStages=")
 (new/'record.py').write_text(t)
 t=adapt('test-reader.py');marker='    result=dict(schema=1,status=';extra='''    for value,expected in [(None,False),({},False),(dict(calls=1,restored=1,mismatches=0),True),(dict(calls=True,restored=1,mismatches=0),False),(dict(calls=1,restored=0,mismatches=1),False),(dict(calls=2,restored=2,mismatches=0),False)]:
        assert m.callback_verified(value)==expected;checks+=1
    assert pattern.fullmatch('v159-2121076-pregame.json');checks+=1
''';t=edit(t,marker,extra+marker);(new/'test-reader.py').write_text(t);(new/'test-filenames.py').write_text(adapt('test-filenames.py'))
 t=(old/'freeze_157.py').read_text().replace('Reuse hash-verified immutable1.57 copies; freeze every new1.58 input.','Reuse hash-verified immutable1.58 copies; freeze every new1.59 input.').replace('gpu-window-delivery-1.57.json','gpu-window-delivery-1.58.json').replace("prior['appVersion']=='1.57'","prior['appVersion']=='1.58'");(new/'freeze_158.py').write_text(t)
 t=adapt('stage.py');t=t.replace("previous=evidence('gpu-java-window-build-1.57.json')","previous=evidence('gpu-java-window-build-1.58.json')").replace("oldpackage=evidence('gpu-java-package-1.57.json')","oldpackage=evidence('gpu-java-package-1.58.json')")
 t=edit(t,"require(set(newruntime)-set(oldruntime)=={'runtime/ps4-socket-stream-probe.jar'} and set(oldruntime)<=set(newruntime),'Unexpected runtime payload addition/removal')","require(set(newruntime)==set(oldruntime),'Unexpected runtime payload addition/removal')")
 a="    replaced[oldactual['tableObject']['path']]=newactual['tableObject']['path']";t=edit(t,a,"    require(oldactual['tableObject']==newactual['tableObject'],'Registry must stay unchanged from158')")
 t=edit(t,"addition=[session['socketNativeObject']['path'],session['socketSessionObject']['path']]","addition=[session['callbackScopeObject']['path'],'--wrap=ps4java_gpu_window_probe']")
 t=edit(t,"require(previous['staticBindings']==4424 and session['staticBindings']==4425,'Wrong registry delta')","require(previous['staticBindings']==session['staticBindings']==4425,'Unexpected registry delta')")
 marker="    for data in (native,nr,java,jni,blocked):";extra="    callback=evidence('minecraft-callback-reference-v2.json');crash158=evidence('minecraft-console-1.58-crash.json')\n    require(callback['checks']==34 and callback['nativeCases']==12 and callback['source']==session['callbackScopeSource'] and linked['callbackPriorOwnerRestorationLinked'] and linked['pregameSnapshotBeforeMainLinked'] and linked['registryUnchangedFrom158'],'Callback scope/reference/pregame proof differs')\n    require(crash158['nativePreviousCallbackAddress']=='0x414b70' and crash158['authenticationFailureNowCatchable'],'Actual158 crash identity differs')\n    require(session['socketNativeObject']==previous['socketNativeObject'] and session['socketSessionObject']==previous['socketSessionObject'],'Working socket code changed')\n";t=edit(t,marker,extra+marker.replace('(native,nr,java,jni,blocked)','(native,nr,java,jni,blocked,callback,crash158)'))
 start=t.index("    oldfreezer=ROOT/'native/gpu/window-delivery-v157/freeze_156.py'");end=t.index("    reuse=evidence('gpu-freeze-reference-1.54-ancestor153.json')",start)
 freezer='''    oldfreezer=ROOT/'native/gpu/window-delivery-v158/freeze_157.py';newfreezer=HERE/'freeze_158.py'
    expected=oldfreezer.read_text().replace('Reuse hash-verified immutable1.57 copies; freeze every new1.58 input.','Reuse hash-verified immutable1.58 copies; freeze every new1.59 input.').replace('gpu-window-delivery-1.57.json','gpu-window-delivery-1.58.json').replace("prior['appVersion']=='1.57'","prior['appVersion']=='1.58'")
    require(newfreezer.read_text()==expected,'Preservation implementation changed beyond selected ancestor')
''';t=t[:start]+freezer+t[end:];t=t.replace("HERE/'freeze_157.py'","HERE/'freeze_158.py'").replace('Validating158','Validating159').replace('Freezing158','Freezing159').replace('game158_immutable_copies','game159_immutable_copies').replace("ROOT/'docs/native-minecraft-socket-1.59-build.md'","ROOT/'docs/native-minecraft-callback-1.59-build.md'").replace('previousRuntimePayloadsPreserved=63,addedSocketPayloads=1,','previousRuntimePayloadsPreserved=64,addedSocketPayloads=0,callbackScopeHostChecks=34,')
 t=t.replace('minecraft-exit\\.json|minecraft\\.log','minecraft-exit\\.json|pregame\\.json|minecraft\\.log');(new/'stage.py').write_text(t)
 print(str(new))
if __name__=='__main__':main()
