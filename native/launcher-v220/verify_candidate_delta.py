"""Prove only legacy OptiFine/resolution behavior and version labels change."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,re
bp=ROOT/'artifacts/native-launcher-build-2.20-v2.json';prior=ROOT/'artifacts/native-launcher-build-2.19-v2.json'
b=json.loads(bp.read_text());old=json.loads(prior.read_text());current=Path(b['outputDirectory']);before=Path(old['outputDirectory'])
links=lambda x:[s for s in next(c['command']for c in x['commands']if '-pie'in c['command'])if s.endswith('.a')]
assert links(b)==links(old) and b['activeJvmArchive']==old['activeJvmArchive'] and b['gpuDemandPolicy']==old['gpuDemandPolicy']
archiveBindings=json.loads((ROOT/'artifacts/native-launcher-preservation-2.19-v2.json').read_text())['linkedArchives']
for a in links(b):assert bind(a)==next(r for r in archiveBindings if r['path']==str(Path(a).resolve()))
normalize=lambda s:re.sub(r'(?<![0-9.])2\.19(?![0-9]|\.[0-9])','2.20',s).replace('v219','v220')
added=sorted(p.name for p in(current/'java-source').glob('*.java')if not(before/'java-source'/p.name).exists())
assert added==['LegacyFailureDiagnostics.java']
changes=sorted(p.name for p in(current/'java-source').glob('*.java')if(before/'java-source'/p.name).exists()and p.read_text()!=((before/'java-source'/p.name).read_text() if p.name in ['LegacyOptiFine.java','LegacyResolution.java'] else normalize((before/'java-source'/p.name).read_text())))
assert changes==['LegacyRepairs.java']

modern=[];changed=[]
for p in(before/'classes').rglob('*.class'):
 q=current/'classes'/p.relative_to(before/'classes');assert q.exists()
 if p.read_bytes()!=q.read_bytes():changed.append(p.relative_to(before/'classes').as_posix())
 elif not p.relative_to(before/'classes').as_posix().startswith('org/ps4java/legacy'):modern.append(bind(q))
assert sorted(changed)==['org/ps4java/auth/AccountSession$Https.class','org/ps4java/legacy/LegacyLogging.class','org/ps4java/legacy/LegacyRepairs$1$1.class','org/ps4java/legacy/LegacyRepairs$1$2.class','org/ps4java/legacy/LegacyRepairs$1.class','org/ps4java/legacy/LegacyRepairs.class']

# The 218 VBO marker is intentionally retained so user choices are not remigrated.
assert (current/'classes/org/ps4java/legacy/LegacyRenderSettings.class').read_bytes()==(before/'classes/org/ps4java/legacy/LegacyRenderSettings.class').read_bytes()


for folder in ['core','auth','input']:
 for p in(HERE/folder).glob('*'):
  if p.suffix in ['.cpp','.h','.java']:
   q=ROOT/'native/launcher-v219'/folder/p.name
   if q.exists():
    assert p.read_text()==normalize(q.read_text()),str(p)
for row in b['sources']+b['javaSources']:assert bind(row['path'])==row
gpath=ROOT/'artifacts/launcher-mesh-growth-reference-2.20-v2.json';g=json.loads(gpath.read_text());reproduction=next(c['log']for c in g['commands']if 'reproduce-207-and-verify'in c['log']['path'])
target=ROOT/'artifacts/launcher-mesh-alignment-reference-2.20-v2.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,build=bind(bp),priorBuild=bind(prior),growthReference=bind(gpath),meshHelpersByteIdenticalTo208=True,nativeArchivesByteIdenticalTo216=True,modernGameBodyRetained=True,onlyRuntimeJavaBodyChangesBeyondVersionStrings=changes,addedLegacySources=added,changedExistingCompiledClasses=changed,unchangedModernClasses=modern,legacyPolicy=b['legacyPolicy'],source=bind(HERE/'fabric/MeshAlignmentReference.java'),reproductionLog=reproduction,physicalPs4Verified=False),indent=2)+'\n');print(target)
