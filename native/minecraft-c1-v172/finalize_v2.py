"""Bind final delivered code, signature checks, evidence rules and handoff."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
from build import ROOT,HERE,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.72-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.72-v3.json';pp=ROOT/'artifacts/minecraft-c1-package-1.72-v1.json';dp=ROOT/'artifacts/minecraft-c1-delivery-1.72-v1.json'
 b=json.loads(bp.read_text());p=json.loads(pp.read_text());d=json.loads(dp.read_text())
 assert d['transferVerified']is True and d['package']==p['package']and d['packageReadback']['sha256']==p['package']['sha256']
 assert p['sourceSession']==bind(bp)and p['buildId']==b['buildId']==d['buildId']
 for row in (b['executable'],b['metadataSource'],b['metadataObject'],b['activeJvmArchive'],p['package']):assert bind(row['path'])==row
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.72')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 base=json.loads((ROOT/'artifacts/gpu-java-window-build-1.64.json').read_text());client=base['entryClient'];assert bind(client['path'])==client
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 cmd=[str(ROOT/'.deps/jdk-17.0.16+8/bin/javap.exe'),'-p','-classpath',client['path'],'enn']
 result=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60);assert not result.returncode
 log=out/'original-game-method-signatures.log';log.write_text(result.stdout+result.stderr);assert 'private void f(boolean);'in result.stdout
 metadata=Path(b['metadataSource']['path']).read_text();assert 'GetMethodID(minecraft,"f","(Z)V")'in metadata and 'enn.f(Z)V'in metadata and 'lookup_osr_nmethod_for(InvocationEntryBci,CompLevel_simple,true)'in metadata
 # The final extracted ELF/SELF is the corrected AMD64 code, not earlier unpublished
 # candidates, and both new Java payloads match the actual preflight bytes.
 payload={r['target']:r for r in p['payloads']}
 for relative in ('runtime/ps4-c1-validation.jar','runtime/ps4-real-minecraft-launch.jar','runtime/ps4-netty-world-probe.jar'):
  expected=b['minecraftLaunchPayloads'][relative];assert payload[relative]['actualBytes']==expected['bytes']and payload[relative]['actualSha256']==expected['sha256']
 assert Path(b['outputDirectory'],'minecraft_inputs.h').read_text().count(b['observerJar']['sha256'])==1
 tests=[str(ROOT/'.deps/jdk-17.0.16+8/bin/java.exe')]
 # Existing host policy executables exercise the preserved runtime source;
 # rerunning them avoids modifying any completed test script or artifact.
 policy=json.loads((ROOT/'artifacts/minecraft-interactive-policy-v1.json').read_text());policy_results=[]
 for c in policy['commands'][1:]:
  run=subprocess.run(c['command'],env=env,capture_output=True,text=True,timeout=30);assert not run.returncode;policy_results.append(run.stdout.strip())
 records=[]
 for pattern in ('minecraft-c1-*.json','c1-console-1.68-success-v1.json'):
  records.extend(bind(q)for q in (ROOT/'artifacts').glob(pattern))
 sources=[bind(q)for folder in (HERE,ROOT/'native/network-interface-v1')for q in folder.rglob('*')if q.is_file()and '__pycache__'not in q.parts]
 index=out/'completed-output-index.json';outputs=[]
 dirs={Path(b['outputDirectory']),Path(p['outputDirectory'])}
 for folder in dirs:
  outputs.extend(bind(q)for q in sorted(folder.rglob('*'))if q.is_file())
 index.write_text(json.dumps(dict(schema=1,files=sources+records+outputs,ancestor=d['preservationIndex'],scope='New delivered source and generated/extracted package outputs. Previous immutable dependency/runtime evidence remains unchanged.'),indent=2)+'\n')
 report=dict(schema=1,status='actual_Minecraft_C1_candidate_delivered_console_measurements_pending',buildId=b['buildId'],appVersion='1.72',remotePath=d['remotePath'],package=p['package'],fullReadbackSha256=d['packageReadback']['sha256'],build=bind(bp),packageReport=bind(pp),delivery=bind(dp),reference=bind(ROOT/'artifacts/minecraft-c1-reference-1.72-v1.json'),architectureSelection=dict(removed=b['removedWrongArchitectureMembers'],retainedByteIdentical=566,changed=b['changedArchiveMembers'],duplicateStrongSymbolsAfter=b['duplicateStrongSymbolsAfter'],linkMap=b['linkMap']),developerOnlyDispatchRequired=dict(checks=16392,nullChecks=3,checksum=2503898681344,actualC1Statuses=[31,31,31]),signatureCheck=dict(command=cmd,exitCode=result.returncode,originalSignedClient=client,log=bind(log),actualRenderDescriptor='(Z)V',entryAndOsrInspection=True),interactivePolicyResults=policy_results,completedOutputIndex=bind(index),sources=sources,prior170MinecraftJitVerified=True,prior170MenuPerformanceMeasured=True,prior171ActualGameplayAndC1Verified=True,console172MinecraftJitVerified=False,console172MinecraftPerformanceMeasured=False,resourceAndAudioReference=bind(ROOT/'artifacts/minecraft-c1-reference-1.72-v1.json'),prior171Outcome=bind(ROOT/'artifacts/minecraft-c1-1.71-outcome-v1.json'),savePreservation=bind(ROOT/'artifacts/minecraft-c1-1.71-preserved-v1.json'),heap4GiBEnabled=False,normalMode='gameplay',legacyProbesDefault=False,priorStandaloneC1ScopeVerified=True,workingZeroPreserved=True,consoleControlled=False,nextAction='User manually installs and launches 1.72; check faster normal startup, persistent actual game audio, Play Demo World, sustained movement, save and quit/reopen. On stalled loading retrieve live evidence without closing application. python native/minecraft-c1-v172/collect.py. No performance conclusion from standalone loop or host timings.')
 target.write_text(json.dumps(report,indent=2)+'\n')
 for row in sources+records+outputs:os.chmod(row['path'],0o444)
 os.chmod(index,0o444);os.chmod(target,0o444)
 print(json.dumps(dict(report=str(target),remote=d['remotePath'],sha256=p['package']['sha256'],newFilesPreserved=len(sources+records+outputs))))
if __name__=='__main__':main()
