from pathlib import Path
from datetime import datetime,timezone
import json,os
from common import ROOT,HERE,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.83-v1.json';assert not target.exists()
 names=['minecraft-c1-build-1.83-v2.json','minecraft-c1-reference-1.83-v1.json','minecraft-c1-package-1.83-v1.json','minecraft-c1-package-comparison-1.83-v1.json','minecraft-c1-delivery-1.83-v1.json','minecraft-c1-1.82-outcome-v1.json']
 paths=[ROOT/'artifacts'/n for n in names];b,r,p,c,d,e=[json.loads(x.read_text())for x in paths]
 assert r['build']==p['sourceSession']==bind(paths[0])and p['package']==d['package']and d['transferVerified']
 assert d['packageReadback']['sha256']==p['package']['sha256']and not c['changedRuntimePayloads']
 files=set(paths)|{ROOT/'docs/native-orbiscraft-1.83.md'}
 folders=[HERE,Path(b['outputDirectory']),Path(r['outputDirectory']),Path(p['outputDirectory']),Path(d['packageReadback']['path']).parent]
 for folder in folders:files.update(x for x in folder.rglob('*')if x.is_file()and'__pycache__'not in x.parts)
 for report in [b,r,p]:
  for step in report['commands']:assert step['exitCode']==step.get('expectedExitCode',0)and bind(step['log']['path'])==step['log']
 for row in b['sources']+b['javaSources']:assert bind(row['path'])==row
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.83')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 index=out/'completed-output-index.json';rows=[bind(x)for x in sorted(files)];index.write_text(json.dumps(dict(schema=1,files=rows,ancestor=bind(ROOT/'artifacts/minecraft-c1-handoff-1.82-v1.json')),indent=2)+'\n')
 result=dict(schema=1,status='profile_contract_fix_and_unchanged_2GiB_experiment_delivered_console_pending',appVersion='1.83',buildId=b['buildId'],package=p['package'],remotePath=d['remotePath'],delivery=bind(paths[4]),reference=bind(paths[1]),physical182Evidence=bind(paths[5]),completedOutputIndex=bind(index),heapMaximumMiB=2048,heapInitialMiB=1024,allRuntimePayloadsByteIdentical182=True,originalSavesOverwritten=False,consoleCandidateTested=False,heap2GiBSafe=False)
 target.write_text(json.dumps(result,indent=2)+'\n')
 # Only this additive version/new output is frozen. Prior inputs remain untouched.
 for row in rows:
  path=Path(row['path'])
  if path.stat().st_mode&0o222:os.chmod(path,0o444)
 os.chmod(index,0o444);os.chmod(target,0o444);print(json.dumps(dict(report=str(target),frozenFiles=len(rows),remote=d['remotePath'])))
if __name__=='__main__':main()
