"""Unique authorized package/config upload, complete readback; no console controls."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import io,json,time,hashlib
from common import ROOT,HERE,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-delivery-1.83-v1.json';assert not target.exists()
 pp=ROOT/'artifacts/minecraft-c1-package-1.83-v1.json';p=json.loads(pp.read_text());cp=ROOT/'artifacts/minecraft-c1-package-comparison-1.83-v1.json';c=json.loads(cp.read_text());assert c['packageReport']==bind(pp)and not c['changedRuntimePayloads']
 package=Path(p['package']['path']);assert bind(package)==p['package']
 out=Path('D:/PS4-Java-Builds/minecraft-c1-delivery-1.83')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 remote='/data/pkg/PS4-Java-Minecraft-JIT-1.83.pkg';readback=out/'package-readback.pkg';deadline=time.monotonic()+600
 with FTP(timeout=45)as f:
  f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I');f.cwd('/data/pkg');assert Path(remote).name not in {Path(n).name for n in f.nlst()},'No remote overwrite'
  sent=0;mark=64*1024*1024
  def uploaded(block):
   nonlocal sent,mark
   sent+=len(block)
   if time.monotonic()>deadline:raise TimeoutError('Upload deadline')
   if sent>=mark:print(json.dumps(dict(uploadedBytes=sent,totalBytes=p['package']['bytes'])),flush=True);mark+=64*1024*1024
  with package.open('rb')as stream:f.storbinary('STOR '+remote,stream,65536,uploaded)
  assert f.size(remote)==p['package']['bytes'];print('Uploaded; verifying complete readback',flush=True)
  count=0;mark=64*1024*1024
  with readback.open('xb')as stream:
   def received(block):
    nonlocal count,mark
    count+=len(block)
    if count>p['package']['bytes']or time.monotonic()>deadline:raise TimeoutError('Readback bound')
    stream.write(block)
    if count>=mark:print(json.dumps(dict(readbackBytes=count,totalBytes=p['package']['bytes'])),flush=True);mark+=64*1024*1024
   f.retrbinary('RETR '+remote,received,65536)
  rb=bind(readback);assert all(rb[k]==p['package'][k]for k in ['sha256','bytes'])
  cfg='/data/ps4java/orbiscraft-1.83.ini';f.cwd('/data/ps4java');assert Path(cfg).name not in {Path(n).name for n in f.nlst()},'Keep existing config'
  data=b'mode=gameplay\nheapMiB=2048\ninitialHeapMiB=1024\nprocessors=4\nwidth=1280\nheight=720\nfpsOverlay=1\n';f.storbinary('STOR '+cfg,io.BytesIO(data));observed=bytearray();f.retrbinary('RETR '+cfg,observed.extend);assert bytes(observed)==data
  local=out/'orbiscraft-1.83.ini';local.write_bytes(data)
 result=dict(schema=1,status='actual_Minecraft_C1_package_uploaded_with_full_file_readback',appVersion='1.83',buildId=p['buildId'],packageReport=bind(pp),package=p['package'],packageReadback=rb,remotePath=remote,endpoint='192.168.1.18:2121',comparison=bind(cp),transferVerified=True,configurationRemote=cfg,configuration=bind(local),consoleControlled=False,consoleInstalled=False,consoleTested=False,heap2GiBSafe=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),remote=remote,sha256=rb['sha256'],bytes=rb['bytes'])))
if __name__=='__main__':main()
