"""The old launch contract applies to the true old package; audit new deltas separately."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def check(report,proof,rows,base):
 require,binding,read=base.require,base.binding,base.read
 def bind(row):
  p=Path(row['path']).resolve()
  if p in rows:require(rows[p]==row,'Conflicting world input');return
  require(binding(p)==row,'Changed world evidence/input: '+str(p));rows[p]=row
 def evidence(name):p=ROOT/'artifacts'/name;bind(binding(p));return read(p)
 oldpath=ROOT/'native/gpu/window-delivery-v162/stage.py';spec=importlib.util.spec_from_file_location('actual_frozen_162_launch_contract',oldpath);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
 baseline=evidence('gpu-java-package-1.62.json');baselineproof={};old.launch_gate(baseline,baselineproof,rows);bind(binding(oldpath))
 # Never present the new VM/image as the old one to satisfy a legacy assertion.
 session=read(report['sessionReport']['path']);linked=evidence('minecraft-linked-session-1.63.json');require(linked['session']==report['sessionReport'] and linked['sourceExecutable']==report['sourceExecutable'],'Final checked executable differs')
 require(linked['staticBindings']==4433 and linked['priorRegistryRowsPreserved']==4431 and linked['vmPreservedMembers']==508 and linked['typedNativeRoutesVerified'] and linked['realFsyncPreserved'] and linked['interactiveNoDeadlinePreserved'],'Final native routes or unchanged policy not verified')
 for row in linked['inputs']:bind(row)
 bind(linked['targetDisassembly'])
 vm=evidence('hotspot-world-o3-safe-v3.json');image=evidence('java-minecraft-world-image-v3.json');java=evidence('minecraft-world-java-reference-v1.json');host=evidence('minecraft-world-final-host-v1.json');blocked=evidence('minecraft-world-1.62-blocked.json')
 require(session['worldVmBuild']==binding(ROOT/'artifacts/hotspot-world-o3-safe-v3.json') and session['activeJvmArchive']==vm['hotspotArchive'] and session['runtimeImage']==image['runtimeImage'],'World image/VM gate differs')
 require(image['hostClassesCopied'] is False and image['independentlyLinkedImagesIdentical'] is True and image['optionalIconCodecFailsWithCheckedIOException'] is True and not image['nativeAwtImplemented'],'Image port scope or codec behavior changed')
 require(host['worldAndSaveVerifiedOnHost'] and host['targetDesktopAvailabilityEnforced'] and host['allDesktopNativesBlockedToPreventHostAwtLeak'] and host['consoleTested'] is False and host['nativeGameplayVerified'] is False,'Saved-world reference missing or overclaimed')
 require(java['bridgeJar']==session['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar'] and java['signatureValidationEnabled'] and not java['clientJarModified'] and not java['certificateValidationBypassed'],'Original signed client/provider bridge differs')
 actual=read(session['actualAudioRuntimeBuild']['path']);previous=read(baseline['sessionReport']['path'])
 require(actual['staticBindings']==4433 and actual['baselineBindingsPreserved']==4431 and actual['hotspotArchive']==session['activeJvmArchive'],'Actual native registry differs')
 require(session['driverArchive']==previous['driverArchive'] and session['eglArchives']==previous['eglArchives'] and session['eglArchiveSetSha256']==previous['eglArchiveSetSha256'],'Working native GPU backend changed')
 require(session['interactiveMode']=='interactive' and not session['automaticMenuExit'] and not session['gameplayDeadlineEnabled'] and session['startupRecoverySeconds']==900 and session['startupStaleSeconds']==120,'Interactive hang policy changed')
 require(report['runtimePayloads']['runtime/lib/modules']['source']==image['runtimeImage'],'Wrong packaged image')
 for key,payload in baseline['runtimePayloads'].items():
  if key not in ('runtime/lib/modules','runtime/ps4-real-minecraft-launch.jar'):require(payload['source']==report['runtimePayloads'][key]['source'],'Changed previous runtime: '+key)
 require(len(report['runtimePayloads'])==66 and len(baseline['runtimePayloads'])==65 and set(report['runtimePayloads'])-set(baseline['runtimePayloads'])=={'runtime/ps4-world-storage-probe.jar'},'Unexpected payload delta')
 refs=[('minecraft-cursor-gl-reference-v2.json','checks',32),('minecraft-game-profiler-reference-v1.json','wrappedGlFunctions',12),('minecraft-execution-permission-reference-v2.json','caseCount',4),('minecraft-world-io-native-reference-v2.json','checks',45),('minecraft-world-storage-java-v2.json','expectedChecks',57),('minecraft-console-reader-reference-1.63.json','checks',440),('minecraft-console-filename-reference-1.63.json','checks',7)]
 for name,key,value in refs:
  data=evidence(name);require(data[key]==value,'Missing world/cursor/profiler/I/O regression: '+name)
  for field,row in data.items():
   if isinstance(row,dict) and {'path','bytes','sha256'}<=set(row):bind(row)
  for row in data.get('inputs',[]):bind(row)
 for data in (vm,image,java,host,blocked):
  for field,row in data.items():
   if isinstance(row,dict) and {'path','bytes','sha256'}<=set(row):bind(row)
  for row in data.get('inputs',[]):bind(row)
 oldfreezer=ROOT/'native/gpu/window-delivery-v162/freeze_161.py';newfreezer=HERE/'freeze_162.py'
 expected=oldfreezer.read_text().replace('Reuse hash-verified immutable1.61 copies; freeze every new1.62 input.','Reuse hash-verified immutable1.62 copies; freeze every new1.63 input.').replace('gpu-window-delivery-1.61.json','gpu-window-delivery-1.62.json').replace("prior['appVersion']=='1.61'","prior['appVersion']=='1.62'")
 require(newfreezer.read_text()==expected,'Immutable copier changed beyond ancestor selection')
 for p in (Path(__file__),oldfreezer,newfreezer,HERE/'record.py',HERE/'package-v2.py',ROOT/'docs/native-minecraft-world-1.63-build.md',ROOT/'docs/native-minecraft-world-1.63-compiler-audit.md'):bind(binding(p))
 proof.update(realGameLaunchContractVerified=True,baselineLaunchGateValidatedAgainstActual162=True,baselineLaunchProof=baselineproof,worldFinalLinkReference=binding(ROOT/'artifacts/minecraft-linked-session-1.63.json'),previousRuntimePayloadsPreserved=63,changedRuntimePayloads=2,addedWorldIoPayloads=1,staticBindings=4433,vmMembersPreserved=508,vmMembersChanged=2,worldHostReloadSaveVerified=True,cursorReferenceChecks=32,nativeWorldIoChecks=45,javaWorldIoChecks=57,consoleReaderChecks=440,consoleTested=False,nativeTitleVerified=False,nativeGameplayVerified=False,performanceImprovementMeasured=False,jitEnabled=False)
