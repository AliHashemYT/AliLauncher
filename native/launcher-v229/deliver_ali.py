"""Upload this candidate only; verify complete remote bytes. Never install or control PS4."""
from common import ROOT,bind
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import hashlib,json,uuid
receipt=ROOT/'artifacts/alilauncher-package-2.29.json';report=json.loads(receipt.read_text(encoding='utf8'));package=Path(report['package']['path']);assert bind(package)==report['package']
remote='/data/pkg/AliLauncher-2.29.pkg';temporary=remote+'.uploading-'+uuid.uuid4().hex
with FTP(timeout=30) as ftp:
 ftp.connect('192.168.1.15',2121);ftp.login();ftp.voidcmd('TYPE I')
 if remote.rsplit('/',1)[-1] in {p.rsplit('/',1)[-1] for p in ftp.nlst('/data/pkg')}:raise FileExistsError('Refusing to overwrite an existing candidate')
 sent=0;nextNotice=128*1024*1024
 def uploaded(data):
  global sent,nextNotice
  sent+=len(data)
  if sent>=nextNotice:print('Uploaded',sent,'/',report['package']['bytes'],flush=True);nextNotice+=128*1024*1024
 with package.open('rb') as source:ftp.storbinary('STOR '+temporary,source,1024*1024,uploaded)
 ftp.rename(temporary,remote);digest=hashlib.sha256();received=0;nextNotice=128*1024*1024
 def verify(data):
  global received,nextNotice
  received+=len(data);digest.update(data)
  if received>=nextNotice:print('Read back',received,'/',report['package']['bytes'],flush=True);nextNotice+=128*1024*1024
 ftp.retrbinary('RETR '+remote,verify,1024*1024)
 assert received==report['package']['bytes'] and digest.hexdigest()==report['package']['sha256']
target=ROOT/'artifacts/alilauncher-delivery-2.29.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='uploaded_full_SHA256_readback_verified_not_installed',packageReceipt=bind(receipt),package=report['package'],remote=remote,ftp='192.168.1.15:2121',receivedBytes=received,sha256=digest.hexdigest(),transferVerified=True,installOrLaunchPerformed=False,physicalPs4Verified=False,utc=datetime.now(timezone.utc).isoformat()),indent=2)+'\n',encoding='utf8');print(target)
