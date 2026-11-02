"""Freeze the delivered candidate and its exact physical baseline/evidence."""
from pathlib import Path
from datetime import datetime,timezone
import json,os
from build import ROOT,HERE,bind,checked
def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.77-v1.json';assert not target.exists()
 names=['minecraft-c1-build-1.77-v1.json','minecraft-c1-reference-1.77-v1.json','minecraft-c1-package-1.77-v1.json','minecraft-c1-delivery-1.77-v1.json','minecraft-c1-1.75-outcome-v1.json','minecraft-c1-1.75-preserved-v1.json','minecraft-c1-1.75-history-v1.json','wsi-native-1.76-v2.json','display-native-1.76-v3.json','minecraft-c1-reference-1.77-v1.json']
 paths=[ROOT/'artifacts'/n for n in names];b,r,p,d,o,s,h,w,display,components=[json.loads(x.read_text(encoding='utf-8'))for x in paths]
 assert r['build']==p['sourceSession']==bind(paths[0]);assert b['buildId']==p['buildId']==d['buildId'];assert d['transferVerified'];assert p['package']==d['package']and p['package']['sha256']==d['packageReadback']['sha256']
 for row in [b['executable'],b['activeJvmArchive'],b['audioOutArchive'],b['observerJar'],p['package'],d['packageReadback'],display['archive'],w['archive']]:checked(row)
 prior=json.loads(checked(b['baseline']).read_text(encoding='utf-8'));assert b['activeJvmArchive']==prior['activeJvmArchive']and b['audioOutArchive']==prior['audioOutArchive']and b['minecraftLaunchPayloads']==prior['minecraftLaunchPayloads']
 for row in b['sources']+b['javaSources']:checked(row)
 for report in [b,r,p,display,components]:
  for c in report.get('commands',[]):checked(c['log']);assert c['exitCode']==c.get('expectedExitCode',0)
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.77')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 files={x.resolve()for x in paths};files.add((ROOT/'artifacts/minecraft-c1-1.76-outcome-v1.json').resolve());files.update(checked(row) for row in [d['preservationIndex'],d['packageReadback'],d['initialDisplayConfig']]);files.add((ROOT/'artifacts/minecraft-c1-package-comparison-1.77-v1.json').resolve());files.add((ROOT/'docs/native-orbiscraft-1.76-regression-and-1.77.md').resolve())
 for folder in [HERE,Path(b['outputDirectory']),Path(p['outputDirectory']),Path(w['outputDirectory']),Path(display['outputDirectory']),Path(r['commands'][0]['log']['path']).parent]:files.update(x.resolve()for x in folder.rglob('*')if x.is_file()and'__pycache__'not in x.parts)
 for run in o['runs']:
  path=checked(run['receipt']);files.add(path);raw=json.loads(path.read_text(encoding='utf-8'))
  for row in raw['files']:files.add(checked(row))
 for report in [s,h]:
  for row in report['backupFiles']:files.add(checked(row['local']))
 for row in [o['kernelCapture'],o['aggregate']]:
  path=checked(row);files.add(path);content=json.loads(path.read_text(encoding='utf-8'))
  if 'log'in content:files.add(checked(content['log']))
 failure=json.loads((ROOT/'artifacts/minecraft-c1-1.76-outcome-v1.json').read_text(encoding='utf-8'))
 for run in failure['runs']:
  files.add(checked(run['receipt']))
  for row in run['files']:files.add(checked(row))
 for row in [failure['inventory'],failure['kernel'],failure['linkedCallGraph']]:
  path=checked(row);files.add(path)
  if row==failure['kernel']:files.add(checked(json.loads(path.read_text(encoding='utf-8'))['log']))
 rows=[bind(x)for x in sorted(files)];index=out/'completed-output-index.json';index.write_text(json.dumps(dict(schema=1,files=rows,ancestorHandoff=bind(ROOT/'artifacts/minecraft-c1-handoff-1.76-v1.json')),indent=2)+'\n',encoding='utf-8')
 result=dict(schema=1,status='focused_display_recovery_and_profiling_candidate_delivered_console_test_pending',appVersion='1.77',buildId=b['buildId'],remotePath=d['remotePath'],package=p['package'],fullReadbackSha256=d['packageReadback']['sha256'],build=bind(paths[0]),reference=bind(paths[1]),packageReport=bind(paths[2]),delivery=bind(paths[3]),physical175Baseline=bind(paths[4]),saveBackup=bind(paths[5]),completedOutputIndex=bind(index),all568JvmArchiveMembersUnchanged=True,workingAudioAndLanUnchanged=True,originalMinecraftAndSavesChanged=False,console175LanJoinedFromWindowsUserVerified=True,console175AudioUserVerified=True,console176Tested=False,higherResolutionImageVerifiedOnConsole=False,heap2GiBVerified=False,worldEntrySpeedupMeasured=False,forcedCloseErrorResolved=False,initialDisplayConfig=d['initialDisplayConfig'],requestedInitialFramebuffer=d['requestedInitialFramebuffer'],consoleControlled=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 for row in rows:os.chmod(row['path'],0o444)
 os.chmod(index,0o444);os.chmod(target,0o444);print(json.dumps(dict(report=str(target),remote=d['remotePath'],sha256=p['package']['sha256'],frozenFiles=len(rows))))
if __name__=='__main__':main()
