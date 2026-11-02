"""Freeze this completed delivery and separately preserved physical180 evidence."""
from pathlib import Path
from datetime import datetime,timezone
import json,os
from common import ROOT,HERE,bind
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.81-v1.json';assert not target.exists()
 names=['minecraft-c1-build-1.81-v5.json','minecraft-c1-reference-1.81-v3.json','minecraft-c1-package-1.81-v1.json','minecraft-c1-delivery-1.81-v1.json','minecraft-c1-package-comparison-1.81-v1.json','game-performance-reference-1.81-v1.json','chunk-profile-static-1.81-v1.json','minecraft-c1-1.80-outcome-v1.json','minecraft-c1-1.80-preserved-v1.json']
 paths=[ROOT/'artifacts'/n for n in names];reports=[json.loads(p.read_text())for p in paths];b,r,p,d,c,game,static,outcome,preserved=reports
 assert r['build']==p['sourceSession']==bind(paths[0]);assert b['buildId']==p['buildId']==d['buildId'];assert p['package']==d['package']and d['transferVerified']and d['packageReadback']['sha256']==p['package']['sha256']
 assert c['originalRuntimeImageUnchanged']and c['workingGpuAudioLanUnchanged']
 files=set(paths)|{ROOT/'docs/native-orbiscraft-1.81.md'}
 for report in reports:
  for cmd in report.get('commands',[]):files.add(checked(cmd['log']));assert cmd['exitCode']==cmd.get('expectedExitCode',0)
 folders=[HERE,ROOT/'native/performance-v181',Path(b['outputDirectory']),Path(p['outputDirectory']),Path(game['outputDirectory']),Path(static['commands'][0]['log']['path']).parent,Path(r['commands'][0]['log']['path']).parent,Path(d['packageReadback']['path']).parent]
 for folder in folders:files.update(x for x in folder.rglob('*')if x.is_file()and'__pycache__'not in x.parts)
 for row in b['sources']+b['javaSources']+[b['activeJvmArchive'],b['audioOutArchive'],d['preservationIndex']]:files.add(checked(row))
 for s in outcome['sessions']:
  files.add(checked(s['receipt']));files.update(checked(row)for row in s['files'])
 kernel=checked(outcome['kernelCapture']);files.add(kernel);files.add(checked(json.loads(kernel.read_text())['log']))
 for row in preserved['backupFiles']:files.add(checked(row['local']))
 for x in c['processReferenceLogs']:files.add(checked(x))
 exactpath=ROOT/'artifacts/game-exact-target-reference-1.81-v1.json';exact=json.loads(exactpath.read_text());assert exact['build']==bind(paths[0]);files.add(exactpath);files.update(x for x in Path(exact['outputDirectory']).rglob('*')if x.is_file())
 for cmd in exact['commands']:assert cmd['exitCode']==0;files.add(checked(cmd['log']))
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.81')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 index=out/'completed-output-index.json';rows=[bind(x)for x in sorted(files)];index.write_text(json.dumps(dict(schema=1,files=rows,ancestor=bind(ROOT/'artifacts/minecraft-c1-handoff-1.80-v1.json')),indent=2)+'\n')
 result=dict(schema=1,status='focused_palette_cache_graphics_guard_gameplay_timings_delivered_physical181_pending',appVersion='1.81',buildId=b['buildId'],package=p['package'],remotePath=d['remotePath'],delivery=bind(paths[3]),build=bind(paths[0]),reference=bind(paths[1]),comparison=bind(paths[4]),physical180Evidence=bind(paths[7]),saveBackup=bind(paths[8]),completedOutputIndex=bind(index),all568NativeVmMembersUnchanged=True,workingGpuAudioLanUnchanged=True,heapMaximumMiB=1536,heapInitialMiB=1024,processors=4,consoleCandidateTested=False,heap2GiBSafe=False,physicalWorldEntrySpeedupMeasured=False,PCSavedWorldAndPaletteReferencesPassed=True,FabulousUnsupportedAndBlocked=True,originalSavesOverwritten=False,remoteConsoleControlled=False,forcedCloseCrashResolved=False)
 target.write_text(json.dumps(result,indent=2)+'\n')
 for row in rows:
  if Path(row['path']).stat().st_mode&0o222:os.chmod(row['path'],0o444)
 os.chmod(index,0o444);os.chmod(target,0o444);print(json.dumps(dict(report=str(target),remote=d['remotePath'],sha256=p['package']['sha256'],frozenFiles=len(rows))))
if __name__=='__main__':main()
