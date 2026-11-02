"""Exact delta from usable 2.22: isolated Forge/Joypad; no modern engine or GPU rewrite."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,re
bp=ROOT/'artifacts/native-launcher-build-2.26-v4.json';prior=ROOT/'artifacts/native-launcher-build-2.22-v2.json'
b=json.loads(bp.read_text());old=json.loads(prior.read_text());current=Path(b['outputDirectory']);before=Path(old['outputDirectory'])
links=lambda x:[s for s in next(c['command']for c in x['commands']if '-pie'in c['command'])if s.endswith('.a')]
assert links(b)==links(old) and b['activeJvmArchive']==old['activeJvmArchive'] and b['gpuDemandPolicy']==old['gpuDemandPolicy']
archives=json.loads((ROOT/'artifacts/native-launcher-preservation-2.22-v2.json').read_text())['linkedArchives']
for a in links(b):assert bind(a)==next(r for r in archives if r['path']==str(Path(a).resolve()))
normalize=lambda s:re.sub(r'(?<![0-9.])2\.22(?![0-9]|\.[0-9])','2.26',s).replace('v222','v226')
added=sorted(p.name for p in(current/'java-source').glob('*.java')if not(before/'java-source'/p.name).exists())
assert added==['LegacyForgeFields.java','LegacyForgeImages.java','LegacyForgePatches.java','LegacyForgeShutdown.java','LegacyJoypad.java','WasFinalHolder.java']
changes=sorted(p.name for p in(current/'java-source').glob('*.java')if(before/'java-source'/p.name).exists()and p.read_text()!=normalize((before/'java-source'/p.name).read_text())and p.read_bytes()!=(before/'java-source'/p.name).read_bytes())
assert changes==['LegacyClassMapping.java','LegacyGame.java','LegacyOptiFinePatches.java']
changed=[];modern=[]
for p in(before/'classes').rglob('*.class'):
 q=current/'classes'/p.relative_to(before/'classes');assert q.exists();n=p.relative_to(before/'classes').as_posix()
 if p.read_bytes()!=q.read_bytes():changed.append(n)
 elif not n.startswith('org/ps4java/legacy'):modern.append(bind(q))
assert sorted(changed)==['org/ps4java/auth/AccountSession$Https.class','org/ps4java/launch/LegacyGame.class','org/ps4java/legacy/LegacyClassMapping$1.class','org/ps4java/legacy/LegacyClassMapping.class','org/ps4java/legacy/LegacyLogging.class','org/ps4java/legacy/LegacyOptiFinePatches$1$1.class','org/ps4java/legacy/LegacyOptiFinePatches$1.class','org/ps4java/legacy/LegacyOptiFinePatches.class']
assert (current/'classes/org/ps4java/legacy/LegacyRenderSettings.class').read_bytes()==(before/'classes/org/ps4java/legacy/LegacyRenderSettings.class').read_bytes()
for folder in ['core','auth','input']:
 for p in(HERE/folder).glob('*'):
  if p.suffix not in ['.cpp','.h','.java']:continue
  q=ROOT/'native/launcher-v222'/folder/p.name
  if q.exists() and p.name not in ['store.cpp','ui.cpp','ui_layout.cpp']:assert p.read_text()==normalize(q.read_text()),str(p)
for row in b['sources']+b['javaSources']:assert bind(row['path'])==row
gpath=ROOT/'artifacts/launcher-mesh-growth-reference-2.26-v4.json';g=json.loads(gpath.read_text());reproduction=next(c['log']for c in g['commands']if 'reproduce-207-and-verify'in c['log']['path'])
target=ROOT/'artifacts/launcher-mesh-alignment-reference-2.26-v4.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,build=bind(bp),priorBuild=bind(prior),growthReference=bind(gpath),meshHelpersByteIdenticalTo208=True,nativeArchivesByteIdenticalTo216=True,modernGameBodyRetained=True,onlyRuntimeJavaBodyChangesBeyondVersionStrings=changes,addedLegacySources=added,changedExistingCompiledClasses=changed,unchangedModernClasses=modern,legacyPolicy=b['legacyPolicy'],source=bind(__file__),reproductionLog=reproduction,physicalPs4Verified=False),indent=2)+'\n',encoding='utf8');print(target)
