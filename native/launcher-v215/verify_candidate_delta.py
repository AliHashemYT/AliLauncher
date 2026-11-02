"""Bind frontend215 changes to delivered214 and unchanged native runtime archives."""
from common import ROOT,HERE,bind
from pathlib import Path
import json

bp=ROOT/'artifacts/native-launcher-build-2.15-v1.json';op=ROOT/'artifacts/native-launcher-build-2.14-v1.json'
target=ROOT/'artifacts/launcher-mesh-alignment-reference-2.15-v1.json';assert not target.exists()
b=json.loads(bp.read_text());old=json.loads(op.read_text());current=Path(b['outputDirectory']);before=Path(old['outputDirectory'])
links=lambda r:[x for x in next(c['command']for c in r['commands']if '-pie'in c['command'])if x.endswith('.a')]
demand=json.loads(Path(b['gpuDemandPolicy']['path']).read_text());assert links(b)==links(old) and b['gpuDemandPolicy']==old['gpuDemandPolicy']
for n in ['MeshGrowth.java','SodiumArena.java']:assert (current/'java-source'/n).read_bytes()==(ROOT/'native/launcher-v208/fabric'/n).read_bytes()
changes=[]
for p in sorted((current/'java-source').glob('*.java')):
 oldp=before/'java-source'/p.name
 if not oldp.exists()or (p.read_bytes()!=oldp.read_bytes()and p.read_bytes()!=oldp.read_bytes().replace(b'2.14',b'2.15').replace(b'v214',b'v215')):changes.append(p.name)
assert changes==[],changes
compiled=[]
for n in ['MeshGrowth','SodiumArena','FramebufferGuard','ModCompatibility']:
 for p in (before/'classes/org/ps4java/launch').glob(n+'*.class'):
  q=current/'classes/org/ps4java/launch'/p.name;assert p.read_bytes()==q.read_bytes();compiled.append(bind(q))
native=[];frontendChanges=[]
for folder in ['core','auth','input']:
 for p in (HERE/folder).glob('*'):
  if p.suffix not in ['.cpp','.h']:continue
  prior=ROOT/'native/launcher-v214'/folder/p.name
  if not prior.exists():continue
  normalized=lambda q:q.read_bytes().replace(b'\r\n',b'\n')
  if normalized(p) not in [normalized(prior),normalized(prior).replace(b'2.14',b'2.15').replace(b'v214',b'v215')]:frontendChanges.append(folder+'/'+p.name)
  native.append(bind(p))
assert sorted(frontendChanges)==['core/platform.cpp','core/store.cpp','core/store.h'],frontendChanges
assert (HERE/'memory_census.cpp').read_bytes()==(ROOT/'native/launcher-v214/memory_census.cpp').read_bytes()
gpath=ROOT/'artifacts/launcher-mesh-growth-reference-2.15-v1.json';g=json.loads(gpath.read_text());reproduction=next(c['log']for c in g['commands']if 'reproduce-207-and-verify'in c['log']['path'])
target.write_text(json.dumps(dict(schema=1,build=bind(bp),priorBuild=bind(op),growthReference=bind(gpath),meshHelpersByteIdenticalTo208=True,nativeArchivesByteIdenticalTo214=True,frontendFunctionalChanges=frontendChanges,gpuDemandPolicy=b['gpuDemandPolicy'],onlyRuntimeJavaBodyChangesBeyondVersionStrings=changes,source=bind(HERE/'fabric/MeshAlignmentReference.java'),reproductionLog=reproduction,unchangedCompiledHelpers=compiled,boundNativeFrontendSources=native,physicalPs4Verified=False),indent=2)+'\n');print(target)
