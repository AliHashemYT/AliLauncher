"""Bounded, read-only validation of vanilla Java NBT and region containers."""
from pathlib import Path
import collections,gzip,hashlib,math,re,struct,zlib
MAX_NBT=16*1024*1024
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def inflated(data,wbits):
 d=zlib.decompressobj(wbits);out=d.decompress(data,MAX_NBT+1)
 if len(out)>MAX_NBT or d.unconsumed_tail:raise ValueError('NBT inflate bound')
 out+=d.flush()
 if len(out)>MAX_NBT or not d.eof or d.unused_data:raise ValueError('Truncated/extra compressed NBT')
 return out
class Nbt:
 def __init__(self,data):
  if not isinstance(data,bytes) or len(data)>MAX_NBT:raise ValueError('NBT size')
  self.data=data;self.at=0;self.nodes=0
 def take(self,n):
  if not isinstance(n,int) or n<0 or self.at+n>len(self.data):raise ValueError('NBT read bound')
  b=self.data[self.at:self.at+n];self.at+=n;return b
 def number(self,fmt):return struct.unpack('>'+fmt,self.take(struct.calcsize('>'+fmt)))[0]
 def text(self):
  raw=self.take(self.number('H'))
  # Java modified UTF-8 uses C0 80 for NUL and individual UTF-16 surrogates.
  return raw.replace(b'\xc0\x80',b'\0').decode('utf-8','surrogatepass')
 def count(self):
  n=self.number('i')
  if n<0 or n>MAX_NBT:raise ValueError('NBT element count')
  return n
 def value(self,kind,depth=0):
  self.nodes+=1
  if depth>64 or self.nodes>1000000:raise ValueError('NBT nesting/node bound')
  if kind in (1,2,3,4,5,6):return self.number({1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[kind])
  if kind==7:return self.take(self.count())
  if kind==8:return self.text()
  if kind==9:
   item=self.number('B');count=self.count()
   if item==0 and count:raise ValueError('Nonempty END list')
   if item>12:raise ValueError('List tag type')
   return [self.value(item,depth+1) for _ in range(count)]
  if kind==10:
   result={}
   while True:
    item=self.number('B')
    if item==0:return result
    name=self.text()
    if name in result:raise ValueError('Duplicate compound name')
    result[name]=self.value(item,depth+1)
  if kind in (11,12):
   count=self.count();width=4 if kind==11 else 8;return self.take(count*width)
  raise ValueError('Unknown NBT tag')
 def root(self):
  if self.number('B')!=10:raise ValueError('Root must be compound')
  name=self.text();value=self.value(10)
  if self.at!=len(self.data):raise ValueError('Trailing NBT bytes')
  return name,value
def nbt_file(path):
 data=Path(path).read_bytes()
 if data.startswith(b'\x1f\x8b'):data=inflated(data,31)
 return Nbt(data).root()[1]
def region(path,terrain=False):
 path=Path(path);data=path.read_bytes();m=re.fullmatch(r'r\.(-?[0-9]+)\.(-?[0-9]+)\.mca',path.name)
 if not m:raise ValueError('Region filename')
 if not data:
  if terrain:raise ValueError('Empty terrain region')
  return dict(file=binding(path),lazyEmpty=True,chunks=0,statuses={},fullPositions=[])
 if len(data)<8192 or len(data)%4096:raise ValueError('Region sector alignment')
 rx,rz=map(int,m.groups());used={0,1};statuses=collections.Counter();full=[];lit=[];present=[];versions=collections.Counter();last_updates=[]
 for i in range(1024):
  location=int.from_bytes(data[i*4:i*4+4],'big');offset,count=location>>8,location&255
  if not location:continue
  if offset<2 or count==0 or offset+count>len(data)//4096:raise ValueError('Region location range')
  sectors=set(range(offset,offset+count))
  if used&sectors:raise ValueError('Overlapping region sectors')
  used|=sectors;start=offset*4096;length=int.from_bytes(data[start:start+4],'big')
  if length<1 or length>count*4096-4:raise ValueError('Chunk length bound')
  kind=data[start+4]
  if kind&128:raise ValueError('External .mcc payload not supported by this fixture')
  payload=data[start+5:start+4+length]
  if kind==1:raw=inflated(payload,31)
  elif kind==2:raw=inflated(payload,15)
  elif kind==3:raw=payload
  else:raise ValueError('Chunk compression type')
  chunk=Nbt(raw).root()[1];version=chunk.get('DataVersion');versions[str(version)]+=1
  x,z=rx*32+i%32,rz*32+i//32;present.append([x,z])
  if terrain:
   if chunk.get('xPos')!=x or chunk.get('zPos')!=z:raise ValueError('Chunk coordinates do not match region slot')
   status=chunk.get('Status');statuses[str(status)]+=1
   if status in ('full','minecraft:full'):full.append([x,z])
   if chunk.get('isLightOn')==1:lit.append([x,z])
   if isinstance(chunk.get('LastUpdate'),int):last_updates.append(chunk['LastUpdate'])
  elif 'Position' in chunk:
   position=chunk['Position'];position=list(struct.unpack('>ii',position)) if isinstance(position,bytes) and len(position)==8 else position
   if position!=[x,z]:raise ValueError('Entity coordinates do not match region slot')
 return dict(file=binding(path),lazyEmpty=False,chunks=len(present),versions=dict(versions),statuses=dict(statuses),fullPositions=full,litPositions=lit,minLastUpdate=min(last_updates) if last_updates else None,maxLastUpdate=max(last_updates) if last_updates else None)
def inspect_world(path):
 path=Path(path).resolve();data=nbt_file(path/'level.dat')['Data'];version=data['Version'];player=data.get('Player',{})
 if data.get('DataVersion')!=3465 or version.get('Id')!=3465 or version.get('Name')!='1.20.1':raise ValueError('Expected exact vanilla 1.20.1 world version')
 spawn=[data['SpawnX'],data['SpawnY'],data['SpawnZ']]
 if not all(isinstance(x,int) for x in spawn):raise ValueError('Spawn coordinates')
 ppos=player.get('Pos');assert isinstance(ppos,list) and len(ppos)==3 and all(type(x) in (int,float) and math.isfinite(x) for x in ppos)
 if player.get('Dimension')!='minecraft:overworld':raise ValueError('Expected overworld player control')
 regions=[region(p,p.parent.name=='region') for p in sorted(path.rglob('*.mca'))]
 for r in regions:
  if any(v!='3465' for v in r.get('versions',{})):raise ValueError('Mixed region DataVersion')
 full={tuple(x) for r in regions if Path(r['file']['path']).parent==path/'region' for x in r['fullPositions']}
 light={tuple(x) for r in regions if Path(r['file']['path']).parent==path/'region' for x in r.get('litPositions',[])}
 sc=(spawn[0]//16,spawn[2]//16);pc=(math.floor(ppos[0])//16,math.floor(ppos[2])//16)
 near_spawn={(sc[0]+x,sc[1]+z) for x in range(-1,2) for z in range(-1,2)};near_player={(pc[0]+x,pc[1]+z) for x in range(-1,2) for z in range(-1,2)}
 if not near_spawn<=full or not near_player<=full:raise ValueError('Spawn/player 3x3 chunks are not fully generated')
 return dict(world=binding(path/'level.dat'),version=version,dataVersion=data['DataVersion'],seed=data['WorldGenSettings']['seed'],levelName=data['LevelName'],spawn=spawn,spawnChunk=list(sc),playerPosition=ppos,playerChunk=list(pc),playerDimension=player['Dimension'],gameTime=data['Time'],dayTime=data['DayTime'],wasModded=data.get('WasModded'),fullOverworldChunks=len(full),litOverworldChunks=len(light),spawn3x3Full=True,player3x3Full=True,spawn3x3Lit=near_spawn<=light,player3x3Lit=near_player<=light,regions=regions,scope='Container/version/generated-chunk validation. No claim that PS4 can load or render the world quickly.')
