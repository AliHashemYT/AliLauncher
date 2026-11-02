"""Unique package upload/readback only, no launch and no account/world access."""
from common import *
from ftplib import FTP
import uuid
p=ROOT/'artifacts/java25-console-smoke-package-v5.json';r=json.loads(p.read_text(encoding='utf8'))
pkg=Path(r['package']['path']);assert bind(pkg)==r['package'] and r['titleId']=='ALIP26301'
remote='/data/pkg/AliLauncher-26.3-Port-Check-0.06.pkg';temporary=remote+'.uploading-'+uuid.uuid4().hex
with FTP(timeout=25) as f:
    f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I')
    names={x.rsplit('/',1)[-1] for x in f.nlst('/data/pkg')}
    assert remote.rsplit('/',1)[-1] not in names,'Existing package is preserved'
    with pkg.open('rb') as stream:f.storbinary('STOR '+temporary,stream,1024*1024)
    f.rename(temporary,remote);digest=hashlib.sha256();count=0
    def data(block):
        global count
        digest.update(block);count+=len(block)
    f.retrbinary('RETR '+remote,data,1024*1024)
    assert count==r['package']['bytes'] and digest.hexdigest()==r['package']['sha256']
report('java25-console-smoke-delivery-v5.json',dict(schema=1,status='uploaded_full_SHA256_readback_verified_not_installed',
    packageReceipt=bind(p),package=r['package'],remote=remote,bytes=count,sha256=digest.hexdigest(),titleId='ALIP26301',
    currentLauncherReplaced=False,worldsTouched=False,consoleLaunched=False,physicalResultsPending=True))
