"""Freeze the delivered candidate and separate physical baseline from PC verification."""
from pathlib import Path
from datetime import datetime,timezone
import json,os
from build import ROOT,HERE,bind,checked
def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.75-v1.json';assert not target.exists()
 paths=[ROOT/'artifacts'/n for n in ['minecraft-c1-build-1.75-v3.json','minecraft-c1-reference-1.75-v2.json','minecraft-c1-package-1.75-v3.json','minecraft-c1-delivery-1.75-v2.json','minecraft-c1-1.74-outcome-v1.json','minecraft-c1-1.74-preserved-v1.json','lan-native-build-1.75-v3.json','lan-native-reference-1.75-v2.json','display-native-1.75-v3.json','fps-gl-reference-1.75-v1.json']]
 b,r,p,d,o,s,lan,lr,display,fps=[json.loads(x.read_text())for x in paths]
 assert r['build']==p['sourceSession']==bind(paths[0]);assert b['buildId']==p['buildId']==d['buildId'];assert d['transferVerified']
 assert p['package']==d['package'] and p['package']['sha256']==d['packageReadback']['sha256']
 for row in [b['executable'],b['activeJvmArchive'],b['audioOutArchive'],p['package'],d['packageReadback'],b['observerJar'],lan['archive'],display['archive']]:checked(row)
 parent=json.loads(checked(b['baseline']).read_text());assert parent['activeJvmArchive']==b['activeJvmArchive'] and parent['audioOutArchive']==b['audioOutArchive']
 for row in b['sources']+b['javaSources']:checked(row)
 for rr in [b,r,p,lan,lr,display,fps]:
  for c in rr['commands']:checked(c['log']);assert c['exitCode']==c.get('expectedExitCode',0)
 payloads={x['target']:x for x in p['payloads']}
 for name,row in b['minecraftLaunchPayloads'].items():assert payloads[name]['actualBytes']==row['bytes']and payloads[name]['actualSha256']==row['sha256']
 assert len(o['runs'])==4 and len(s['sessions'])==4 and len(s['backupFiles'])==30
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.75')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 files={x.resolve()for x in paths};files.add((ROOT/'docs/native-orbiscraft-1.74-baseline-and-1.75.md').resolve())
 folders=[HERE,Path(b['outputDirectory']),Path(p['outputDirectory']),Path(r['commands'][0]['log']['path']).parent,Path(lan['outputDirectory']),Path(lr['outputDirectory']),Path(display['outputDirectory']),Path(fps['commands'][0]['log']['path']).parent]
 for folder in folders:files.update(x.resolve()for x in folder.rglob('*')if x.is_file()and '__pycache__'not in x.parts)
 for row in r['componentReferences']:
  path=checked(row);files.add(path);component=json.loads(path.read_text())
  for c in component.get('commands',[]):
   checked(c['log']);assert c['exitCode']==c.get('expectedExitCode',0);files.add(Path(c['log']['path']).resolve())
  directory=component.get('outputDirectory')
  if directory:files.update(x.resolve()for x in Path(directory).rglob('*')if x.is_file()and '__pycache__'not in x.parts)
 for run in o['runs']:
  receipt=checked(run['receipt']);raw=json.loads(receipt.read_text());files.add(receipt)
  for row in raw['files']:checked(row);files.add(Path(row['path']).resolve())
 for row in s['backupFiles']:checked(row['local']);files.add(Path(row['local']['path']).resolve())
 if o['baselinePhoto']:files.add(checked(o['baselinePhoto']))
 rows=[bind(x)for x in sorted(files)];index=out/'completed-output-index.json';index.write_text(json.dumps(dict(schema=1,files=rows,ancestorHandoff=bind(ROOT/'artifacts/minecraft-c1-handoff-1.74-v1.json')),indent=2)+'\n')
 report=dict(schema=1,status='focused_gameplay_improvement_candidate_delivered_console_test_pending',appVersion='1.75',buildId=b['buildId'],remotePath=d['remotePath'],package=p['package'],fullReadbackSha256=d['packageReadback']['sha256'],build=bind(paths[0]),reference=bind(paths[1]),packageReport=bind(paths[2]),delivery=bind(paths[3]),physical174Baseline=bind(paths[4]),savesBackup=bind(paths[5]),componentReferences=[bind(x)for x in paths[6:]],completedOutputIndex=bind(index),all568JvmArchiveMembersUnchanged=True,workingAudioLibraryByteIdentical=True,originalMinecraftAndSavesChanged=False,actualLanBodyChecks=45,actualGlfwChecks=152,actualInputChecks=82,actualOverlayGlChecks=26,videoGenerationChecks=86,actualIoChecks=r['actualIoChecks'],newConfigCases=r['newConfigCases'],legacyProbesDefault=False,gameplayTimer=False,console174GameplayAndAudioUserVerified=True,console175Tested=False,lanFixedOnConsole=False,higherResolutionsVerifiedOnConsole=False,nativeHeapActualLimitKnown=False,worldEntrySpeedupMeasured=False,forcedCloseErrorResolved=False,consoleControlled=False,nextAction='Manual install once. Check existing world, LAN publication, optional F7, sustained controls/audio, Save and Quit/reload/normal Quit. Check resolution/fullscreen after saving. Collect every run separately; no save reset.')
 target.write_text(json.dumps(report,indent=2)+'\n')
 for row in rows:os.chmod(row['path'],0o444)
 os.chmod(index,0o444);os.chmod(target,0o444)
 print(json.dumps(dict(report=str(target),remote=d['remotePath'],sha256=p['package']['sha256'],frozenFiles=len(rows))))
if __name__=='__main__':main()
