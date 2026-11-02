"""Freeze complete validated delivery and separately preserved physical evidence."""
from pathlib import Path
from datetime import datetime,timezone
import json,os
from common import ROOT,HERE,bind
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.80-v1.json';assert not target.exists()
 names=['minecraft-c1-build-1.80-v3.json','minecraft-c1-reference-1.80-v2.json','minecraft-c1-package-1.80-v1.json','minecraft-c1-delivery-1.80-v1.json','minecraft-c1-1.79-outcome-v2.json','minecraft-c1-1.79-preserved-v1.json','process-compat-1.79-v1.json','minecraft-heap-host-1.78-v1.json','minecraft-c1-package-comparison-1.80-v1.json']
 paths=[ROOT/'artifacts'/n for n in names];reports=[json.loads(p.read_text(encoding='utf-8'))for p in paths];b,r,p,d,outcome,preserved,process,host,comparison=reports
 assert r['build']==p['sourceSession']==bind(paths[0]);assert b['buildId']==p['buildId']==d['buildId'];assert d['transferVerified']and p['package']==d['package'];assert p['package']['sha256']==d['packageReadback']['sha256']
 assert comparison['originalRuntimeImageUnchanged']and comparison['workingGpuAudioLanUnchanged']
 files={p.resolve()for p in paths};files.add((ROOT/'docs/native-orbiscraft-1.80.md').resolve())
 for row in [b['executable'],b['activeJvmArchive'],b['audioOutArchive'],b['observerJar'],p['package'],d['packageReadback'],d['preservationIndex'],d['initialDisplayConfig']]+b['sources']+b['javaSources']+comparison['processReferenceLogs']:files.add(checked(row))
 for report in reports:
  for c in report.get('commands',[]):files.add(checked(c['log']));assert c['exitCode']==c.get('expectedExitCode',0)
 for folder in [HERE,Path(b['outputDirectory']),Path(p['outputDirectory']),Path(process['outputDirectory']),Path(r['commands'][0]['log']['path']).parent]:files.update(p.resolve()for p in folder.rglob('*')if p.is_file()and'__pycache__'not in p.parts)
 for session in outcome['sessions']:
  receipt=checked(session['receipt']);files.add(receipt)
  for row in json.loads(receipt.read_text(encoding='utf-8'))['files']:files.add(checked(row))
 for row in preserved['backupFiles']:files.add(checked(row['local']))
 failure_path=ROOT/'artifacts/minecraft-c1-1.78-outcome-v1.json';files.add(failure_path);failure=json.loads(failure_path.read_text(encoding='utf-8'))
 for key in ['receipt','kernelCapture','symbolizedKernel']:files.add(checked(failure[key]))
 for row in failure['files']:files.add(checked(row))
 kernel=json.loads(checked(failure['kernelCapture']).read_text(encoding='utf-8'));files.add(checked(kernel['log']))
 refpath=ROOT/'artifacts/bootstrap-directory-reference-1.79-v1.json';files.add(refpath);ref=json.loads(refpath.read_text(encoding='utf-8'))
 files.update(x.resolve()for x in Path(ref['outputDirectory']).rglob('*')if x.is_file())

 for receipt in Path('D:/PS4-Java-Builds/minecraft-c1-console-1.79').glob('klog-20261022T1850*/receipt.json'):
  files.add(receipt.resolve());content=json.loads(receipt.read_text(encoding='utf-8'))
  if 'log'in content:files.add(checked(content['log']))
 for refname in [x.name for x in (ROOT/'artifacts').glob('chunk-profile-*.json')]+['world-save-inventory-1.79-v1.json','minecraft-c1-1.79-frame-intervals-v1.json']:
  rp=ROOT/'artifacts'/refname;files.add(rp.resolve());rr=json.loads(rp.read_text(encoding='utf-8'))
  if rr.get('outputDirectory'):files.update(f.resolve()for f in Path(rr['outputDirectory']).rglob('*')if f.is_file())
  for c in rr.get('commands',[]):files.add(checked(c['log']))
 files.update(f.resolve()for f in (ROOT/'native/world-loading-v180').rglob('*')if f.is_file()and '__pycache__'not in f.parts)
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.80')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);rows=[bind(p)for p in sorted(files)];index=out/'completed-output-index.json';index.write_text(json.dumps(dict(schema=1,files=rows,ancestorHandoff=bind(ROOT/'artifacts/minecraft-c1-handoff-1.79-v1.json')),indent=2)+'\n',encoding='utf-8')
 result=dict(schema=1,status='loading_profile_GC_candidate_and_datagram_repair_delivered_physical_test_pending',appVersion='1.80',buildId=b['buildId'],remotePath=d['remotePath'],package=p['package'],readbackSha256=d['packageReadback']['sha256'],build=bind(paths[0]),reference=bind(paths[1]),packageReport=bind(paths[2]),delivery=bind(paths[3]),physical179Evidence=bind(paths[4]),saveBackup=bind(paths[5]),completedOutputIndex=bind(index),all568NativeVmMembersUnchanged=True,workingAudioGpuLanUnchanged=True,consoleBaseline1080FramebufferAndScanoutVerified=True,heapMaximumMiB=1536,heapInitialMiB=1024,processors=4,consoleCandidateTested=False,heap2GiBSafe=False,worldEntrySpeedupOnConsoleMeasured=False,forcedCloseErrorResolved=False,originalSavesOverwritten=False,remoteConsoleControlled=False,physical178Failure=bind(failure_path),bootstrapDirectoryReference=bind(refpath),requiresNativeBootstrapZip=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 for row in rows:os.chmod(row['path'],0o444)
 os.chmod(index,0o444);os.chmod(target,0o444);print(json.dumps(dict(report=str(target),remote=d['remotePath'],sha256=p['package']['sha256'],frozenFiles=len(rows))))
if __name__=='__main__':main()
