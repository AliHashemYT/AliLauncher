"""Final corrected PKG only; retain already verified seed and the superseded package."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,time
from common import ROOT,bind
target=ROOT/'artifacts/native-launcher-delivery-1.85-v2.json';assert not target.exists()
pp=ROOT/'artifacts/native-launcher-package-1.85-v2.json';p=json.loads(pp.read_text());prior=ROOT/'artifacts/native-launcher-delivery-1.85-v1.json';old=json.loads(prior.read_text());assert old['transferVerified']
out=Path('H:/PS4-Java-Builds/native-launcher-delivery-1.85')/datetime.now(timezone.utc).strftime('final-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
package=Path(p['package']['path']);assert bind(package)==p['package'];remote='/data/pkg/OrbisCraft-Launcher-1.85-final.pkg';readback=out/'package-readback.pkg';deadline=time.monotonic()+1000;seedChecked=[]
with FTP(timeout=45)as f:
 f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I');f.cwd('/data/pkg');assert Path(remote).name not in{Path(n).name for n in f.nlst()}
 # Reuse, do not reset, the copied seed. Confirm at least every deployed file size.
 for row in old['files']:assert f.size(row['remote'])==row['local']['bytes'];seedChecked.append(row['remote'])
 sent=0;mark=64*1024*1024
 def send(block):
  global sent,mark
  sent+=len(block)
  if time.monotonic()>deadline:raise TimeoutError('Transfer deadline')
  if sent>=mark:print(json.dumps(dict(uploaded=sent,total=p['package']['bytes'])),flush=True);mark+=64*1024*1024
 with package.open('rb')as stream:f.storbinary('STOR '+remote,stream,65536,send)
 assert f.size(remote)==p['package']['bytes'];print('Full readback verification',flush=True);got=0;mark=64*1024*1024
 with readback.open('xb')as stream:
  def receive(block):
   global got,mark
   got+=len(block)
   if got>p['package']['bytes']or time.monotonic()>deadline:raise TimeoutError('Readback bound')
   stream.write(block)
   if got>=mark:print(json.dumps(dict(readback=got,total=p['package']['bytes'])),flush=True);mark+=64*1024*1024
  f.retrbinary('RETR '+remote,receive,65536)
rb=bind(readback);assert all(rb[k]==p['package'][k]for k in ['bytes','sha256'])
result=dict(old);result.update(status='final_native_launcher_nofollow_fix_and_package_fully_readback_verified',buildId=p['buildId'],package=p['package'],packageReadback=rb,remotePath=remote,packageReport=bind(pp),reference=bind(ROOT/'artifacts/native-launcher-reference-1.85-v3.json'),supersededDelivery=bind(prior),supersededRemotePath=old['remotePath'],seedFilesSizeRechecked=seedChecked,seedFilesOverwritten=False,consoleTested=False,gameReturnLifecycleVerified=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),remote=remote,sha256=rb['sha256'])))
