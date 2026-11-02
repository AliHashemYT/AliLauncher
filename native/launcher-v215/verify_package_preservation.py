"""Compare extracted candidate payloads with delivered214; never touch console data."""
from common import ROOT,bind
from pathlib import Path
import json,zipfile

oldpath=ROOT/'artifacts/native-launcher-package-2.14-v1.json';newpath=ROOT/'artifacts/native-launcher-package-2.15-v1.json'
target=ROOT/'artifacts/launcher-package-preservation-2.15-v1.json';assert not target.exists()
old=json.loads(oldpath.read_text());new=json.loads(newpath.read_text())
before={r['target']:r['actualSha256']for r in old['payloads']if not r['target'].startswith('sources/')}
after={r['target']:r['actualSha256']for r in new['payloads']if not r['target'].startswith('sources/')}
added=sorted(after.keys()-before.keys());removed=sorted(before.keys()-after.keys());changed=sorted(n for n in before.keys()&after.keys()if before[n]!=after[n])
templatePath=ROOT/'artifacts/launcher-standard-template-2.15-v1.json';template=json.loads(templatePath.read_text());assert not removed and added==sorted(x['packagePath']for x in template['files'])
assert changed==['C1-TEST-README.txt','c1-payload-manifest.json','c1-test-metadata.json','eboot.bin','runtime/ps4-real-minecraft-launch.jar','sce_sys/param.sfo']
mods=[n for n in after if '/mods/'in n and n.endswith('.jar')];assert len(mods)==49 and all(before[n]==after[n]for n in mods)
out=Path(new['outputDirectory'])/'extracted/uroot';jar=out/'runtime/ps4-real-minecraft-launch.jar'
with zipfile.ZipFile(jar)as z:
 names=z.namelist();assert 'org/ps4java/launch/UploadRingPolicy.class'in names
 assert not any(n.startswith(('org/lwjgl/','net/minecraft/','fabric/net/raphimc/'))or 'RingReference'in n for n in names)
bpath=ROOT/'artifacts/native-launcher-build-2.15-v1.json';b=json.loads(bpath.read_text());assert new['sourceSession']==bind(bpath)
for r in b['sources']+b['javaSources']:assert bind(r['path'])==r,'Consumed source changed'
oldb=json.loads((ROOT/'artifacts/native-launcher-build-2.14-v1.json').read_text())
links=lambda x:[s for s in next(c['command']for c in x['commands']if '-pie'in c['command'])if s.endswith('.a')]
demand=json.loads(Path(b['gpuDemandPolicy']['path']).read_text());assert links(b)==links(oldb) and b['gpuDemandPolicy']==oldb['gpuDemandPolicy']
target.write_text(json.dumps(dict(schema=1,baseline=bind(oldpath),candidate=bind(newpath),nonSourcePayloadAdded=added,nonSourcePayloadRemoved=removed,nonSourcePayloadChanged=changed,modJarsIdentical=49,nativeArchivesByteIdenticalTo214=True,standardTemplate=bind(templatePath),gpuDemandPolicy=b['gpuDemandPolicy'],finalConsumedSourcesStillMatch=True,fixtureClassesExcluded=True,consoleResultsClaimed=False),indent=2)+'\n');print(target)
