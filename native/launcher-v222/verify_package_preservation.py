"""Compare extracted legacy candidate with delivered 2.15; never touch console data."""
from common import ROOT,bind
from pathlib import Path
import json,zipfile

oldpath=ROOT/'artifacts/native-launcher-package-2.21-v2.json';newpath=ROOT/'artifacts/native-launcher-package-2.22-v2.json'
target=ROOT/'artifacts/launcher-package-preservation-2.22-v2.json';assert not target.exists()
old=json.loads(oldpath.read_text());new=json.loads(newpath.read_text())
before={r['target']:r['actualSha256']for r in old['payloads']if not r['target'].startswith('sources/')}
after={r['target']:r['actualSha256']for r in new['payloads']if not r['target'].startswith('sources/')}
added=sorted(after.keys()-before.keys());removed=sorted(before.keys()-after.keys());changed=sorted(n for n in before.keys()&after.keys()if before[n]!=after[n])
templatePath=ROOT/'artifacts/launcher-standard-template-2.15-v1.json';template=json.loads(templatePath.read_text())
legacyPath=ROOT/'artifacts/launcher-legacy-payloads-2.22-v2.json';legacy=json.loads(legacyPath.read_text())
assert not legacy['proprietaryMinecraftContentIncluded'] and not legacy['optifineIncluded'] and not legacy['physicalPS4Verified']
assert not removed and added==['runtime/legacy189/headless-geometry/java/awt/Dimension.class','runtime/legacy189/headless-geometry/java/awt/Insets.class','runtime/legacy189/headless-geometry/java/awt/Rectangle.class']
for name,payload in legacy['payloads'].items():assert bind(payload['path'])==payload and after[name]==payload['sha256'],name
for payload in template['files']:
 name=payload['packagePath'];assert name in before and before[name]==after[name],name
assert changed==['C1-TEST-README.txt','c1-payload-manifest.json','c1-test-metadata.json','eboot.bin','runtime/ps4-real-minecraft-launch.jar','sce_sys/param.sfo']
mods=[n for n in after if '/mods/'in n and n.endswith('.jar')];assert len(mods)==49 and all(before[n]==after[n]for n in mods)
out=Path(new['outputDirectory'])/'extracted/uroot';jar=out/'runtime/ps4-real-minecraft-launch.jar'
with zipfile.ZipFile(jar)as z:
 names=z.namelist();assert 'org/ps4java/launch/UploadRingPolicy.class'in names
 assert all(n in names for n in ['org/ps4java/launch/LegacyGame.class','org/ps4java/legacy189/Legacy189Content.class','org/ps4java/forge189/Forge189Content.class'])
 assert not any(n.startswith(('org/lwjgl/','net/minecraft/','fabric/net/raphimc/'))or any(fixture in n for fixture in ['RingReference','LegacyTitleSmoke','TraceForgeHeaders','Forge189Preflight','StopTweaker'])for n in names)
bpath=ROOT/'artifacts/native-launcher-build-2.22-v2.json';b=json.loads(bpath.read_text());assert new['sourceSession']==bind(bpath)
for r in b['sources']+b['javaSources']:assert bind(r['path'])==r,'Consumed source changed'
oldb=json.loads((ROOT/'artifacts/native-launcher-build-2.16-v3.json').read_text())
links=lambda x:[s for s in next(c['command']for c in x['commands']if '-pie'in c['command'])if s.endswith('.a')]
platformPath=ROOT/'native/legacy-lwjgl2/platform-build.json';platform=json.loads(platformPath.read_text())
assert b['legacyPlatform']==bind(platformPath) and b['legacyPolicy']==bind(legacyPath)
expected=links(oldb)
assert list(map(lambda p:Path(p).resolve(),links(b)))==list(map(lambda p:Path(p).resolve(),expected))
assert b['gpuDemandPolicy']==oldb['gpuDemandPolicy'] and b['activeJvmArchive']==oldb['activeJvmArchive']
preservationPath=ROOT/'artifacts/native-launcher-preservation-2.22-v2.json';preservation=json.loads(preservationPath.read_text())
assert preservation['build']==bind(bpath) and preservation['nativeArchivesOnlyLegacyGlfwChanged'] and preservation['legacyGlfwChangedArchiveMembers']==['orbis-15-platform.o']
deltaPath=ROOT/'artifacts/launcher-mesh-alignment-reference-2.22-v2.json';delta=json.loads(deltaPath.read_text())
assert delta['build']==bind(bpath) and delta['nativeArchivesByteIdenticalTo216'] and delta['modernGameBodyRetained']
target.write_text(json.dumps(dict(schema=1,baseline=bind(oldpath),candidate=bind(newpath),nonSourcePayloadAdded=added,nonSourcePayloadRemoved=removed,nonSourcePayloadChanged=changed,modJarsIdentical=49,standardTemplateFilesIdentical=len(template['files']),nativeArchivesByteIdenticalTo216=True,legacyPlatform=bind(platformPath),legacyPayloads=bind(legacyPath),preservation=bind(preservationPath),candidateDelta=bind(deltaPath),standardTemplate=bind(templatePath),gpuDemandPolicy=b['gpuDemandPolicy'],finalConsumedSourcesStillMatch=True,fixtureClassesExcluded=True,consoleResultsClaimed=False),indent=2)+'\n');print(target)
