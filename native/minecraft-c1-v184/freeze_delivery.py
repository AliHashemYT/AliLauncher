"""Preserve new candidate/evidence only; never change earlier completed versions."""
from pathlib import Path
from datetime import datetime,timezone
import json,os
from common import ROOT,HERE,bind
def checked(row):
 assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.84-v1.json';assert not target.exists()
 names=['minecraft-c1-build-1.84-v7.json','minecraft-c1-reference-1.84-v2.json','minecraft-c1-package-1.84-v1.json','minecraft-c1-package-comparison-1.84-v1.json','minecraft-c1-delivery-1.84-v1.json','minecraft-c1-1.83-outcome-v1.json','minecraft-c1-1.83-preserved-v1.json','chunk-stream-profile-1.84-v1.json','chunk-stream-control-profile-1.84-v1.json','mesh-cache-reference-1.84-v5.json','chunk-stream-verifier-1.84-v5.json','chunk-stream-reference-1.84-v4.json','game-exact-target-reference-1.84-v2.json','minecraft-c1-evidence-reference-1.84-v1.json']
 paths=[ROOT/'artifacts'/n for n in names];reports=[json.loads(p.read_text())for p in paths];b,r,p,c,d,e,preserved=reports[:7]
 assert r['build']==p['sourceSession']==bind(paths[0])and p['package']==d['package']and d['transferVerified']
 assert d['packageReadback']['sha256']==p['package']['sha256']and c['changedRuntimePayloads']==['runtime/ps4-real-minecraft-launch.jar']
 assert b['buildId']==p['buildId']==d['buildId']
 files=set(paths)|{ROOT/'docs/native-orbiscraft-1.84.md'}
 folders=[HERE,Path(b['outputDirectory']),Path(r['outputDirectory']),Path(p['outputDirectory']),Path(d['packageReadback']['path']).parent]
 for report in reports:
  if report.get('outputDirectory'):folders.append(Path(report['outputDirectory']))
  for cmd in report.get('commands',[]):
   assert cmd['exitCode']==cmd.get('expectedExitCode',0);files.add(checked(cmd['log']))
 for row in b['sources']+b['javaSources']:files.add(checked(row))
 for s in e['sessions']:
  receipt=checked(s['receipt']);files.add(receipt);files.update(checked(row)for row in s['files'])
 kernel=checked(e['kernelCapture']);files.add(kernel);files.add(checked(json.loads(kernel.read_text())['log']))
 for row in preserved['backupFiles']:files.add(checked(row['local']))
 # Bind profile local inputs and complete transfer receipts; remote worlds remain separate.
 def walk(value):
  if isinstance(value,dict):
   if set(['path','bytes','sha256']).issubset(value):files.add(checked({k:value[k]for k in ['path','bytes','sha256']}))
   else:
    for child in value.values():walk(child)
  elif isinstance(value,list):
   for child in value:walk(child)
 for report in reports[6:9]:walk(report)
 for folder in folders:files.update(x for x in folder.rglob('*')if x.is_file()and'__pycache__'not in x.parts)
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 rows=[bind(x)for x in sorted(files)];index=out/'completed-output-index.json'
 index.write_text(json.dumps(dict(schema=1,files=rows,ancestor=bind(ROOT/'artifacts/minecraft-c1-handoff-1.83-v1.json')),indent=2)+'\n')
 result=dict(schema=1,status='mesh_cache_optimization_and_sampled_chunk_latency_delivered_physical_test_pending',appVersion='1.84',buildId=b['buildId'],package=p['package'],remotePath=d['remotePath'],delivery=bind(paths[4]),build=bind(paths[0]),reference=bind(paths[1]),comparison=bind(paths[3]),physical183Evidence=bind(paths[5]),saveBackup=bind(paths[6]),completedOutputIndex=bind(index),all568NativeVmMembersUnchanged=True,workingGpuAudioLanUnchanged=True,javaHeapMaximumMiB=2048,initialHeapMiB=1024,reportedProcessors=4,physical183OneSavedGameplaySessionVerified=True,physical183ReopenUserReported=True,physical183ReopenLogObserved=False,physical183LanPeerObserved=False,consoleCandidateTested=False,physicalPerformanceGainProven=False,firstDrawIsPixelVisibility=False,originalSavesOverwritten=False,remoteConsoleControlled=False,forcedCloseCrashResolved=False,publicRedistributionReady=False)
 target.write_text(json.dumps(result,indent=2)+'\n')
 # Skip inherited read-only inputs; only freeze writable new evidence and outputs.
 for row in rows:
  path=Path(row['path'])
  if path.stat().st_mode&0o222:os.chmod(path,0o444)
 os.chmod(index,0o444);os.chmod(target,0o444)
 print(json.dumps(dict(report=str(target),files=len(rows),remote=d['remotePath'],sha256=p['package']['sha256'])))
if __name__=='__main__':main()
