"""Bind final210 changes to delivered209 and aligned208 helpers."""
from common import ROOT,HERE,bind
from pathlib import Path
import json

bp=ROOT/'artifacts/native-launcher-build-2.12-v2.json';op=ROOT/'artifacts/native-launcher-build-2.11-v2.json'
target=ROOT/'artifacts/launcher-mesh-alignment-reference-2.12-v2.json';assert not target.exists()
b=json.loads(bp.read_text());old=json.loads(op.read_text());current=Path(b['outputDirectory']);before=Path(old['outputDirectory'])
links=lambda r:[x for x in next(c['command']for c in r['commands']if '-pie'in c['command'])if x.endswith('.a')]
demand=json.loads(Path(b['gpuDemandPolicy']['path']).read_text());assert links(b)==[demand['archive']['path']if a==demand['baselineArchive']['path']else a for a in links(old)]
for n in ['MeshGrowth.java','SodiumArena.java']:assert (current/'java-source'/n).read_bytes()==(ROOT/'native/launcher-v208/fabric'/n).read_bytes()
changes=[]
for p in sorted((current/'java-source').glob('*.java')):
 oldp=before/'java-source'/p.name
 if not oldp.exists()or (p.read_bytes()!=oldp.read_bytes()and p.read_bytes()!=oldp.read_bytes().replace(b'2.11',b'2.12').replace(b'v211',b'v212')):changes.append(p.name)
assert changes==[],changes
compiled=[]
for n in ['MeshGrowth','SodiumArena','FramebufferGuard','ModCompatibility']:
 for p in (before/'classes/org/ps4java/launch').glob(n+'*.class'):
  q=current/'classes/org/ps4java/launch'/p.name;assert p.read_bytes()==q.read_bytes();compiled.append(bind(q))
native=[]
for folder in ['core','auth','input']:
 for p in (HERE/folder).glob('*'):
  if p.suffix not in ['.cpp','.h']:continue
  prior=ROOT/'native/launcher-v211'/folder/p.name
  if not prior.exists():continue
  normalized=lambda q:q.read_bytes().replace(b'\r\n',b'\n')
  assert normalized(p) in [normalized(prior),normalized(prior).replace(b'2.11',b'2.12').replace(b'v211',b'v212')],str(p)
  native.append(bind(p))
gpath=ROOT/'artifacts/launcher-mesh-growth-reference-2.12-v2.json';g=json.loads(gpath.read_text());reproduction=next(c['log']for c in g['commands']if 'reproduce-207-and-verify'in c['log']['path'])
target.write_text(json.dumps(dict(schema=1,build=bind(bp),priorBuild=bind(op),growthReference=bind(gpath),meshHelpersByteIdenticalTo208=True,onlyAcOrbisDrmMemberChangedFrom211=True,gpuDemandPolicy=b['gpuDemandPolicy'],onlyRuntimeJavaBodyChangesBeyondVersionStrings=changes,source=bind(HERE/'fabric/MeshAlignmentReference.java'),reproductionLog=reproduction,unchangedCompiledHelpers=compiled,nativeFrontendOnlyIdentityStringsAndLineEndingsChanged=native,physicalPs4Verified=False),indent=2)+'\n');print(target)
