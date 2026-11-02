"""Exact delta from delivered2.26: server save/index/checkpoints only; no native engine rewrite."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,re
bp=ROOT/'artifacts/native-launcher-build-2.27-v8.json';prior=ROOT/'artifacts/native-launcher-build-2.26-v4.json'
b=json.loads(bp.read_text());old=json.loads(prior.read_text());current=Path(b['outputDirectory']);before=Path(old['outputDirectory'])
links=lambda x:[s for s in next(c['command']for c in x['commands']if '-pie'in c['command'])if s.endswith('.a')]
assert links(b)==links(old) and b['activeJvmArchive']==old['activeJvmArchive'] and b['gpuDemandPolicy']==old['gpuDemandPolicy']
archives=json.loads((ROOT/'artifacts/native-launcher-preservation-2.26-v4.json').read_text())['linkedArchives']
for a in links(b):assert bind(a)==next(r for r in archives if r['path']==str(Path(a).resolve()))
normalize=lambda s:re.sub(r'(?<![0-9.])2\.26(?![0-9]|\.[0-9])','2.27',s).replace('v226','v227')
added=sorted(p.name for p in(current/'java-source').glob('*.java')if not(before/'java-source'/p.name).exists())
assert added==['LegacyServerPatches.java','LegacyServerWork.java','LegacyTickIndex.java']
changes=sorted(p.name for p in(current/'java-source').glob('*.java')if(before/'java-source'/p.name).exists()and p.read_text()!=normalize((before/'java-source'/p.name).read_text())and p.read_bytes()!=(before/'java-source'/p.name).read_bytes())
assert changes==['LegacyClassMapping.java','LegacyDiagnostics.java','LegacyForgeShutdown.java']
changed=[];modern=[]
for p in(before/'classes').rglob('*.class'):
 q=current/'classes'/p.relative_to(before/'classes');assert q.exists();n=p.relative_to(before/'classes').as_posix()
 if p.read_bytes()!=q.read_bytes():changed.append(n)
 elif not n.startswith('org/ps4java/legacy'):modern.append(bind(q))
for n in changed:
 original=(before/'classes'/n).read_bytes();candidate=(current/'classes'/n).read_bytes()
 if original.replace(b'2.26',b'2.27')==candidate:continue
 assert n in ['org/ps4java/legacy/LegacyClassMapping.class','org/ps4java/legacy/LegacyDiagnostics.class','org/ps4java/legacy/LegacyForgeShutdown.class'],n
for name,row in old['minecraftLaunchPayloads'].items():
 if name!='runtime/ps4-real-minecraft-launch.jar':assert all(row[k]==b['minecraftLaunchPayloads'][name][k]for k in ['bytes','sha256']),name

assert (current/'classes/org/ps4java/legacy/LegacyRenderSettings.class').read_bytes()==(before/'classes/org/ps4java/legacy/LegacyRenderSettings.class').read_bytes()
for folder in ['core','auth','input']:
 for p in(HERE/folder).glob('*'):
  if p.suffix not in ['.cpp','.h','.java']:continue
  q=ROOT/'native/launcher-v226'/folder/p.name
  if q.exists() and p.name not in ['store.cpp','ui.cpp','ui_layout.cpp']:assert p.read_text()==normalize(q.read_text()),str(p)
for row in b['sources']+b['javaSources']:assert bind(row['path'])==row
gpath=ROOT/'artifacts/launcher-mesh-growth-reference-2.27-v8.json';g=json.loads(gpath.read_text());reproduction=next(c['log']for c in g['commands']if 'reproduce-207-and-verify'in c['log']['path'])
target=ROOT/'artifacts/launcher-mesh-alignment-reference-2.27-v8.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,build=bind(bp),priorBuild=bind(prior),growthReference=bind(gpath),meshHelpersByteIdenticalTo208=True,nativeArchivesByteIdenticalTo216=True,modernGameBodyRetained=True,onlyRuntimeJavaBodyChangesBeyondVersionStrings=changes,addedLegacySources=added,changedExistingCompiledClasses=changed,unchangedModernClasses=modern,legacyPolicy=b['legacyPolicy'],source=bind(__file__),reproductionLog=reproduction,physicalPs4Verified=False),indent=2)+'\n',encoding='utf8');print(target)
