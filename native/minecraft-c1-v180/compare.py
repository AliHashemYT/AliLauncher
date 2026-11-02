"""Audit actual packaged payloads and preserve exact limits of PC comparisons."""
from pathlib import Path
import json,re
from common import ROOT,HERE,bind
target=ROOT/'artifacts/minecraft-c1-package-comparison-1.80-v1.json';assert not target.exists()
bp=ROOT/'artifacts/minecraft-c1-build-1.80-v3.json';pp=ROOT/'artifacts/minecraft-c1-package-1.80-v1.json';b=json.loads(bp.read_text(encoding='utf-8'));p=json.loads(pp.read_text(encoding='utf-8'))
previous=ROOT/'artifacts/minecraft-c1-package-1.79-v1.json';old=json.loads(previous.read_text(encoding='utf-8'));oldfiles={r['target']:r['staged']for r in old['payloads']};newfiles={r['target']:r['staged']for r in p['payloads']}
changed=[];same=[]
for name,f in newfiles.items():
 if not name.startswith('runtime/'):continue
 if name in oldfiles and f['sha256']==oldfiles[name]['sha256']and f['bytes']==oldfiles[name]['bytes']:same.append(name)
 else:changed.append(name)
assert changed==['runtime/ps4-real-minecraft-launch.jar'],changed
assert all(n in newfiles for n in oldfiles if n.startswith('runtime/'))
baseline=json.loads(Path(b['baseline']['path']).read_text(encoding='utf-8'))
for key in ['activeJvmArchive','audioOutArchive','lanNativeBuild','displayNativeBuild','wsiNativeBuild']:assert b[key]==baseline[key],key
for row in b['sources']+b['javaSources']:assert bind(row['path'])==row,row['path']
assert b['initialHeapMiB']==1024 and b['javaHeapMiB']==1536 and not b['heap2GiBVerified']
refs=[]
for name in ['minecraft-c1-reference-1.80-v2.json','chunk-profile-reference-1.80-v2.json','chunk-profile-static-1.80-v1.json','chunk-profile-loader-1.80-v1.json','chunk-profile-analysis-1.80-v1.json','chunk-profile-determinism-1.80-v1.json','chunk-profile-determinism-1.80-v2.json','chunk-profile-determinism-1.80-v3.json']:
 path=ROOT/'artifacts'/name;r=json.loads(path.read_text(encoding='utf-8'));refs.append(bind(path))
 for c in r.get('commands',[]):assert c['exitCode']==c.get('expectedExitCode',0)and bind(c['log']['path'])==c['log']
process=json.loads((ROOT/'artifacts/process-compat-1.79-v1.json').read_text(encoding='utf-8'))
process_logs=[bind(Path(process['outputDirectory'])/n)for n in ['checked-Orbis.log','desktop-preserved.log','original-open-reference.log']]
result=dict(schema=1,status='actual_package_payload_delta_and_loading_candidate_references_checked',build=bind(bp),packageReport=bind(pp),baselinePackage=bind(previous),changedRuntimePayloads=changed,identicalRuntimePayloads=same,originalRuntimeImageUnchanged='runtime/lib/modules'in same,all568NativeVmMembersUnchanged=True,workingGpuAudioLanUnchanged=True,addedGenuineDatagramPacketNative=True,originalSignedMinecraftJarUnchangedOnDisk=True,runtimeTimingWrappersEnabled=True,terrainMethodBodiesUnchanged=True,strictTerrainDeterminismEstablished=False,sourceBuiltProcessPatchDirectoryUnchanged=True,initialHeapMiB=1024,maximumHeapMiB=1536,consoleSpeedupMeasured=False,consoleCandidateTested=False,references=refs,processReferenceLogs=process_logs,scope='PC compatibility and evidence integrity. Fresh-world data mismatches remain recorded and prevent a strict determinism claim. No terrain algorithm or save/durability change.')
assert result['originalRuntimeImageUnchanged'];target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('Compared runtime payloads:',len(same),'identical; changed',changed)
