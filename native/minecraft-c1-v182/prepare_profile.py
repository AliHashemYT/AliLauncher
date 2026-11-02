"""Clone the preserved save into a unique experimental profile; never modify the working profile."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP,error_perm
import json,hashlib,io
from common import ROOT,bind
def main():
 target=ROOT/'artifacts/heap2048-profile-1.82-v1.json';assert not target.exists()
 backup=json.loads((ROOT/'artifacts/minecraft-c1-1.81-preserved-v1.json').read_text());out=Path('D:/PS4-Java-Builds/heap2048-profile-1.82')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 remote='/data/ps4java/heap-experiments/heap2048-v182';files=[]
 for row in backup['backupFiles']:
  suffix=row['remote'].split('/game/',1)[-1]
  if suffix=='options.txt'or suffix.startswith('saves/'):
   assert '..'not in Path(suffix).parts and bind(row['local']['path'])==row['local'];local=out/'game'/suffix;local.parent.mkdir(parents=True,exist_ok=True);local.write_bytes(Path(row['local']['path']).read_bytes());files.append((local,remote+'/game/'+suffix))
 assert any(p.name=='level.dat'for p,_ in files)
 with FTP(timeout=30)as f:
  f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I');raw=bytearray();f.retrbinary('RETR '+backup['remoteProfile']+'/launch.properties',raw.extend);assert len(raw)<65536
  text=raw.decode('utf-8');old=backup['remoteProfile']+'/game';assert text.count('gameDir='+old)==1
  config=out/'launch.properties';config.write_text(text.replace('gameDir='+old,'gameDir='+remote+'/game'),encoding='utf-8');files.append((config,remote+'/launch.properties'))
  f.cwd('/data/ps4java');names={Path(x).name for x in f.nlst()}
  if 'heap-experiments'not in names:f.mkd('/data/ps4java/heap-experiments')
  f.cwd('/data/ps4java/heap-experiments');assert 'heap2048-v182'not in {Path(x).name for x in f.nlst()},'Existing experiment retained; never overwrite';f.mkd(remote);created={remote};rows=[]
  for local,destination in files:
   parts=destination.rsplit('/',1)[0].split('/');path=''
   for part in parts[1:]:
    path+='/'+part
    if path.startswith(remote+'/')and path not in created:f.mkd(path);created.add(path)
   with local.open('rb')as stream:f.storbinary('STOR '+destination,stream,65536)
   digest=hashlib.sha256();size=0
   def block(data):
    nonlocal size
    size+=len(data);digest.update(data)
   f.retrbinary('RETR '+destination,block,65536);row=bind(local);assert row['bytes']==size and row['sha256']==digest.hexdigest();rows.append(dict(remote=destination,local=row,fullReadbackVerified=True))
 result=dict(schema=1,status='separate_2048MiB_experiment_world_clone_uploaded_and_fully_readback_verified',remoteProfile=remote,configurationRemote=remote+'/launch.properties',sourceSnapshot=bind(ROOT/'artifacts/minecraft-c1-1.81-preserved-v1.json'),outputDirectory=str(out),files=rows,originalProfileChanged=False,originalSavesOverwritten=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),files=len(rows),profile=remote)))
if __name__=='__main__':main()
