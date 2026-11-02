"""Resolve raw palette-order differences instead of claiming different terrain from bytes alone."""
from pathlib import Path
import json,importlib.util,struct,hashlib,collections
from common import ROOT,bind
target=ROOT/'artifacts/chunk-profile-determinism-1.81-v3.json';assert not target.exists()
ref=ROOT/'artifacts/chunk-profile-reference-1.81-v2.json';r=json.loads(ref.read_text())
spec=importlib.util.spec_from_file_location('nbt',ROOT/'native/pregen-world-v1/world_check_v2.py');n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
def read(world):
 result={}
 for p in sorted((world/'region').glob('*.mca')):
  n.region(p,True);raw=p.read_bytes()
  for i in range(1024):
   loc=int.from_bytes(raw[i*4:i*4+4],'big')
   if not loc:continue
   at=(loc>>8)*4096;size=int.from_bytes(raw[at:at+4],'big');kind=raw[at+4];payload=raw[at+5:at+4+size];chunk=n.Nbt(n.inflated(payload,15 if kind==2 else 31)if kind in [1,2]else payload).root()[1]
   if chunk['Status']in ['full','minecraft:full']:result[(chunk['xPos'],chunk['zPos'])]=chunk
 return result
def states(section):
 p=section.get('block_states',{});palette=[json.dumps(x,sort_keys=True,separators=(',',':'))for x in p.get('palette',[])];assert palette
 if len(palette)==1:return [palette[0]]*4096
 bits=max(4,(len(palette)-1).bit_length());per=64//bits;mask=(1<<bits)-1;raw=p['data'];words=struct.unpack('>'+'Q'*(len(raw)//8),raw);assert len(words)==(4096+per-1)//per
 return [palette[(words[i//per]>>((i%per)*bits))&mask]for i in range(4096)]
paths=[Path(next(x['gameDirectory']for x in r['runs']if x['kind']==kind))/'saves/Demo_World'for kind in ['fresh-control','fresh-profile']]
repeat=json.loads((ROOT/'artifacts/chunk-profile-fresh-repeat-1.81-v1.json').read_text(encoding='utf-8'));paths[1]=Path(repeat['gameDirectory'])/'saves/Demo_World'
a,b=map(read,paths);common=sorted(a.keys()&b.keys());differences=[];kinds=collections.Counter();differentBlocks=0;exact=0;paletteOnly=0
for pos in common:
 sa={x['Y']:x for x in a[pos]['sections']if 'block_states'in x};sb={x['Y']:x for x in b[pos]['sections']if 'block_states'in x};assert sa.keys()==sb.keys()
 count=0
 for y in sa:
  if sa[y]['block_states']==sb[y]['block_states']:continue
  aa,bb=states(sa[y]),states(sb[y]);sectionDifference=0
  for old,new in zip(aa,bb):
   if old!=new:kinds[old+' => '+new]+=1;count+=1;sectionDifference+=1
  if not sectionDifference:paletteOnly+=1
 if count:differences.append(dict(chunk=list(pos),differentBlockStates=count));differentBlocks+=count
 else:exact+=1
report=dict(schema=1,status='unprofiled_control_to_unprofiled_repeat_decoded_block_comparison',rawComparison=bind(ROOT/'artifacts/chunk-profile-determinism-1.81-v1.json'),seed=-343522682,comparedFullChunks=len(common),chunksWithIdenticalDecodedBlockStates=exact,chunksWithDifferences=differences,differentBlockStates=differentBlocks,paletteOnlySections=paletteOnly,differenceKinds=kinds.most_common(40),allDecodedBlocksIdentical=differentBlocks==0,scope='PC worlds saved after independent15-second vanilla gameplay periods, not identical server ticks. No mismatches suppressed. Terrain algorithms remain unmodified; this is not a claim of perfect deterministic generated terrain or a PS4 comparison.',source=bind(__file__))
target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:report[k]for k in ['comparedFullChunks','chunksWithIdenticalDecodedBlockStates','differentBlockStates','paletteOnlySections','differenceKinds']}))
