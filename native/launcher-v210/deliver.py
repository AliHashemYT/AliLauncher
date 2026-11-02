"""Upload only, full-file readback. No installation, launching or console input."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,hashlib,uuid
receipt=ROOT/'artifacts/native-launcher-package-2.10-v2.json'
report=json.loads(receipt.read_text());package=Path(report['package']['path']);assert bind(package)==report['package']
remote='/data/pkg/OrbisCraft-Launcher-2.10-final.pkg';temporary=remote+'.uploading-'+uuid.uuid4().hex
with FTP(timeout=30)as ftp:
 ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I');names={n.rsplit('/',1)[-1]for n in ftp.nlst('/data/pkg')}
 if remote.rsplit('/',1)[-1]in names:raise FileExistsError('Refusing to overwrite an existing candidate')
 sent=0;nextUpload=128*1024*1024
 def uploaded(block):
  global sent,nextUpload
  sent+=len(block)
  if sent>=nextUpload:print('Uploaded '+str(sent)+' / '+str(report['package']['bytes'])+' bytes',flush=True);nextUpload+=128*1024*1024
 print('Uploading final2.10 candidate only; no console installation',flush=True)
 with package.open('rb')as file:ftp.storbinary('STOR '+temporary,file,1024*1024,uploaded)
 ftp.rename(temporary,remote);digest=hashlib.sha256();received=0
 nextReadback=128*1024*1024
 def verify(data):
  global received,nextReadback
  received+=len(data);digest.update(data)
  if received>=nextReadback:print('Read back '+str(received)+' / '+str(report['package']['bytes'])+' bytes',flush=True);nextReadback+=128*1024*1024
 ftp.retrbinary('RETR '+remote,verify,1024*1024)
 assert received==report['package']['bytes']and digest.hexdigest()==report['package']['sha256'],'Console copy differs'
target=ROOT/'artifacts/native-launcher-delivery-2.10-v2.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status='uploaded_and_full_file_SHA256_readback_verified_not_installed',packageReceipt=bind(receipt),package=report['package'],remote=remote,ftp='192.168.1.18:2121',receivedBytes=received,sha256=digest.hexdigest(),transferVerified=True,installOrLaunchPerformed=False,readbackUtc=datetime.now(timezone.utc).isoformat(),privateAccountConfigNotInPackage=True),indent=2)+'\n');print(target)
