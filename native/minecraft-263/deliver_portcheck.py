"""Upload only the isolated native port check; full readback, no PS4 control."""
from common import *
from ftplib import FTP
import uuid
p=ROOT/'artifacts/minecraft263-portcheck-package-v1.json';r=json.loads(p.read_text(encoding='utf8'));pkg=Path(r['package']['path']);assert bind(pkg)==r['package']
remote='/data/pkg/AliLauncher-26.3-Port-Check-0.01.pkg';tmp=remote+'.uploading-'+uuid.uuid4().hex
with FTP(timeout=25) as f:
    f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I')
    if remote.rsplit('/',1)[1] in {s.rsplit('/',1)[-1] for s in f.nlst('/data/pkg')}:raise FileExistsError('Existing package will not be replaced')
    with pkg.open('rb') as source:f.storbinary('STOR '+tmp,source,1024*1024)
    f.rename(tmp,remote);h=hashlib.sha256();size=0
    def data(b):
        global size
        h.update(b);size+=len(b)
    f.retrbinary('RETR '+remote,data,1024*1024)
    assert size==r['package']['bytes'] and h.hexdigest()==r['package']['sha256']
report('minecraft263-portcheck-delivery-v1.json',dict(schema=1,status='uploaded_full_SHA256_readback_verified_not_installed',
    packageReceipt=bind(p),package=r['package'],remote=remote,bytes=size,sha256=h.hexdigest(),titleId='ALIP26301',
    currentLauncherReplaced=False,worldsTouched=False,consoleLaunched=False,physicalResultsPending=True))
