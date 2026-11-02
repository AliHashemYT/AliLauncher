"""Preserve the current experimental save; benchmark on a fresh copy of the original 1.83 starting snapshot."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,hashlib
from common import ROOT,bind
target=ROOT/'artifacts/chunk-stream-profile-1.84-v1.json';assert not target.exists()
source=ROOT/'artifacts/heap2048-profile-1.82-v1.json';s=json.loads(source.read_text());preserved=json.loads((ROOT/'artifacts/minecraft-c1-1.83-preserved-v1.json').read_text())
remote='/data/ps4java/chunk-streaming/v184';out=Path('D:/PS4-Java-Builds/chunk-stream-profile-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
files=[];currentOptions=next(x for x in preserved['backupFiles']if x['remote'].endswith('/game/options.txt'))['local']
for row in s['files']:
 suffix=row['remote'].removeprefix(s['remoteProfile']+'/');local=out/suffix;local.parent.mkdir(parents=True,exist_ok=True);origin=row['local']
 if suffix=='game/options.txt':origin=currentOptions
 assert bind(origin['path'])==origin
 data=Path(origin['path']).read_bytes()
 if suffix=='launch.properties':data=data.replace((s['remoteProfile']+'/game').encode(),(remote+'/game').encode())
 local.write_bytes(data);files.append((local,remote+'/'+suffix))
options=(out/'game/options.txt').read_text();settings={k:v for line in options.splitlines()if ':'in line for k,v in [line.split(':',1)]if k in ['renderDistance','simulationDistance','fullscreen','fullscreenResolution','graphicsMode','maxFps','enableVsync']}
with FTP(timeout=30)as f:
 f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I');f.cwd('/data/ps4java');names={Path(n).name for n in f.nlst()}
 if 'chunk-streaming'not in names:f.mkd('/data/ps4java/chunk-streaming')
 f.cwd('/data/ps4java/chunk-streaming');assert 'v184'not in {Path(n).name for n in f.nlst()};f.mkd(remote);created={remote};rows=[]
 for local,destination in files:
  directory=destination.rsplit('/',1)[0];pieces=directory.removeprefix(remote).strip('/').split('/');path=remote
  for part in pieces:
   if part:path+='/'+part
   if path not in created:f.mkd(path);created.add(path)
  with local.open('rb')as stream:f.storbinary('STOR '+destination,stream,65536)
  observed=hashlib.sha256();n=[0]
  def block(b):observed.update(b);n[0]+=len(b)
  f.retrbinary('RETR '+destination,block,65536);r=bind(local);assert r['bytes']==n[0]and r['sha256']==observed.hexdigest();rows.append(dict(remote=destination,local=r,fullReadbackVerified=True))
result=dict(schema=1,status='matching183_initial_world_snapshot_on_unique184_profile_uploaded_full_readback_verified',remoteProfile=remote,configurationRemote=remote+'/launch.properties',sourceSnapshot=bind(source),current183Preserved=bind(ROOT/'artifacts/minecraft-c1-1.83-preserved-v1.json'),outputDirectory=str(out),files=rows,settings=settings,current183Options=currentOptions,originalOrExistingExperimentalSaveOverwritten=False,scope='Same initial world files as183 used, with current183 options. Prior exploration route/camera/settings changes are not reconstructible; a controlled184 vanilla/tile A/B can use the same frozen snapshot.')
target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),files=len(rows),settings=settings)))
