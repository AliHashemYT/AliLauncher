"""Bind final210 changes to delivered209 and aligned208 helpers."""
from common import ROOT,HERE,bind
from pathlib import Path
import json

bp=ROOT/'artifacts/native-launcher-build-2.10-v2.json';op=ROOT/'artifacts/native-launcher-build-2.09-v2.json'
target=ROOT/'artifacts/launcher-mesh-alignment-reference-2.10-v2.json';assert not target.exists()
b=json.loads(bp.read_text());old=json.loads(op.read_text());current=Path(b['outputDirectory']);before=Path(old['outputDirectory'])
links=lambda r:[x for x in next(c['command']for c in r['commands']if '-pie'in c['command'])if x.endswith('.a')]
assert links(b)==links(old)
for n in ['MeshGrowth.java','SodiumArena.java']:assert (current/'java-source'/n).read_bytes()==(ROOT/'native/launcher-v208/fabric'/n).read_bytes()
changes=[]
for p in sorted((current/'java-source').glob('*.java')):
 oldp=before/'java-source'/p.name
 if not oldp.exists()or (p.read_bytes()!=oldp.read_bytes()and p.read_bytes()!=oldp.read_bytes().replace(b'2.09',b'2.10').replace(b'v209',b'v210')):changes.append(p.name)
assert changes==['GraphicsHashes.java','GraphicsPatches.java','UploadRingPolicy.java'],changes
compiled=[]
for n in ['MeshGrowth','SodiumArena','FramebufferGuard','ModCompatibility']:
 for p in (before/'classes/org/ps4java/launch').glob(n+'*.class'):
  q=current/'classes/org/ps4java/launch'/p.name;assert p.read_bytes()==q.read_bytes();compiled.append(bind(q))
native=[]
for folder in ['core','auth','input']:
 for p in (HERE/folder).glob('*'):
  if p.suffix not in ['.cpp','.h']:continue
  prior=ROOT/'native/launcher-v209'/folder/p.name
  if not prior.exists():continue
  assert p.read_bytes() in [prior.read_bytes(),prior.read_bytes().replace(b'2.09',b'2.10').replace(b'v209',b'v210')],str(p)
  native.append(bind(p))
gpath=ROOT/'artifacts/launcher-mesh-growth-reference-2.10-v2.json';g=json.loads(gpath.read_text());reproduction=next(c['log']for c in g['commands']if 'reproduce-207-and-verify'in c['log']['path'])
target.write_text(json.dumps(dict(schema=1,build=bind(bp),priorBuild=bind(op),growthReference=bind(gpath),meshHelpersByteIdenticalTo208=True,allNativeArchivesIdenticalTo209=True,onlyRuntimeJavaBodyChangesBeyondVersionStrings=changes,source=bind(HERE/'fabric/MeshAlignmentReference.java'),reproductionLog=reproduction,unchangedCompiledHelpers=compiled,nativeFrontendOnlyIdentityStringsChanged=native,physicalPs4Verified=False),indent=2)+'\n');print(target)
