"""Compare164 against the actual completed163 gate, then verify explicit deltas."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def check(report,proof,rows,base):
 def bind(row):
  p=Path(row['path']).resolve();base.require(p not in rows or rows[p]==row,'Conflicting164input');base.require(base.binding(p)==row,'Changed164input: '+str(p));rows[p]=row
 def read(name):p=ROOT/'artifacts'/name;bind(base.binding(p));return base.read(p)
 oldpath=ROOT/'native/gpu/window-delivery-v163/stage.py';spec=importlib.util.spec_from_file_location('actual163_frozen_contract',oldpath);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);baseline=read('gpu-java-package-1.63-v2.json');baselineproof={};old.launch_gate(baseline,baselineproof,rows);bind(base.binding(oldpath))
 linked=read('minecraft-linked-session-1.64.json');session=base.read(report['sessionReport']['path']);bind(report['sessionReport']);base.require(linked['session']==report['sessionReport']and linked['sourceExecutable']==report['sourceExecutable'],'Actual final164differs')
 base.require(linked['staticBindings']==4433 and linked['vmMembers']==510 and linked['vmPreservedMembers']==507 and linked['registryByteIdentical'] and linked['gpuBackendByteIdentical'] and linked['javaImageByteIdentical'] and linked['isolatedBoundedWorldDiagnostic'] and linked['diagnosticHardExitCode']==124,'Missing164delta gates')
 for row in linked['inputs']:bind(row)
 for key,payload in baseline['runtimePayloads'].items():
  if key!='runtime/ps4-real-minecraft-launch.jar':base.require(payload['source']==report['runtimePayloads'][key]['source'],'Changed previous runtime '+key)
 base.require(set(report['runtimePayloads'])-set(baseline['runtimePayloads'])=={'runtime/ps4-jit-arithmetic-probe.jar','runtime/ps4-performance-capture.jar','runtime/ps4-float-bits-probe.jar'}and len(report['runtimePayloads'])==69,'Unexpected164payload delta')
 base.require(report['runtimePayloads']['runtime/ps4-real-minecraft-launch.jar']['source']==session['worldDiagnosticBridge'],'Wrong164bridge')
 delivery=read('minecraft-pregen-world-delivery-v1.json');base.require(delivery['allFullReadbacksVerified']and not delivery['originalWorldsTouched']and session['worldDiagnosticRemoteConfig']==delivery['remoteConfig'],'Newworld control delivery missing')
 correction=read('performance-session-metadata-1.64.json');base.require(correction['session']==report['sessionReport'] and correction['sourceExecutable']==report['sourceExecutable'] and correction['currentCounters']==dict(vmPreservedMembers=507,vmChangedMembers=3,previousRuntimePayloadsPreserved=65,changedRuntimePayloads=1,addedRuntimePayloads=3,priorRegistryRowsPreserved=4433),'Inherited compatibility counters lack explicit164correction')
 reader=read('minecraft-console-reader-reference-1.64-v2.json');base.require(reader['checks']==107 and reader['reader']==base.binding(HERE/'record-v2.py') and reader['ftpOpened'] is False,'Reader identity/malformed-output checks missing')
 review=read('performance-session-independent-review-v164-v1.json');base.require(review['targetBuild']==report['sessionReport'] and review['targetExecutable']==report['sourceExecutable'] and review['hostMockTest']['cases']==52 and review['hostMockTest']['assertions']==869 and review['hostMockTest']['failures']==0 and len(review['staticIntegrationChecks'])==23 and review['seriousBlockersFound']==[],'Independent actual-JNI cleanup/recovery review did not pass')
 outcome=read('minecraft-world-1.63-outcome-v1.json')
 for evidence in(correction,reader,review,outcome):
  for row in evidence.values():
   if isinstance(row,dict) and {'path','bytes','sha256'}<=set(row):bind(row)
  for row in evidence.get('inputs',[]):bind(row)
 for p in (Path(__file__),HERE/'package.py',HERE/'stage.py',HERE/'record-v2.py',HERE/'freeze_163.py',ROOT/'docs/native-minecraft-world-1.64-build.md'):bind(base.binding(p))
 proof.update(realGameLaunchContractVerified=True,baselineLaunchGateValidatedAgainstActual163=True,baselineLaunchProof=baselineproof,performanceFinalLinkReference=base.binding(ROOT/'artifacts/minecraft-linked-session-1.64.json'),inheritedCompatibilityCounterCorrection=base.binding(ROOT/'artifacts/performance-session-metadata-1.64.json'),independentReview=base.binding(ROOT/'artifacts/performance-session-independent-review-v164-v1.json'),consoleReaderReference=base.binding(ROOT/'artifacts/minecraft-console-reader-reference-1.64-v2.json'),staticBindings=4433,vmMembersPreserved=507,vmMembersChanged=3,previousRuntimePayloadsPreserved=65,changedRuntimePayloads=1,addedProbePayloads=3,isolatedWorldDiagnostic=True,consoleTested=False,nativeTitleVerified=False,nativeGameplayVerified=False,performanceImprovementMeasured=False,jitEnabled=False)
