"""Create new isolated benchmark instances from a closed, stable save. No original writes."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP,error_perm
import re,json,hashlib,shutil,uuid,io
target=ROOT/'artifacts/launcher-benchmark-copies-2.19-v2.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/benchmark-copies-2.19')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
base='/data/ps4java/launcher/v1';rows=[];total=0
def safe(name):
 assert name not in ['.','..'] and not any(c in name for c in ['/', '\\','\x00','\r','\n']) and len(name)<256
 return name
def listing(ftp,path):
 lines=[];ftp.retrlines('LIST '+path,lines.append);items=[]
 for line in lines:
  fields=line.split(maxsplit=8);assert len(fields)==9 and fields[0][0]in ['-','d'],'Unsupported file/link in snapshot'
  name=fields[8]
  if name in ['.','..']:continue
  items.append((safe(name),fields[0][0],int(fields[4]),' '.join(fields[5:8])))
 return sorted(items)
def remote_read(ftp,path,limit):
 size=ftp.size(path);assert size is not None and 0<=size<=limit
 data=bytearray();ftp.retrbinary('RETR '+path,data.extend,65536);assert len(data)==size;return bytes(data)
def manifest(ftp,path,prefix='',depth=0):
 assert depth<=12;result=[]
 for name,kind,size,stamp in listing(ftp,path):
  rel=prefix+name
  if name=='session.lock':continue
  if kind=='d':result.extend(manifest(ftp,path+'/'+name,rel+'/',depth+1))
  else:result.append((rel,size,stamp))
 assert len(result)<=12000;return result
def mkdirs(ftp,path):
 cursor=''
 for part in path.strip('/').split('/'):
  cursor+='/'+part
  try:ftp.mkd(cursor)
  except error_perm:
   ftp.cwd(cursor)
def properties(data):return dict(line.split('=',1)for line in data.decode('utf-8').splitlines()if '='in line)
with FTP(timeout=30)as ftp:
 ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I')
 assert 'active.lock'not in {n for n,kind,size,stamp in listing(ftp,base)},'Game active; no snapshot or instance upload permitted'
 selected=remote_read(ftp,base+'/selected.ini',8192);choice=properties(selected);sourceId=choice['id'];assert re.fullmatch('i-[a-z0-9-]{1,45}',sourceId)
 source=base+'/instances/'+sourceId;meta=properties(remote_read(ftp,source+'/instance.ini',8192));assert meta['minecraft']=='1.20.1' and meta['loader']=='fabric'
 worlds=[name for name,kind,size,stamp in listing(ftp,source+'/game/saves')if kind=='d'];assert len(worlds)==1,'Ambiguous save: no automatic choice'
 world=worlds[0];worldRoot=source+'/game/saves/'+world;before=manifest(ftp,worldRoot);assert sum(size for _,size,_ in before)<=512*1024*1024
 snapshot=out/'world';snapshot.mkdir()
 for name,size,stamp in before:
  data=remote_read(ftp,worldRoot+'/'+name,64*1024*1024);assert len(data)==size
  p=snapshot/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);rows.append(dict(relative=name,file=bind(p)))
 after=manifest(ftp,worldRoot);assert before==after,'Save changed during snapshot; no instance publication'
 assert remote_read(ftp,base+'/selected.ini',8192)==selected and 'active.lock'not in {n for n,kind,size,stamp in listing(ftp,base)}
 print('Archived stable world snapshot: '+str(len(rows))+' files',flush=True)
 options=remote_read(ftp,source+'/game/options.txt',1048576)
 config={}
 for name in ['sodium-options.json','controlify.json']:
  config[name]=remote_read(ftp,source+'/game/config/'+name,1024*1024)
 seed=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());seedroot=Path(seed['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8'
 candidates=[]
 for suffix,name,loader,policy in [('v','Bench 205 Vanilla','vanilla','mesh.workers=1\nasync.nearby=false\n'),('fb','Bench 205 Fabric Baseline','fabric','mesh.workers=1\nasync.nearby=false\n'),('fo','Bench 205 Fabric Smooth','fabric','mesh.workers=2\nasync.nearby=true\n')]:
  ident='i-bench205-'+suffix;stage=out/ident;game=stage/'game';game.mkdir(parents=True)
  for folder in ['saves','mods','config','resourcepacks','shaderpacks','screenshots','logs']:(game/folder).mkdir()
  shutil.copytree(snapshot,game/'saves'/world)
  currentOptions=options
  if loader=='fabric':
   for folder in ['mods','config','resourcepacks']:shutil.copytree(seedroot/folder,game/folder,dirs_exist_ok=True)
   for file,data in config.items():(game/'config'/file).write_bytes(data)
  else:
   # Mod-provided resource packs cannot be selected in Vanilla. All distance,
   # resolution, Fancy, vsync, simulation and FPS settings remain exact copies.
   currentOptions=re.sub(rb'(?m)^resourcePacks:.*$',b'resourcePacks:["vanilla"]',options)
  (game/'options.txt').write_bytes(currentOptions);(game/'config/orbiscraft-streaming.properties').write_text(policy,encoding='ascii')
  metadata='schema=2\nid='+ident+'\nname='+name+'\nminecraft=1.20.1\nloader='+loader+'\nheapMiB=2048\nlastPlayed=0\nfabricLoader='+('0.16.14'if loader=='fabric'else'')+'\ntemplate='+('modpack'if loader=='fabric'else'vanilla')+'\ngameMode='+meta.get('gameMode','auto')+'\ncompatibility=experimental\n'
  (stage/'instance.ini').write_text(metadata,encoding='utf-8')
  expected={r['relative']:r['file']['sha256']for r in rows};assert {p.relative_to(game/'saves'/world).as_posix():bind(p)['sha256']for p in (game/'saves'/world).rglob('*')if p.is_file()}==expected
  final=base+'/instances/'+ident;assert ident not in {n for n,kind,size,stamp in listing(ftp,base+'/instances')},'Never overwrite a benchmark/profile'
  temporary=base+'/instances/.stage-'+ident+'-'+uuid.uuid4().hex;mkdirs(ftp,temporary)
  for directory in sorted((p for p in stage.rglob('*')if p.is_dir()),key=lambda p:len(p.parts)):mkdirs(ftp,temporary+'/'+directory.relative_to(stage).as_posix())
  files=[]
  for p in sorted(stage.rglob('*')):
   if not p.is_file():continue
   relative=p.relative_to(stage).as_posix();remote=temporary+'/'+relative
   with p.open('rb')as f:ftp.storbinary('STOR '+remote,f,262144)
   digest=hashlib.sha256();count=[0]
   def verify(data):digest.update(data);count[0]+=len(data)
   ftp.retrbinary('RETR '+remote,verify,262144);local=bind(p);assert count[0]==local['bytes']and digest.hexdigest()==local['sha256']
   files.append(dict(relative=relative,file=local))
  assert remote_read(ftp,base+'/selected.ini',8192)==selected and 'active.lock'not in {n for n,kind,size,stamp in listing(ftp,base)}
  ftp.rename(temporary,final);candidates.append(dict(id=ident,name=name,loader=loader,remote=final,policy=policy,files=files,worldFilesByteIdenticalToSnapshot=True,physicalBenchmarkPerformed=False));print('Created and readback-verified '+name,flush=True)
 assert manifest(ftp,worldRoot)==before and remote_read(ftp,base+'/selected.ini',8192)==selected
target.write_text(json.dumps(dict(schema=1,status='three_new_isolated_benchmark_instances_readback_verified_not_played',outputDirectory=str(out),snapshot=rows,sourceId=sourceId,sourceManifestBefore=before,sourceManifestAfter=after,instances=candidates,originalWorldAndSelectedProfileUnchanged=True,originalSessionLockNotCopied=True,accountFilesExcluded=True,vanillaResourcePacks='vanilla only; mod-provided packs excluded; all distance/resolution/Fancy/simulation/FPS settings copied',baselineComparisonScope='same snapshot and candidate logging/profiler; Fabric one-mesh-blocking vs two-mesh-nonblocking; not old2.03-vs-new hardware speed claim'),indent=2)+'\n',encoding='utf-8');print(target)
