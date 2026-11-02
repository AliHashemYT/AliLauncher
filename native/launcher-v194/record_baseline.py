from common import ROOT,bind
from pathlib import Path
import json,re
front=Path('H:/PS4-Java-Builds/native-launcher-console-1.85/run-20261023T044349837512Z/receipt.json')
allruns=Path('H:/PS4-Java-Builds/minecraft-c1-console-1.85/all-20261023T044617968468Z/receipt.json')
backup=Path('H:/PS4-Java-Builds/launcher-preserved-1.85/run-20261023T044840092327Z/receipt.json')
f=json.loads(front.read_text());a=json.loads(allruns.read_text());sessions=[]
for row in a['sessions']:
 p=Path(row['report']);receipt=json.loads(p.read_text());directory=p.parent;logs=list(directory.glob('*minecraft.log'))
 text='\n'.join(x.read_text(errors='replace')for x in logs)
 sessions.append(dict(runId=row['runId'],evidence=bind(p),c1=row['c1'],title=row['title'],world=row['world'],normalOriginalGameStop='original_game_stop_observed' in text,officialDemoArgsConfirmedInFrozenSource=True,strictGameExitCertified=row['exit'],note='Fresh-loadexec may end before legacy summary creation; frontend lifecycle supplies separate handoff evidence.'))
result=dict(schema=1,frontend=bind(front),gameCollection=bind(allruns),instanceArchive=bind(backup),listedLiveInstanceDirectories=f['listedInstanceDirectories'],frontendEvents=[json.loads(x)for x in Path(f['files'][0]['local']['path']).read_text().splitlines()],sessions=sessions,frontendCryptographicProducerIdentity=False,sourceDemoAudit={'actualDemoFlag':True,'identity':'PS4JavaDemo offline UUID','accessToken':'empty','version':'1.20.1','originalSignedClientSha256':'56b71336d2b4fdffd197f56595b0da93e32a946f78f382a299b8f4b92758bb0f','ownershipVerified':False},physicalEvidenceLimits='One normal fresh-launcher return and a second game ticket are recorded. No physical Fabric, launcher USB input, account or native online-browser evidence exists yet.')
target=ROOT/'artifacts/native-launcher-baseline-1.85-evidence-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(target)
