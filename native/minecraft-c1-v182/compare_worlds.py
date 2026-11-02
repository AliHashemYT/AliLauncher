"""Read-only, bounded comparison of actual fresh 1.20.1 host worlds."""
from pathlib import Path
import importlib.util,json,struct,hashlib
from common import ROOT,bind
target=ROOT/'artifacts/chunk-profile-determinism-1.82-v1.json';assert not target.exists()
ref=ROOT/'artifacts/chunk-profile-reference-1.82-v2.json';r=json.loads(ref.read_text(encoding='utf-8'))
spec=importlib.util.spec_from_file_location('nbt',ROOT/'native/pregen-world-v1/world_check_v2.py');nbt=importlib.util.module_from_spec(spec);spec.loader.exec_module(nbt)
def canonical(x):
 if isinstance(x,bytes):return {'bytes':x.hex()}
 if isinstance(x,(list,tuple)):return [canonical(v)for v in x]
 if isinstance(x,dict):return {k:canonical(v)for k,v in sorted(x.items())}
 return x
def digest(x):return hashlib.sha256(json.dumps(canonical(x),sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()
def chunks(world):
 data={};files=[]
 for p in sorted((world/'region').glob('*.mca')):
  # First validate every sector, payload, coordinate and DataVersion.
  nbt.region(p,True);files.append(bind(p));raw=p.read_bytes()
  for i in range(1024):
   loc=int.from_bytes(raw[i*4:i*4+4],'big')
   if not loc:continue
   at=(loc>>8)*4096;size=int.from_bytes(raw[at:at+4],'big');kind=raw[at+4];payload=raw[at+5:at+4+size]
   value=nbt.Nbt(nbt.inflated(payload,15 if kind==2 else 31)if kind in [1,2]else payload).root()[1]
   if value['Status']not in ['full','minecraft:full']:continue
   sections=value.get('sections',[])
   data[(value['xPos'],value['zPos'])]=dict(blockStates=digest([(s.get('Y'),s.get('block_states'))for s in sections]),biomes=digest([(s.get('Y'),s.get('biomes'))for s in sections]),heightmaps=digest(value.get('Heightmaps')),structures=digest(value.get('structures')))
 return data,files
a,b=[Path(next(x['gameDirectory']for x in r['runs']if x['kind']==kind))/'saves/Demo_World'for kind in ['fresh-control','fresh-profile']]
la,lb=nbt.nbt_file(a/'level.dat')['Data'],nbt.nbt_file(b/'level.dat')['Data'];assert la['WorldGenSettings']['seed']==lb['WorldGenSettings']['seed']==-343522682
da,fa=chunks(a);db,fb=chunks(b);common=sorted(da.keys()&db.keys());assert len(common)>=441
differences={key:[list(pos)for pos in common if da[pos][key]!=db[pos][key]]for key in ['blockStates','biomes','heightmaps','structures']}
report=dict(schema=1,status='read_only_fresh_host_world_data_compared',reference=bind(ref),seed=la['WorldGenSettings']['seed'],gameVersion=la['Version']['Name'],comparedFullChunks=len(common),baselineFullChunks=len(da),profiledFullChunks=len(db),differences= differences,files=fa+fb,allComparedTerrainBytesIdentical=not any(differences.values()),scope='Actual saved full chunks after15s of independent vanilla gameplay. Raw block-state palette/data, biome palette/data, heightmaps and structure tags compared; volatile tick/entity/LastUpdate fields excluded. Different random-tick histories or palette order can cause differences and are reported, never silently discarded. Not a PS4 determinism or performance claim.',source=bind(__file__))
target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(compared=len(common),differences={k:len(v)for k,v in differences.items()})))
