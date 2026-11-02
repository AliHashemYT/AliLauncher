"""Unique package + separate archived-world seed. One FTP connection and full readbacks."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,io,hashlib,time
from common import ROOT,HERE,bind
def main():
 target=ROOT/'artifacts/native-launcher-delivery-1.85-v1.json';assert not target.exists()
 pp=ROOT/'artifacts/native-launcher-package-1.85-v1.json';p=json.loads(pp.read_text());rp=ROOT/'artifacts/native-launcher-reference-1.85-v2.json';r=json.loads(rp.read_text());assert r['build']==p['sourceSession']
 old=json.loads((ROOT/'artifacts/minecraft-c1-package-1.83-v1.json').read_text());a={x['target']:x['staged']['sha256']for x in old['payloads']if x['target'].startswith('runtime/')};b={x['target']:x['staged']['sha256']for x in p['payloads']if x['target'].startswith('runtime/')};assert set(a)==set(b);changed=[n for n in a if a[n]!=b[n]];assert changed==['runtime/ps4-real-minecraft-launch.jar']
 package=Path(p['package']['path']);assert bind(package)==p['package']
 preservation=ROOT/'artifacts/minecraft-c1-1.83-preserved-v1.json';preserved=json.loads(preservation.read_text())
 out=Path('H:/PS4-Java-Builds/native-launcher-delivery-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 remote='/data/pkg/OrbisCraft-Launcher-1.85.pkg';root='/data/ps4java/launcher/v1';seed=root+'/instances/i-rescue-183';readback=out/'package-readback.pkg';files=[];created=set();deadline=time.monotonic()+1200
 with FTP(timeout=45)as f:
  f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I');f.cwd('/data/pkg');assert Path(remote).name not in {Path(n).name for n in f.nlst()}
  f.cwd('/data/ps4java');names={Path(n).name for n in f.nlst()}
  if 'launcher'not in names:f.mkd('/data/ps4java/launcher')
  f.cwd('/data/ps4java/launcher');assert 'v1'not in {Path(n).name for n in f.nlst()},'No existing launcher data overwritten'
  def mkdir(path):
   if path in created:return
   if path in [root,'/data/ps4java/launcher']:pass
   else:mkdir(path.rsplit('/',1)[0])
   f.mkd(path);created.add(path)
  mkdir(root);mkdir(root+'/instances');mkdir(root+'/trash');mkdir(seed);mkdir(seed+'/game')
  def verify_data(destination,local):
   h=hashlib.sha256();n=[0]
   def receive(block):h.update(block);n[0]+=len(block)
   f.retrbinary('RETR '+destination,receive,65536);row=bind(local);assert h.hexdigest()==row['sha256']and n[0]==row['bytes'];files.append(dict(remote=destination,local=row,fullReadbackVerified=True))
  for row in preserved['backupFiles']:
   source=Path(row['local']['path']);suffix=row['remote'].removeprefix(preserved['remoteProfile']+'/')
   if not suffix.startswith('game/')or source.name=='session.lock':continue
   assert bind(source)==row['local'];destination=seed+'/'+suffix;mkdir(destination.rsplit('/',1)[0])
   with source.open('rb')as stream:f.storbinary('STOR '+destination,stream,65536)
   verify_data(destination,source)
  for d in ['saves','mods','config','resourcepacks','shaderpacks','screenshots','logs']:mkdir(seed+'/game/'+d)
  data=b'schema=1\nid=i-rescue-183\nname=My PS4 World\nminecraft=1.20.1\nloader=vanilla\nheapMiB=2048\nlastPlayed=0\n';local=out/'instance.ini';local.write_bytes(data);f.storbinary('STOR '+seed+'/instance.ini',io.BytesIO(data));verify_data(seed+'/instance.ini',local)
  sent=0;mark=64*1024*1024
  def upload(block):
   nonlocal sent,mark
   sent+=len(block)
   if time.monotonic()>deadline:raise TimeoutError('Transfer deadline')
   if sent>=mark:print(json.dumps(dict(uploaded=sent,total=p['package']['bytes'])),flush=True);mark+=64*1024*1024
  with package.open('rb')as stream:f.storbinary('STOR '+remote,stream,65536,upload)
  assert f.size(remote)==p['package']['bytes'];print('Uploaded; reading complete package back',flush=True);got=0;mark=64*1024*1024
  with readback.open('xb')as stream:
   def receive(block):
    nonlocal got,mark
    got+=len(block)
    if got>p['package']['bytes']or time.monotonic()>deadline:raise TimeoutError('Readback bound')
    stream.write(block)
    if got>=mark:print(json.dumps(dict(readback=got,total=p['package']['bytes'])),flush=True);mark+=64*1024*1024
   f.retrbinary('RETR '+remote,receive,65536)
  rb=bind(readback);assert all(rb[k]==p['package'][k]for k in ['bytes','sha256'])
 result=dict(schema=1,status='native_launcher_package_and_separate183_world_copy_fully_readback_verified',buildId=p['buildId'],package=p['package'],packageReadback=rb,remotePath=remote,title='OrbisCraft Launcher',titleId='PSJV00004',packageReport=bind(pp),reference=bind(rp),changedRuntimePayloads=changed,unchangedRuntimePayloadCount=len(a)-1,seedProfile=seed,seedSource=bind(preservation),files=files,originalOrProgressedWorldOverwritten=False,accountsFirmwareSystemDnsChanged=False,remoteConsoleControlled=False,transferVerified=True,consoleInstalled=False,consoleTested=False,fabricVerified=False,gameReturnLifecycleVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),remote=remote,titleId='PSJV00004',seedFiles=len(files),sha256=rb['sha256'])))
if __name__=='__main__':main()
