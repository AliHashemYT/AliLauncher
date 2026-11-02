"""Upload only, full-file readback. No installation, launching or console input."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,hashlib,uuid
receipt=ROOT/'artifacts/native-launcher-package-1.89-v2.json'
report=json.loads(receipt.read_text());package=Path(report['package']['path']);assert bind(package)==report['package']
remote='/data/pkg/OrbisCraft-Launcher-1.89.pkg';temporary=remote+'.uploading-'+uuid.uuid4().hex
with FTP(timeout=30)as ftp:
 ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I');names={n.rsplit('/',1)[-1]for n in ftp.nlst('/data/pkg')}
 if remote.rsplit('/',1)[-1]in names:raise FileExistsError('Refusing to overwrite an existing candidate')
 with package.open('rb')as file:ftp.storbinary('STOR '+temporary,file,1024*1024)
 ftp.rename(temporary,remote);digest=hashlib.sha256();received=0
 def verify(data):
  global received
  received+=len(data);digest.update(data)
 ftp.retrbinary('RETR '+remote,verify,1024*1024)
 assert received==report['package']['bytes']and digest.hexdigest()==report['package']['sha256'],'Console copy differs'
target=ROOT/'artifacts/native-launcher-delivery-1.89-v1.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status='uploaded_and_full_file_SHA256_readback_verified_not_installed',packageReceipt=bind(receipt),package=report['package'],remote=remote,ftp='192.168.1.18:2121',receivedBytes=received,sha256=digest.hexdigest(),transferVerified=True,installOrLaunchPerformed=False,readbackUtc=datetime.now(timezone.utc).isoformat(),privateAccountConfigNotInPackage=True),indent=2)+'\n');print(target)
